r"""simkit: small mouse / keyboard / screenshot / simulator helpers for testing Delta PLC + HMI + QElectroTech work
on this PC (Windows, 1366x768, 100 % scaling). Guide: SIM_TEST_GUIDE.md in this folder.

Run with the delta-mcp venv (it has pymodbus, Pillow and delta_mcp):
    %LOCALAPPDATA%\\delta-mcp\\venv\\Scripts\\python.exe C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\SimTestKit\\simkit.py <command> ...

Commands
  windows                              visible top-level windows: process, title, rectangle
  front PROC [--shot OUT] [--scale S] [--keep-size]
                                       bring PROC's main window to the front (diadesigner, diascreen, hmiapp,
                                       qelectrotech, code ...), maximise it unless --keep-size, optional screenshot
  click X Y [--double] [--right] [--hold S]
                                       screen coordinates
  keys K [K ...]                       e.g. ctrl+s  f11  shift+f10  down*9  right  enter  alt+f8  esc
  paste TEXT [--enter]                 put TEXT on the clipboard and press Ctrl+V (file dialogs: paste a full path)
  shot OUT [--box L,T,R,B] [--scale S] screenshot (whole screen or a box)
  hmi-origin                           screen position of the HMI emulator's 0,0 (normally 171,60)
  hmi-shot OUT [--tap X Y] [--wait S]  optional tap at HMI coordinates (0..1023, 0..599), then a 1024x600 shot
  hmi-hold X Y --read A,B,... [--secs S]
                                       hold an HMI button and read simulator addresses before / held / after
  read A [A ...]                       read simulator addresses: M220 Y0.11 X0.0 D800 D800.3 SM400 T4
  dd-force ROW_Y on|off|release [--x 690]
                                       DIADesigner monitor table: force the row whose Name cell is at (x, ROW_Y)
                                       (Shift+F10 menu). An X input keeps its value after Release: Force Off first.
  wait-file PATH [--min-bytes N] [--timeout S]
                                       wait until a file exists, is at least N bytes and stops growing (PDF printing)

Reads only from 127.0.0.1:10002 (the AS200 simulator). Writes to the PLC are not in this tool: use the delta MCP
plc_write (target "sim") or pymodbus. Never point any of this at the real PLC.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as w
import os
import subprocess
import sys
import time

SIM = ("127.0.0.1", 10002)
u = ctypes.windll.user32
k32 = ctypes.windll.kernel32

VK = {
    "ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "enter": 0x0D, "esc": 0x1B, "tab": 0x09,
    "space": 0x20, "back": 0x08, "delete": 0x2E, "del": 0x2E, "home": 0x24, "end": 0x23, "pgup": 0x21,
    "pgdn": 0x22, "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27, "insert": 0x2D,
}
VK.update({f"f{n}": 0x6F + n for n in range(1, 13)})


# ------------------------------------------------------------------ windows
def _proc_name(h) -> str:
    pid = w.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    hp = k32.OpenProcess(0x1000, False, pid.value)
    buf = ctypes.create_unicode_buffer(512)
    n = w.DWORD(512)
    k32.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(n))
    k32.CloseHandle(hp)
    return os.path.basename(buf.value).lower()


def windows():
    out = []

    def cb(h, _):
        t = ctypes.create_unicode_buffer(300)
        u.GetWindowTextW(h, t, 300)
        if u.IsWindowVisible(h) and t.value:
            r = w.RECT()
            u.GetWindowRect(h, ctypes.byref(r))
            out.append((h, _proc_name(h), t.value, (r.left, r.top, r.right, r.bottom)))
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, w.HWND, w.LPARAM)(cb), 0)
    return out


def find(proc: str):
    proc = proc.lower().removesuffix(".exe") + ".exe"
    hits = [x for x in windows() if x[1] == proc]
    if not hits:
        raise SystemExit(f"no visible window of {proc}")
    return hits[0]


def to_front(h, maximise=True):
    if maximise:
        u.ShowWindow(h, 3)
    u.keybd_event(VK["alt"], 0, 0, 0)            # lets SetForegroundWindow work from a background process
    u.SetForegroundWindow(h)
    u.keybd_event(VK["alt"], 0, 2, 0)
    time.sleep(0.8)


# ------------------------------------------------------------------ mouse / keys / clipboard
def click(x, y, double=False, right=False, hold=0.0):
    down, up = (8, 16) if right else (2, 4)
    u.SetCursorPos(int(x), int(y))
    time.sleep(0.2)
    for i in range(2 if double else 1):
        u.mouse_event(down, 0, 0, 0, 0)
        time.sleep(hold if hold else 0.05)
        u.mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.08)


def press(spec: str):
    """ctrl+s, shift+f10, down*9, a, 5"""
    rep = 1
    if "*" in spec:
        spec, n = spec.rsplit("*", 1)
        rep = int(n)
    parts = spec.lower().split("+")
    codes = [VK[p] if p in VK else ord(p.upper()) for p in parts]
    for _ in range(rep):
        for c in codes:
            u.keybd_event(c, 0, 0, 0)
            time.sleep(0.03)
        for c in reversed(codes):
            u.keybd_event(c, 0, 2, 0)
            time.sleep(0.03)
        time.sleep(0.1)


def set_clipboard(text: str):
    """Put text on the clipboard (CF_UNICODETEXT) with the Win32 API."""
    k32.GlobalAlloc.restype = w.HGLOBAL
    k32.GlobalAlloc.argtypes = [w.UINT, ctypes.c_size_t]
    k32.GlobalLock.restype = w.LPVOID
    k32.GlobalLock.argtypes = [w.HGLOBAL]
    k32.GlobalUnlock.argtypes = [w.HGLOBAL]
    u.SetClipboardData.argtypes = [w.UINT, w.HANDLE]
    u.SetClipboardData.restype = w.HANDLE
    data = ctypes.create_unicode_buffer(text)
    size = ctypes.sizeof(data)
    for _ in range(20):                      # another program may hold the clipboard for a moment
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise SystemExit("clipboard busy")
    try:
        u.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, size)    # GMEM_MOVEABLE
        p = k32.GlobalLock(h)
        ctypes.memmove(p, data, size)
        k32.GlobalUnlock(h)
        if not u.SetClipboardData(13, h):    # CF_UNICODETEXT; the clipboard owns h now
            raise SystemExit("SetClipboardData failed")
    finally:
        u.CloseClipboard()


def paste(text: str, enter=False):
    set_clipboard(text)
    press("ctrl+v")
    if enter:
        time.sleep(0.3)
        press("enter")


def shot(out, box=None, scale=1.0):
    from PIL import ImageGrab
    im = ImageGrab.grab(bbox=box)
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)))
    im.save(out)
    return out


# ------------------------------------------------------------------ HMI emulator (DIAScreen Off-line Simulation)
def hmi_origin():
    h = find("hmiapp")[0]
    p = w.POINT(0, 0)
    u.ClientToScreen(h, ctypes.byref(p))
    return h, p.x, p.y


# ------------------------------------------------------------------ simulator reads
class Sim:
    def __init__(self):
        from pymodbus.client import ModbusTcpClient
        from delta_mcp import addresses as A
        self.A = A
        self.c = ModbusTcpClient(SIM[0], port=SIM[1], timeout=2)
        if not self.c.connect():
            raise SystemExit(f"simulator not reachable on {SIM[0]}:{SIM[1]} (DIADesigner simulator running?)")

    def read(self, text):
        a = self.A.parse(text, None)
        if a.table == self.A.COIL:
            return bool(self.c.read_coils(a.offset, count=1, device_id=1).bits[0])
        if a.table == self.A.DISCRETE:
            return bool(self.c.read_discrete_inputs(a.offset, count=1, device_id=1).bits[0])
        reg = self.c.read_holding_registers(a.offset, count=1, device_id=1).registers[0]
        if a.bit is not None:
            return bool((reg >> a.bit) & 1)
        return reg - 0x10000 if a.dtype == "INT" and reg >= 0x8000 else reg

    def read_many(self, names):
        return {n: self.read(n) for n in names}


# ------------------------------------------------------------------ DIADesigner force (monitor table)
def dd_force(row_y, what, x=690):
    h = find("diadesigner")[0]
    to_front(h, maximise=False)
    click(x, row_y)
    time.sleep(0.3)
    press("shift+f10")
    time.sleep(0.5)
    press("down*9")
    press("right")
    time.sleep(0.3)
    n = {"on": 0, "off": 1, "release": 2}[what]
    if n:
        press(f"down*{n}")
    press("enter")
    time.sleep(1.0)


# ------------------------------------------------------------------ cli
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("windows")
    p = sp.add_parser("front"); p.add_argument("proc"); p.add_argument("--shot"); p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--keep-size", action="store_true")
    p = sp.add_parser("click"); p.add_argument("x", type=int); p.add_argument("y", type=int)
    p.add_argument("--double", action="store_true"); p.add_argument("--right", action="store_true")
    p.add_argument("--hold", type=float, default=0.0)
    p = sp.add_parser("keys"); p.add_argument("keys", nargs="+")
    p = sp.add_parser("paste"); p.add_argument("text"); p.add_argument("--enter", action="store_true")
    p = sp.add_parser("shot"); p.add_argument("out"); p.add_argument("--box"); p.add_argument("--scale", type=float, default=1.0)
    sp.add_parser("hmi-origin")
    p = sp.add_parser("hmi-shot"); p.add_argument("out"); p.add_argument("--tap", nargs=2, type=int)
    p.add_argument("--wait", type=float, default=2.0)
    p = sp.add_parser("hmi-hold"); p.add_argument("x", type=int); p.add_argument("y", type=int)
    p.add_argument("--read", required=True); p.add_argument("--secs", type=float, default=1.2)
    p = sp.add_parser("read"); p.add_argument("addr", nargs="+")
    p = sp.add_parser("dd-force"); p.add_argument("row_y", type=int); p.add_argument("what", choices=["on", "off", "release"])
    p.add_argument("--x", type=int, default=690)
    p = sp.add_parser("wait-file"); p.add_argument("path"); p.add_argument("--min-bytes", type=int, default=1)
    p.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args(argv)

    try:
        u.SetProcessDPIAware()
    except Exception:
        pass

    if a.cmd == "windows":
        for h, proc, title, r in windows():
            print(f"{proc:24s} {r} {title}")
    elif a.cmd == "front":
        h, proc, title, _ = find(a.proc)
        to_front(h, maximise=not a.keep_size)
        print(proc, "|", title)
        if a.shot:
            print("saved", shot(a.shot, scale=a.scale))
    elif a.cmd == "click":
        click(a.x, a.y, a.double, a.right, a.hold)
    elif a.cmd == "keys":
        for k in a.keys:
            press(k)
    elif a.cmd == "paste":
        paste(a.text, a.enter)
    elif a.cmd == "shot":
        box = tuple(int(v) for v in a.box.split(",")) if a.box else None
        print("saved", shot(a.out, box, a.scale))
    elif a.cmd == "hmi-origin":
        print("%d,%d" % hmi_origin()[1:])
    elif a.cmd == "hmi-shot":
        h, ox, oy = hmi_origin()
        to_front(h, maximise=False)
        if a.tap:
            click(ox + a.tap[0], oy + a.tap[1])
            time.sleep(a.wait)
        print("saved", shot(a.out, (ox, oy, ox + 1024, oy + 600)))
    elif a.cmd == "hmi-hold":
        names = [n.strip() for n in a.read.split(",") if n.strip()]
        sim = Sim()
        h, ox, oy = hmi_origin()
        to_front(h, maximise=False)
        print("before", sim.read_many(names))
        u.SetCursorPos(ox + a.x, oy + a.y)
        time.sleep(0.2)
        u.mouse_event(2, 0, 0, 0, 0)
        time.sleep(a.secs)
        print("held  ", sim.read_many(names))
        u.mouse_event(4, 0, 0, 0, 0)
        time.sleep(a.secs)
        print("after ", sim.read_many(names))
    elif a.cmd == "read":
        sim = Sim()
        for n in a.addr:
            print(f"{n:10s} {sim.read(n)}")
    elif a.cmd == "dd-force":
        dd_force(a.row_y, a.what, a.x)
        print("forced", a.what, "row y", a.row_y)
    elif a.cmd == "wait-file":
        t0, last = time.time(), -1
        while time.time() - t0 < a.timeout:
            n = os.path.getsize(a.path) if os.path.exists(a.path) else -1
            if n >= a.min_bytes and n == last:
                print(a.path, n, "bytes")
                return 0
            last = n
            time.sleep(5)
        raise SystemExit(f"timeout: {a.path} is {last} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
