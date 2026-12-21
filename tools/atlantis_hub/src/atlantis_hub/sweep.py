"""Emulator sweep: prove every bound lamp and button in DIAScreen's emulator against the AS200 simulator.

Lamps: write the bit OFF, screenshot, write it ON, screenshot; pass if the lamp's pixels changed.
Buttons: press in the emulator with the mouse and read the bit while held.
Writes go to the simulator only (127.0.0.1:10002, hard-coded); every bit goes back to its start value.

python -m atlantis_hub.sweep --dpa <bound .dpa> --tags <DIADesigner folder> --origin X,Y --out <folder>
       [--kinds lamp,button] [--screens 1,2] [--start 1]
--origin = screen position of HMI pixel 0,0. Create <out>\\STOP to stop between two checks.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from PIL import Image

from . import paths  # noqa: F401
from . import sources
from dpa_cli import Project, key, load_dia_tags  # noqa: E402
from dpa_file import Dpa  # noqa: E402

SIM = ("127.0.0.1", 10002)
LAMP_MIN_CHANGE = 0.05
NAV_MIN_CHANGE = 0.001   # same screen: 0.0001 (clock); two device screens: 0.0037
MAX_NAV_FAILS = 5


@dataclass
class Target:
    screen: int
    element: int
    kind: str                         # "lamp" or "button"
    tag: str
    address: str
    rect: tuple[int, int, int, int]   # x, y, w, h in HMI pixels


def _is_bit(a: str) -> bool:
    return a[:1] in ("M", "X", "Y") and a[:2] != "MW" or (a[:1] == "D" and "." in a)


def targets(dpa_path, tags) -> list[Target]:
    """Lamps (State Graphic reading a bit) and buttons (an element writing a bit) of a .dpa, bound by name or
    by address. tags: DIADesigner folder or DiaTag xml (to resolve names to addresses)."""
    by_name = {n: a for _, n, a in load_dia_tags(tags)}
    by_addr: dict[str, str] = {}
    for _, n, a in load_dia_tags(tags):
        by_addr.setdefault(a, n) if a else None
    per_el: dict[tuple[int, int], list] = {}
    for r in sources.read_hmi(dpa_path):
        per_el.setdefault((r.screen, r.element), []).append(r)
    out = []
    for (screen, element), refs in per_el.items():
        def resolve(r):
            return (r.ref, by_name.get(r.ref, "")) if r.by == "name" else (by_addr.get(r.ref, ""), r.ref)
        first = refs[0]
        rect = (first.x, first.y, first.w, first.h)
        writes = [r for r in refs if r.key == "WriteVar"]
        reads = [r for r in refs if r.key == "ReadVar"]
        if writes:
            tag, adr = resolve(writes[0])
            if adr and _is_bit(adr):
                out.append(Target(screen, element, "button", tag, adr, rect))
        elif reads and first.kind == "State Graphic":
            tag, adr = resolve(reads[0])
            if adr and _is_bit(adr):
                out.append(Target(screen, element, "lamp", tag, adr, rect))
    return out


def screen_graph(dpa_path) -> dict[int, list[tuple[int, int, int]]]:
    """screen -> [(goal screen, x centre, y centre)] of its Goto Screen elements, first one per goal."""
    d = Dpa.load(str(dpa_path))
    p = Project(d)
    g: dict[int, list[tuple[int, int, int]]] = {}
    for s in p.screens:
        seen = set()
        for a, b in s["elements"]:
            blk = d.text[a:b]
            gid = key(blk, "GoToScreenID")
            if not gid or gid == "0" or int(gid) == s["id"] or int(gid) in seen:
                continue
            seen.add(int(gid))
            x, y, w, h = (int(key(blk, k) or 0) for k in ("X", "Y", "Width", "Height"))
            g.setdefault(s["id"], []).append((int(gid), x + w // 2, y + h // 2))
    return g


def nav_path(graph, start: int, goal: int):
    """[(on screen, x, y), ...] clicks from start to goal (breadth first); [] when there; None when no link."""
    if start == goal:
        return []
    prev = {start: None}
    q = deque([start])
    while q:
        s = q.popleft()
        for nxt, x, y in graph.get(s, []):
            if nxt in prev:
                continue
            prev[nxt] = (s, x, y)
            if nxt == goal:
                steps = []
                cur = goal
                while prev[cur] is not None:
                    steps.append(prev[cur])
                    cur = prev[cur][0]
                return steps[::-1]
            q.append(nxt)
    return None


def changed(a: Image.Image, b: Image.Image, rect, tol: int = 40) -> float:
    """Share of pixels inside rect (x, y, w, h) whose colour moved more than tol (sum of RGB differences)."""
    x, y, w, h = rect
    if w <= 0 or h <= 0:
        return 0.0
    pa = a.convert("RGB").crop((x, y, x + w, y + h)).tobytes()
    pb = b.convert("RGB").crop((x, y, x + w, y + h)).tobytes()
    n = sum(1 for i in range(0, len(pa), 3)
            if abs(pa[i] - pb[i]) + abs(pa[i + 1] - pb[i + 1]) + abs(pa[i + 2] - pb[i + 2]) > tol)
    return n / (w * h)


# ------------------------------------------------------------------ the real emulator + simulator
class SimIO:
    """Bits on the AS200 simulator only. X can't be written over Modbus (the simulator refuses)."""

    def __init__(self):
        from delta_mcp import addresses as A
        from pymodbus.client import ModbusTcpClient
        self.A = A
        self.c = ModbusTcpClient(SIM[0], port=SIM[1], timeout=2)
        if not self.c.connect():
            raise ConnectionError(f"simulator not reachable on {SIM[0]}:{SIM[1]}")

    def _addr(self, text):
        return self.A.parse(text, None)

    def read(self, text) -> bool:
        a = self._addr(text)
        if a.table == self.A.COIL:
            return bool(self.c.read_coils(a.offset, count=1, device_id=1).bits[0])
        if a.table == self.A.DISCRETE:
            return bool(self.c.read_discrete_inputs(a.offset, count=1, device_id=1).bits[0])
        reg = self.c.read_holding_registers(a.offset, count=1, device_id=1).registers[0]
        return bool((reg >> a.bit) & 1)

    def write(self, text, value: bool) -> None:
        a = self._addr(text)
        if a.table == self.A.COIL:
            r = self.c.write_coil(a.offset, bool(value), device_id=1)
        elif a.table == self.A.DISCRETE:
            raise PermissionError(f"{text}: the simulator does not accept X writes")
        else:
            reg = self.c.read_holding_registers(a.offset, count=1, device_id=1).registers[0]
            reg = reg | (1 << a.bit) if value else reg & ~(1 << a.bit)
            r = self.c.write_register(a.offset, reg, device_id=1)
        if r.isError():
            raise IOError(f"{text}: simulator refused the write ({r})")


def _user32():
    import ctypes
    u = ctypes.windll.user32
    try:
        u.SetProcessDPIAware()
    except Exception:
        pass
    return u


def real_click(x, y):
    u = _user32()
    u.SetCursorPos(int(x), int(y))
    time.sleep(0.08)
    u.mouse_event(0x02, 0, 0, 0, 0)
    time.sleep(0.08)
    u.mouse_event(0x04, 0, 0, 0, 0)


def real_press(x, y, hold, during):
    u = _user32()
    u.SetCursorPos(int(x), int(y))
    time.sleep(0.08)
    u.mouse_event(0x02, 0, 0, 0, 0)
    try:
        time.sleep(hold / 2)
        during()
        time.sleep(hold / 2)
    finally:
        u.mouse_event(0x04, 0, 0, 0, 0)


EMULATOR_TITLE = "Emulator"     # "Delta DOP-3S10S3E2 Emulator, V1.0144, Offline Mode"


class NotInFront(Exception):
    pass


def _root_title_at(x, y) -> str:
    import ctypes
    from ctypes import wintypes
    u = _user32()
    h = u.GetAncestor(u.WindowFromPoint(wintypes.POINT(int(x), int(y))), 2)   # GA_ROOT
    buf = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(h, buf, 256)
    return buf.value


def real_guard(x, y) -> bool:
    """True when the DIAScreen emulator is the window under x,y. Brings it forward once if something covers it."""
    if EMULATOR_TITLE in _root_title_at(x, y):
        return True
    import ctypes
    from ctypes import wintypes
    u = _user32()
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        buf = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(h, buf, 256)
        if EMULATOR_TITLE in buf.value and "DOP" in buf.value and u.IsWindowVisible(h):
            found.append(h)
        return True
    u.EnumWindows(each, 0)
    if found:
        u.SetForegroundWindow(found[0])
        time.sleep(0.5)
    return EMULATOR_TITLE in _root_title_at(x, y)


def real_grab(bbox):
    from PIL import ImageGrab
    _user32()
    return ImageGrab.grab(bbox=bbox, all_screens=True)


# ------------------------------------------------------------------ the run
def run(ts: list[Target], graph, origin, out_dir, io=None, click=None, press=None, grab=None, sleep=time.sleep,
        hmi_size=(1024, 600), kinds=("lamp", "button"), start_screen: int = 1, names: dict | None = None,
        guard=None) -> Path:
    """Check every target; one JSON line per target in <out_dir>/sweep.jsonl (first line = header).
    guard(x, y) -> bool is asked before every click: no click unless the emulator is the window there."""
    out_dir = Path(out_dir)
    (out_dir / "shots").mkdir(parents=True, exist_ok=True)
    io = io or SimIO()
    real_mouse = click is None and press is None
    click, press, grab = click or real_click, press or real_press, grab or real_grab
    guard = guard or (real_guard if real_mouse else (lambda x, y: True))   # the guard is for the real mouse

    def guarded(fn):
        def go(x, y, *a):
            if not guard(x, y):
                raise NotInFront(f"emulator not in front at {x},{y}: no click")
            return fn(x, y, *a)
        return go
    click, press = guarded(click), guarded(press)
    blocked = 0
    names = names or {}
    ox, oy = origin
    full = (ox, oy, ox + hmi_size[0], oy + hmi_size[1])
    log_path = out_dir / "sweep.jsonl"
    log = open(log_path, "a", encoding="utf-8")

    def emit(obj):
        log.write(json.dumps(obj) + "\n")
        log.flush()

    def record(t, result, detail, shot=None):
        emit({**asdict(t), "screen_name": names.get(t.screen, ""), "result": result, "detail": detail, "shot": shot,
              "at": datetime.now().isoformat(timespec="seconds")})

    emit({"header": True, "origin": list(origin), "kinds": list(kinds), "targets": len(ts),
          "started": datetime.now().isoformat(timespec="seconds")})
    order = sorted((t for t in ts if t.kind in kinds), key=lambda t: (t.screen, kinds.index(t.kind), t.element))
    screens = list(dict.fromkeys(t.screen for t in order))
    cur, nav_fails = start_screen, 0
    try:
        for screen in screens:
            here = [t for t in order if t.screen == screen]
            if (out_dir / "STOP").exists():
                emit({"stopped": "STOP file"})
                return log_path
            path = nav_path(graph, cur, screen)
            if path is None:
                for t in here:
                    record(t, "skip", f"no link to screen {screen} from screen {cur}")
                continue
            if path:
                before = grab(full)
                try:
                    for _, x, y in path:
                        click(ox + x, oy + y)
                        sleep(1.2)
                except NotInFront as e:
                    blocked += 1
                    for t in here:
                        record(t, "fail", str(e))
                    if blocked >= MAX_NAV_FAILS:
                        emit({"stopped": f"{MAX_NAV_FAILS} checks in a row with the emulator not in front"})
                        return log_path
                    continue
                after = grab(full)
                if changed(before, after, (0, 0, *hmi_size)) < NAV_MIN_CHANGE:
                    nav_fails += 1
                    for t in here:
                        record(t, "fail", f"navigation to screen {screen} failed (screen did not change)")
                    if nav_fails >= MAX_NAV_FAILS:
                        emit({"stopped": f"{MAX_NAV_FAILS} navigation failures in a row"})
                        return log_path
                    continue
            nav_fails, cur = 0, screen
            for t in here:
                if (out_dir / "STOP").exists():
                    emit({"stopped": "STOP file"})
                    return log_path
                try:
                    _check(t, io, press, grab, sleep, ox, oy, out_dir, record)
                    blocked = 0
                except NotInFront as e:
                    blocked += 1
                    record(t, "fail", str(e))
                    if blocked >= MAX_NAV_FAILS:
                        emit({"stopped": f"{MAX_NAV_FAILS} checks in a row with the emulator not in front"})
                        return log_path
                except Exception as e:  # one bad element must not end the night
                    record(t, "fail", f"error: {type(e).__name__}: {e}")
    finally:
        emit({"finished": datetime.now().isoformat(timespec="seconds")})
        log.close()
    return log_path


def _check(t, io, press, grab, sleep, ox, oy, out_dir, record):
    a = t.address
    x, y, w, h = t.rect
    if t.kind == "lamp":
        if a.startswith("X"):
            record(t, "skip", "X input: the simulator refuses X writes over Modbus (needs a force in DIADesigner)")
            return
        pad = 3
        bbox = (ox + x - pad, oy + y - pad, ox + x + w + pad, oy + y + h + pad)
        start = io.read(a)
        try:
            io.write(a, False)
            sleep(0.7)
            off = grab(bbox)
            io.write(a, True)
            sleep(0.7)
            on = grab(bbox)
        finally:
            io.write(a, start)
        share = changed(off, on, (pad, pad, w, h))
        if share >= LAMP_MIN_CHANGE:
            record(t, "pass", f"changed {share:.2f}")
        else:
            shot = f"shots/s{t.screen}_e{t.element}.png"
            pair = Image.new("RGB", (off.width * 2 + 4, off.height), (255, 255, 255))
            pair.paste(off.convert("RGB"), (0, 0))
            pair.paste(on.convert("RGB"), (off.width + 4, 0))
            pair.save(out_dir / shot)
            record(t, "fail", f"changed {share:.2f} (left OFF, right ON)", shot)
        return
    start = io.read(a)
    try:
        io.write(a, False)
        sleep(0.3)
        held = []
        press(ox + x + w // 2, oy + y + h // 2, 0.8, lambda: held.append(io.read(a)))
        sleep(0.4)
        after = io.read(a)
    finally:
        io.write(a, start)
    ok = bool(held and held[0])
    record(t, "pass" if ok else "fail", f"held {held[0] if held else '?'}, after release {after}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dpa", required=True)
    ap.add_argument("--tags", required=True)
    ap.add_argument("--origin", required=True, help="X,Y of HMI pixel 0,0 on the screen")
    ap.add_argument("--out", required=True)
    ap.add_argument("--kinds", default="lamp,button")
    ap.add_argument("--screens", help="only these screens, e.g. 1,2,6")
    ap.add_argument("--start", type=int, default=1, help="screen the emulator shows now")
    a = ap.parse_args(argv)
    ts = targets(a.dpa, a.tags)
    if a.screens:
        keep = {int(s) for s in a.screens.split(",")}
        ts = [t for t in ts if t.screen in keep]
    p = Project(Dpa.load(a.dpa))
    names = {s["id"]: s["name"] for s in p.screens}
    ox, oy = (int(v) for v in a.origin.split(","))
    path = run(ts, screen_graph(a.dpa), (ox, oy), a.out, kinds=tuple(a.kinds.split(",")), start_screen=a.start,
               names=names)
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
