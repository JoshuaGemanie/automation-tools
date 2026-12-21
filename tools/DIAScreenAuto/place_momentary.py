"""Select Elements > Button > Momentary in an open DIAScreen 1.9 window, then drag out one button.

Run with DIAScreen open on Screen_1 and visible (not minimised):
    python place_momentary.py --left 300 --top 200 --width 90 --height 40

--left/--top/--width/--height are screen pixels on the DIAScreen canvas (not panel pixels).
    python place_momentary.py --dump      writes uia_dump.txt: what Windows can see in DIAScreen.
Install once:  python -m pip install pywinauto

Each step first looks the control up by name; if DIAScreen's ribbon doesn't expose it, it clicks
a position relative to the window's top-left (measured on a maximised 1366x720 screenshot).
"""
import argparse
import time
from pathlib import Path

from pywinauto import Desktop, mouse
from pywinauto.keyboard import send_keys

# Fallback click positions, relative to the DIAScreen window's top-left corner.
ELEMENTS_TAB_OFF = (386, 43)
BUTTON_ARROW_OFF = (29, 115)     # dropdown arrow under the Button icon
MOMENTARY_OFF = (69, 181)        # "Momentary" in the open Button menu


def find_window(project=None):
    """Return the main DIAScreen window as a window specification (supports child_window).

    Main windows are titled "DIAScreen - <project> - [<screen>]" (e.g. "DIAScreen - DirectDrop - [1 - Screen_1]").
    With several projects open, `project` (or the DIASCREEN_PROJECT environment variable) says which one;
    without it the script stops rather than guess (it once picked another project's window).
    """
    import os
    import re
    project = project or os.environ.get("DIASCREEN_PROJECT")
    matches = Desktop(backend="uia").windows(title_re=r"^DIAScreen - .*", visible_only=True)
    if not matches:
        raise SystemExit("DIAScreen main window not found. Open DIAScreen first.")
    names = {w.window_text(): re.sub(r"^DIAScreen - (.*?)( - \[.*\])?\s*$", r"\1", w.window_text()) for w in matches}
    if project:
        matches = [w for w in matches if names[w.window_text()].lower() == project.strip().lower()]
        if not matches:
            raise SystemExit(f"No DIAScreen window has project '{project}' open. Open: "
                             + ", ".join(sorted(names.values())))
    elif len(matches) > 1:
        raise SystemExit("Several DIAScreen projects are open (" + ", ".join(sorted(names.values())) + "). Say "
                         "which: --project NAME, or set DIASCREEN_PROJECT=NAME. Or close the others.")
    win = Desktop(backend="uia").window(title=matches[0].window_text(), visible_only=True)
    win.set_focus()
    return win


def dump(win, path):
    """Write every control Windows can see inside DIAScreen, to learn the real names."""
    lines = []
    for e in win.wrapper_object().descendants():
        try:
            r = e.rectangle()
            lines.append(f"{e.element_info.control_type:14s} name={e.window_text()!r:40s} "
                         f"class={e.friendly_class_name()!r:18s} rect=({r.left},{r.top},{r.right},{r.bottom})")
        except Exception as ex:                      # a control may vanish mid-scan
            lines.append(f"? error {ex}")
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(lines)} controls written to {path}")


def by_name(roots, name, max_top=None, budget=3.0):
    """First visible control called `name` under any of `roots` (optionally above y=max_top).

    Gives up after `budget` seconds so a huge control tree can't stall the run.
    """
    deadline = time.monotonic() + budget
    for root in roots:
        try:
            items = root.descendants()
        except Exception:
            continue
        for e in items:
            if time.monotonic() > deadline:
                return None
            try:
                if e.window_text() != name or not e.is_visible():
                    continue
                if max_top is not None and e.rectangle().top > max_top:
                    continue
                return e
            except Exception:
                continue
    return None


def click_at(x, y):
    mouse.click(button="left", coords=(int(x), int(y)))


def open_button_menu(win, left, top):
    tab = by_name([win.wrapper_object()], "Elements")
    if tab is not None:
        print("Elements tab: found by name")
        tab.click_input()
    else:
        print("Elements tab: not exposed, clicking by position")
        click_at(left + ELEMENTS_TAB_OFF[0], top + ELEMENTS_TAB_OFF[1])
    time.sleep(0.5)

    btn = by_name([win.wrapper_object()], "Button", max_top=top + 160)   # ribbon is near the top
    if btn is not None:
        r = btn.rectangle()
        print(f"Button: found by name at ({r.left},{r.top},{r.right},{r.bottom}), clicking its arrow")
        click_at((r.left + r.right) // 2, r.bottom - 8)
    else:
        print("Button: not exposed, clicking its arrow by position")
        click_at(left + BUTTON_ARROW_OFF[0], top + BUTTON_ARROW_OFF[1])
    time.sleep(0.5)


def pick_momentary(win, left, top):
    # The popup menu may be its own top-level window, so look in DIAScreen's windows only
    # (same process as the main window), never in every window on the desktop.
    main = win.wrapper_object()
    roots = [main] + Desktop(backend="uia").windows(process=main.process_id(), visible_only=True)
    item = by_name(roots, "Momentary")
    if item is not None:
        print("Momentary: found by name")
        item.click_input()
    else:
        print("Momentary: not exposed, clicking by position")
        click_at(left + MOMENTARY_OFF[0], top + MOMENTARY_OFF[1])
    time.sleep(0.5)


def place(x, y, width, height):
    """Drag out the button on the canvas (screen pixels)."""
    mouse.move(coords=(x, y))
    mouse.press(button="left", coords=(x, y))
    steps = 10
    for i in range(1, steps + 1):
        mouse.move(coords=(x + width * i // steps, y + height * i // steps))
        time.sleep(0.03)
    mouse.release(button="left", coords=(x + width, y + height))


def type_into(edit, text):
    edit.click_input()
    send_keys("^a")
    send_keys(str(text), with_spaces=True)


def find_dialog(pid, timeout=6.0):
    """The Momentary properties window: any visible DIAScreen window whose title starts with 'Momentary'."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for w in Desktop(backend="uia").windows(process=pid, visible_only=True):
            try:
                if w.window_text().startswith("Momentary"):
                    return w
            except Exception:
                pass
        time.sleep(0.3)
    return None


def fill_dialog(x, y, w, h, name, press_ok, pid):
    """The element's properties dialog opens on a double-click: set exact panel coordinates (and name)."""
    d = find_dialog(pid)
    if d is None:
        print("Properties dialog did not appear: set the values by hand.")
        return
    r = d.rectangle()
    edits = [e for e in d.descendants(control_type="Edit")]
    if name:
        desc = [e for e in edits if e.rectangle().left < r.left + 250 and e.window_text().startswith("Momentary")]
        if desc:
            type_into(desc[0], name)
            print(f"Element Description: {name}")
        else:
            print("Element Description field not found: set the name by hand.")
    if None not in (x, y, w, h):
        tab = by_name([d], "Coord.")
        if tab is not None:
            tab.click_input()
        else:
            click_at(r.left + 203, r.top + 70)               # fallback: the Coord. tab
        time.sleep(0.4)
        # Coordinate edits are in the right-hand panel: row 1 = X, Y; row 2 = Width, Height.
        coords = sorted((e for e in d.descendants(control_type="Edit") if e.rectangle().left > r.left + 250),
                        key=lambda e: (e.rectangle().top // 10, e.rectangle().left))
        if len(coords) >= 4:
            for edit, val in zip(coords[:4], (x, y, w, h)):
                type_into(edit, val)
            print(f"Coordinates set: X={x} Y={y} W={w} H={h}")
        else:
            print(f"Found {len(coords)} coordinate fields (need 4): set X/Y/W/H by hand.")
    if press_ok:
        ok = by_name([d], "OK")
        if ok is not None:
            ok.click_input()
        else:
            click_at(r.left + 625, r.top + 665)               # fallback: OK button
        print("OK pressed.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--left", type=int)
    ap.add_argument("--top", type=int)
    ap.add_argument("--width", type=int, default=90)
    ap.add_argument("--height", type=int, default=40)
    ap.add_argument("--x", type=int, help="exact panel X to type into the Coord. tab")
    ap.add_argument("--y", type=int, help="exact panel Y")
    ap.add_argument("--w", type=int, help="exact panel width")
    ap.add_argument("--h", type=int, help="exact panel height")
    ap.add_argument("--name", help="Element Description to type in")
    ap.add_argument("--ok", action="store_true", help="press OK after filling the dialog (default: leave it open)")
    ap.add_argument("--dump", action="store_true", help="list DIAScreen's controls to uia_dump.txt and stop")
    a = ap.parse_args()

    win = find_window()
    if a.dump:
        dump(win, Path(__file__).with_name("uia_dump.txt"))
        return
    if a.left is None or a.top is None:
        ap.error("--left and --top are required")

    r = win.wrapper_object().rectangle()
    open_button_menu(win, r.left, r.top)
    pick_momentary(win, r.left, r.top)
    place(a.left, a.top, a.width, a.height)
    print(f"Momentary button drawn at canvas ({a.left},{a.top}) size {a.width}x{a.height}.")
    if any(v is not None for v in (a.x, a.y, a.w, a.h)) or a.name:
        time.sleep(0.5)
        # Properties open on a double-click of the new button (centre of what was dragged).
        mouse.double_click(button="left", coords=(a.left + a.width // 2, a.top + a.height // 2))
        fill_dialog(a.x, a.y, a.w, a.h, a.name, a.ok, win.wrapper_object().process_id())


if __name__ == "__main__":
    main()
