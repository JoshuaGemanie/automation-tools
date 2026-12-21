"""hmi_add_element.py - add one display/entry to a DIAScreen screen in a few commands.

The steps that took 25-35 tool calls for D50/D51/D52 (2026-12-08), as one script.
Guide: HMI_ADD_ELEMENT_GUIDE.md (same folder).

  1. Edit the page in StitchHMIdesign/<project>/gen.py by hand (text, new box, DIA_TAGS row).
  2. background   gen.py -> restore the other pages -> generate.py -> check nothing moved
                  -> copy the SVG to the build folder -> render a PNG to look at.       (no mouse)
  3. ds-import    DIAScreen: import the SVG to a NEW bank, set it on the screen, Ctrl+S, close.  (MOUSE)
  4. clone        .dpa file: copy an element, new address / tag / position, compare.   (no mouse;
                  DIAScreen must not have the file open)
  5. ds-open      reopen DIAScreen on the .dpa, open the screen, zoom 50 %, screenshot.  (MOUSE)
  6. check        every HMI address against the PLC project (check_vs_plc.py).         (no mouse)

Mouse steps use the PC: ask the user first (memory: ask-before-using-the-pc).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
STITCH = HERE.parent / "StitchHMIdesign"
SIMKIT = HERE.parent / "SimTestKit"
DIASCREEN_EXE = r"C:\Program Files (x86)\Delta Industrial Automation\DIAStudio\DIAScreen 1.9\DIAScreen.exe"
CHECK_VS_PLC = Path(r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\projects\HMI_dpa_work\check_vs_plc.py")
PROJECT_TAB = (25, 683)  # DIAScreen left dock: "Project" tab (when "Output" is showing), maximised on 1366x768
sys.path.insert(0, str(HERE))


def run(cmd, cwd=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        sys.exit(f"FAILED ({r.returncode}): {' '.join(map(str, cmd))}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r


# ----------------------------------------------------------------------------- background (no mouse)
def cmd_background(a):
    proj = STITCH / a.project
    page = proj / a.page
    if not (proj / "gen.py").is_file() or not page.is_dir():
        sys.exit(f"not found: {proj / 'gen.py'} or page folder {page}")
    boxes_file = page / "generated" / "boxes_after.json"
    old = json.loads(boxes_file.read_text(encoding="utf-8")) if boxes_file.is_file() else {}

    # gen.py rewrites every page and strips the editor layer from the others: keep them as they were
    bak = proj / "_bak_auto"
    shutil.rmtree(bak, ignore_errors=True)
    pages = list(proj.glob("*/code.html"))
    for p in pages:
        (bak / p.parent.name).mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, bak / p.parent.name / "code.html")
    print(run([sys.executable, "gen.py"], cwd=proj).stdout.strip().splitlines()[-1])
    for p in pages:
        if p.parent.name == a.page:
            continue
        b = bak / p.parent.name / "code.html"
        if p.read_bytes() != b.read_bytes():
            shutil.copy2(b, p)
            print("restored", p.parent.name)

    out = run([sys.executable, str(STITCH / "editor" / "generate.py"), f"{a.project}/{a.page}", "--no-render"], cwd=STITCH)
    print(out.stdout.strip().splitlines()[0] if out.stdout.strip() else "generate.py: no output")

    new = json.loads(boxes_file.read_text(encoding="utf-8"))
    def differs(p, q):  # a box is [x, y, w, h], or null when the element is hidden
        return (p is None) != (q is None) or (p is not None and any(abs(x - y) >= 1 for x, y in zip(p, q)))
    moved = [k for k in old if k in new and differs(old[k], new[k])]
    added = [k for k in new if k not in old]
    gone = [k for k in old if k not in new]
    for k in moved:
        print(f"MOVED   {k}: {old[k]} -> {new[k]}")
    for k in added:
        print(f"new     {k}: {new[k]}  (x, y, w, h)")
    for k in gone:
        print(f"GONE    {k}")
    for k in a.show or []:
        print(f"show    {k}: {new.get(k)}")
    if not moved and not gone:
        print("ok: no existing box moved")

    build = proj / a.build
    build.mkdir(exist_ok=True)
    svg = build / f"{a.name}.svg"
    if svg.exists() and not a.overwrite:
        sys.exit(f"{svg} exists - pick a new --name (DIAScreen keeps pictures by name) or --overwrite")
    shutil.copy2(page / "generated" / "background.svg", svg)
    png = Path(a.png) if a.png else build / f"{a.name}.png"
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1024, "height": 600})
        pg.goto(svg.resolve().as_uri())
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(png))
        b.close()
    print("svg", svg)
    print("png", png, "(look at it before importing)")
    if moved or gone:
        sys.exit(2)


# ----------------------------------------------------------------------------- DIAScreen helpers (mouse)
def _simkit():
    sys.path.insert(0, str(SIMKIT))
    import simkit
    return simkit


def _front_diascreen():
    k = _simkit()
    hs = k.find("diascreen")
    if not hs:
        sys.exit("DIAScreen is not running")
    k.to_front(hs[0], maximise=False)
    time.sleep(0.5)
    return k


def _main_window(project):
    os.environ["DIASCREEN_PROJECT"] = project
    from place_momentary import find_window
    return find_window(project).wrapper_object()


def _close_picture_bank():
    import win32con
    import win32gui
    from pywinauto import Desktop
    for x in Desktop(backend="win32").windows(visible_only=True):
        if "Picture Bank" in x.window_text():
            win32gui.PostMessage(x.handle, win32con.WM_CLOSE, 0, 0)
            print("closed", x.window_text())
    time.sleep(1)


def _diascreen_running():
    import psutil
    return any((p.info["name"] or "").lower() == "diascreen.exe" for p in psutil.process_iter(["name"]))


def _save_close(dpa):
    k = _front_diascreen()
    before = dpa.stat().st_mtime if dpa else None
    k.press("ctrl+s")
    time.sleep(4)
    if dpa and dpa.stat().st_mtime == before:
        print("WARNING: the .dpa time did not change after Ctrl+S (nothing to save, or the save failed)")
    import win32con
    import win32gui
    from pywinauto import Desktop
    for x in Desktop(backend="win32").windows(visible_only=True):
        if x.window_text().startswith("DIAScreen"):
            win32gui.PostMessage(x.handle, win32con.WM_CLOSE, 0, 0)
            print("close sent:", x.window_text())
    for i in range(30):
        time.sleep(1)
        if not _diascreen_running():
            print("DIAScreen closed after", i + 1, "s")
            return
    sys.exit("DIAScreen still running (a dialog open?) - look at the screen")


def cmd_ds_import(a):
    svg = Path(a.svg).resolve()
    if not svg.is_file():
        sys.exit(f"not found: {svg}")
    k = _front_diascreen()
    imp = [sys.executable, "-u", "import_pictures.py", str(svg), "--bank", a.bank, "--project", a.project]
    r = run(imp, cwd=HERE, check=False)
    if "Project pane" in (r.stdout + r.stderr):  # the Output tab is showing instead of the Project tree
        print("Project tree hidden - clicking the Project tab")
        k.click(*PROJECT_TAB)
        time.sleep(1)
        r = run(imp, cwd=HERE, check=False)
    print("\n".join((r.stdout + r.stderr).strip().splitlines()[-4:]))
    if r.returncode or "imported" not in r.stdout:
        sys.exit("import failed - see above")
    _close_picture_bank()
    from place_elements import open_screen
    from draw_buttons import deselect
    from build_screen import Builder
    w = _main_window(a.project)
    open_screen(w, str(a.screen))
    time.sleep(1.5)
    deselect(Builder(w).click_at)
    time.sleep(0.5)
    x, y = a.click
    r = run([sys.executable, "-u", "set_pictures.py", "--box", str(x), str(y), "10", "10",
             "--bank", a.bank, "--tiles", "0"], cwd=HERE, check=False)
    print(r.stdout[-600:], r.stderr[-400:])
    if r.returncode or "Picture Name now" not in r.stdout:
        sys.exit("set_pictures failed - the --click point must hit only the background (no other element there)")
    if a.no_save:
        return
    _save_close(Path(a.dpa) if a.dpa else None)


def cmd_ds_open(a):
    dpa = Path(a.dpa).resolve()
    if not _diascreen_running():
        subprocess.Popen([DIASCREEN_EXE, str(dpa)])
    from pywinauto import Desktop
    for i in range(90):
        if [x for x in Desktop(backend="win32").windows(visible_only=True)
                if x.window_text().startswith(f"DIAScreen - {dpa.stem}")]:
            print("open after", i, "s")
            break
        time.sleep(1)
    else:
        sys.exit("DIAScreen window did not appear in 90 s")
    time.sleep(3)
    from place_elements import open_screen
    from build_screen import Builder
    import pictures
    w = _main_window(dpa.stem)
    open_screen(w, str(a.screen))
    time.sleep(2)
    print("zoom", a.zoom, ":", pictures.reset_zoom(Builder(w), a.zoom))
    if a.shot:
        time.sleep(1)
        _simkit().shot(a.shot)
        print("shot", a.shot)


def cmd_ds_save_close(a):
    _save_close(Path(a.dpa) if a.dpa else None)


# ----------------------------------------------------------------------------- clone (no mouse)
def cmd_clone(a):
    from dpa_file import Dpa
    from dpa_cli import Project, key, set_key, wtext
    src = Path(a.dpa).resolve()
    if not a.force:
        from pywinauto import Desktop
        if [x for x in Desktop(backend="win32").windows(visible_only=True)
                if x.window_text().startswith(f"DIAScreen - {src.stem}")]:
            sys.exit(f"DIAScreen has {src.stem} open - save and close it first (ds-save-close), "
                     "or it overwrites this edit on its next save")
    d = Dpa.load(str(src))
    p = Project(d)
    s = p.screen(a.screen)
    t = d.text
    blocks = {key(t[x:y], "nPartsID"): (x, y) for x, y in s["elements"]}
    from_screen = a.from_screen or a.screen
    src_blocks = blocks if from_screen == a.screen else {
        key(t[x:y], "nPartsID"): (x, y) for x, y in p.screen(from_screen)["elements"]}
    if str(a.src) not in src_blocks:
        sys.exit(f"element #{a.src} not on screen {from_screen} (ids: {sorted(src_blocks, key=int)})")
    if from_screen != a.screen:
        print(f"copying #{a.src} from screen {from_screen} to screen {a.screen}")
    x0, y0 = src_blocks[str(a.src)]
    blk = t[x0:y0]

    addrs = sorted(set(re.findall(r"\}\d+@([A-Za-z]+[0-9.]+)\r\n", blk)))
    maps = dict(m.split("=", 1) for m in a.map) if a.map else {}
    if not maps:
        if len(addrs) != 1:
            sys.exit(f"#{a.src} uses addresses {addrs}: give --map OLD=NEW for each")
        maps = {addrs[0]: a.addr}
    new = blk
    for o, n in maps.items():
        cnt = new.count(f"@{o}\r\n")
        if not cnt:
            sys.exit(f"@{o} not in #{a.src} (it uses {addrs})")
        new = new.replace(f"@{o}\r\n", f"@{n}\r\n")
        print(f"address {o} -> {n} ({cnt} refs)")

    tags = sorted(set(re.findall(r"Default_Tag_Table\.(\w+)", blk)))
    if tags:
        if not a.tag or len(tags) != 1:
            sys.exit(f"#{a.src} is bound to DIA tag(s) {tags}: give --tag NEWTAG (one tag only supported)")
        new = new.replace(f"Default_Tag_Table.{tags[0]}", f"Default_Tag_Table.{a.tag}")
        print(f"tag {tags[0]} -> {a.tag}")

    for k_, v in (("X", a.x), ("Y", a.y), ("Width", a.w), ("Height", a.h)):
        if v is not None:
            new = set_key(new, k_, str(v))
    nid = max(int(i) for i in blocks) + 1
    new, n = re.subn(rf"\r\nnPartsID={a.src}\r\n", f"\r\nnPartsID={nid}\r\n", new, count=1)
    assert n == 1
    m = re.search(r"\r\nwDescTextLen0=(\d+)\r\n", new)
    if m:
        old_desc = new[m.end():m.end() + int(m.group(1))].encode("latin-1").decode("utf-16-le").rstrip("\0")
        nd = wtext(re.sub(r"_\d+$", "", old_desc) + f"_{nid:03d}")
        new = new[:m.start()] + f"\r\nwDescTextLen0={len(nd)}\r\n" + nd + new[m.end() + int(m.group(1)):]
    last_end = max(e for _, e in s["elements"])
    d.text = t[:last_end] + new + t[last_end:]
    backup = src.with_name(f"{src.stem}_before_{a.addr}_{datetime.now():%H%M%S}{src.suffix}")
    shutil.copy2(src, backup)
    print("backup", backup)
    d.save(str(src))

    d2 = Dpa.load(str(src))
    for x, y in Project(d2).screen(a.screen)["elements"]:
        bb = d2.text[x:y]
        if key(bb, "nPartsID") in (str(a.src), str(nid)):
            print(f"#{key(bb, 'nPartsID')} at {key(bb, 'X')},{key(bb, 'Y')} {key(bb, 'Width')}x{key(bb, 'Height')}",
                  re.findall(r"(?:Read|Write)Var=([^\r\n]+)", bb), re.findall(r"Default_Tag_Table\.(\w+)", bb))
    r = run([sys.executable, "dpa_cli.py", "compare", str(backup), str(src)], cwd=HERE, check=False)
    print("\n".join(l for l in r.stdout.splitlines() if " 0 differences" not in l))


# ----------------------------------------------------------------------------- check (no mouse)
def cmd_check(a):
    r = run([sys.executable, str(CHECK_VS_PLC), a.dpa, a.plc], check=False)
    print("\n".join(r.stdout.strip().splitlines()[-4:]), r.stderr[-500:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    b = sp.add_parser("background", help="regenerate one page's background SVG (no mouse)")
    b.add_argument("--project", default="bagmaker_test_v1", help="folder under StitchHMIdesign")
    b.add_argument("--page", required=True, help="page folder, e.g. bm_infeed")
    b.add_argument("--name", required=True, help="new picture name, e.g. bg1208d_02_bm_infeed (must be new)")
    b.add_argument("--build", default="build_bg1207", help="folder for the SVGs, under the project")
    b.add_argument("--png", help="where to write the check PNG (default: next to the SVG)")
    b.add_argument("--show", nargs="*", help="box ids to print")
    b.add_argument("--overwrite", action="store_true")
    b.set_defaults(f=cmd_background)

    i = sp.add_parser("ds-import", help="MOUSE: import the SVG to a new bank, set it on the screen, save, close")
    i.add_argument("--svg", required=True)
    i.add_argument("--bank", required=True, help="NEW bank name, e.g. BG1208L (<=20 pictures per bank)")
    i.add_argument("--screen", type=int, required=True)
    i.add_argument("--click", type=int, nargs=2, required=True, metavar=("X", "Y"),
                   help="a point on the screen where only the background is (e.g. 295 485 on BM Infeed)")
    i.add_argument("--project", default="NewHMI2_Test")
    i.add_argument("--dpa", help="the .dpa, to check that Ctrl+S wrote it")
    i.add_argument("--no-save", action="store_true", help="leave DIAScreen open, unsaved")
    i.set_defaults(f=cmd_ds_import)

    c = sp.add_parser("clone", help="copy an element in the .dpa with a new address/position (no mouse)")
    c.add_argument("--dpa", required=True)
    c.add_argument("--screen", type=int, required=True)
    c.add_argument("--src", type=int, required=True, help="element id to copy (dpa_cli.py list --screen N)")
    c.add_argument("--from-screen", type=int,
                   help="screen the --src element is on, when it isn't --screen (copy across screens)")
    c.add_argument("--addr", required=True, help="new address, e.g. D52 (used when the source has one address)")
    c.add_argument("--map", nargs="*", help="OLD=NEW for each address when the source has several")
    c.add_argument("--tag", help="new DIA tag name, if the source is bound by tag")
    c.add_argument("--x", type=int)
    c.add_argument("--y", type=int)
    c.add_argument("--w", type=int)
    c.add_argument("--h", type=int)
    c.add_argument("--force", action="store_true", help="skip the 'DIAScreen has it open' check")
    c.set_defaults(f=cmd_clone)

    o = sp.add_parser("ds-open", help="MOUSE: open the .dpa in DIAScreen, open the screen, zoom 50 %%")
    o.add_argument("--dpa", required=True)
    o.add_argument("--screen", type=int, required=True)
    o.add_argument("--zoom", type=int, default=50)
    o.add_argument("--shot", help="screenshot path")
    o.set_defaults(f=cmd_ds_open)

    s = sp.add_parser("ds-save-close", help="MOUSE: Ctrl+S in DIAScreen and close it")
    s.add_argument("--dpa")
    s.set_defaults(f=cmd_ds_save_close)

    k = sp.add_parser("check", help="HMI addresses vs the PLC project (no mouse)")
    k.add_argument("--dpa", required=True)
    k.add_argument("--plc", required=True, help="DIADesigner project folder with DiaTag/")
    k.set_defaults(f=cmd_check)

    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
