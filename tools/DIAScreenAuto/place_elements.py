"""Place one of every DIAScreen element (every enabled entry of every Elements-ribbon menu) on a screen,
side by side in rows, each labelled with its type name where it has a Text property.

Run with DIAScreen open and maximised:
    python place_elements.py --list                         # the catalogue, numbered; clicks nothing
    python place_elements.py --zoom 50 --dry-run            # the plan; clicks nothing
    python place_elements.py --zoom 50                      # place all of them on the open screen
    python place_elements.py --zoom 50 --screen sensors     # open screen "2 - sensors" first (name or number)
    python place_elements.py --zoom 50 --size 120 60        # element size, panel px (default 80 45)
    python place_elements.py --zoom 50 --only Meter Drawing "Numeric Entry"   # just these groups / items
    python place_elements.py --zoom 50 --from 40            # carry on from element 40 after a stop
Other options: --start X Y (first element's top-left, panel px), --gap, --page W H, --no-labels.
--zoom must match DIAScreen's zoom box (bottom right). The screen must be scrolled to its top-left.
Elements that would land outside the visible view are skipped, never drawn off it. Ctrl+C stops.

Menu entries that are greyed out in DIAScreen 1.9 for this HMI model (Mold Thickness Control Curve,
Text List, CODESYS Tag Monitor, Ladder Monitor Screen, Camera/VGA/Video/SNC/IMM/CAD-CAM, Flow Editor)
and the Custom keyboard submenu are left out.
"""
import argparse
import re
import sys
import time

from draw_buttons import (_MENU_Y as _BUTTON_Y, VIEW_EDGE, deselect, layout, literal_keys, props_rows,
                          row_names, shows_screen, text_value_cell, to_screen, visible)

_STEP = 22


def _items(*names, first=137):
    """Menu entries 22 px apart starting at y=first (screen y with the ribbon control's bottom at 124)."""
    return {n: first + _STEP * i for i, n in enumerate(names)}


# Every enabled menu entry: group -> {entry: screen y}, measured on maximised 1366x768 screenshots
# (DIAScreen Images/*.png) with the ribbon controls' bottom edge at y=124.
MENUS = {
    "Button": dict(_BUTTON_Y),
    "Meter": _items("Meter(1)", "Meter(2)", "Meter(3)", "Meter(4)"),
    "Bar": _items("Normal", "Differential"),
    "Pipe": _items("Pipe(1)", "Pipe(2)", "Pipe(3)", "Pipe(4)", "Pipe(5)", "Pipe(6)", "Pipe(7)", "Flow Block"),
    "Pie": _items("Pie(1)", "Pie(2)", "Pie(3)", "Pie(4)", "Pie chart"),
    "Indicator": _items("Multistate Indicator", "Range Indicator", "Simple Indicator"),
    "Data Display": _items("Numeric Display", "Character Display", "Date Display", "Time Display",
                           "Week Display", "General Message Display", "Moving Sign", "QR Code Display",
                           "Barcode"),
    "Graphic": _items("State Graphic", "Animated Graphic", "Real-time Image", "GIF Viewer"),
    "Input": _items("Numeric Entry", "Character Entry", "Barcode Input", "Multi-language Input",
                    "Multi-line Text Input"),
    "Curve": _items("Trend Graph", "X-Y Chart", "X-Y Distribution", "Curve Input"),
    "Keypad": _items("Keypad(1)", "Keypad(2)", "Keypad(3)"),
    "List": {**_items("ComboBox", "Drop-down Menu", "ListBox", "GridBox", "PDF Viewer", "Text Viewer",
                      "Recipe Viewer", "FTP File List"),
             "File Browser": 357, "Picture Viewer": 379},          # 313/335 are greyed out
    "Analog": _items("Slider"),
    "Frame and Multimedia": {"Embedded Subscreen": 137, "Invisible Frame": 181, "VNC Viewer": 339},
    "Basic Shape": _items("Rhombus", "Right Triangle", "Pentagon", "Pie Chart", "Arc", "Hexagon",
                          "Star Shape", "Triangle", "Hollow Circle", "Stop Circle", "1/4 Arc"),
    "Drawing": _items("Line", "Rectangle", "Circle", "Polygon", "Text", "Scale", "Table"),
}
MENU_BOTTOM = 124            # ribbon controls' bottom edge in those screenshots

# Fallback when a ribbon control isn't found by name: its left edge in the screenshots
# (the menu opens with the same left edge), relative to the Button control's left (8).
RIBBON_LEFT = {"Button": 8, "Meter": 51, "Bar": 93, "Pipe": 135, "Pie": 177, "Indicator": 219,
               "Data Display": 270, "Graphic": 321, "Input": 366, "Curve": 408, "Keypad": 450,
               "List": 492, "Analog": 534, "Frame and Multimedia": 576, "Basic Shape": 647, "Drawing": 692}
RIBBON_WIDTH = {"Frame and Multimedia": 70, "Data Display": 50, "Basic Shape": 44}   # others ~42

CLICK_SHAPES = {("Drawing", "Polygon"), ("Pipe", "Flow Block")}   # click points + right-click, not a drag


def catalogue():
    return [(g, item, y) for g, items in MENUS.items() for item, y in items.items()]


def pick(only):
    """Catalogue entries matching --only (group names, entry names, or 'Group:Entry'), in catalogue order."""
    cat = catalogue()
    if not only:
        return cat
    want, bad = set(), []
    for o in only:
        key = o.strip().lower()
        hits = [c for c in cat if key in (c[0].lower(), c[1].lower(), f"{c[0]}:{c[1]}".lower())]
        if not hits:
            bad.append(o)
        want.update(hits)
    if bad:
        sys.exit(f"Unknown group/element: {', '.join(bad)}. See: python place_elements.py --list")
    return [c for c in cat if c in want]


def _norm(s):
    return re.sub(r"\s+", " ", s or "").strip().lower()


def ribbon_controls(main_w, budget=20.0):  # was 6.0: the scan took 7.5 s on 2026-12-15, so Button was never found
    """{group: rect} of the Elements-ribbon controls found by name (one scan of the ribbon area)."""
    r = main_w.rectangle()
    wanted = {_norm(g): g for g in MENUS}
    found, deadline = {}, time.monotonic() + budget
    for e in main_w.descendants():
        if time.monotonic() > deadline or len(found) == len(wanted):
            break
        try:
            g = wanted.get(_norm(e.window_text()))
            if g and g not in found and e.is_visible():
                er = e.rectangle()
                if er.top < r.top + 160 and er.bottom - er.top > 30:      # the big ribbon control
                    found[g] = (er.left, er.top, er.right, er.bottom)
        except Exception:
            continue
    return found


def control_rects(main_w):
    """{group: (left, top, right, bottom)} for every group: by name, else offset from the Button control."""
    found = ribbon_controls(main_w)
    if "Button" not in found:
        sys.exit("Could not find the Button control on the Elements ribbon (is the Elements tab showing?).")
    bl, bt, br, bb = found["Button"]
    out, guessed = {}, []
    for g in MENUS:
        if g in found:
            out[g] = found[g]
        else:
            left = bl + RIBBON_LEFT[g] - RIBBON_LEFT["Button"]
            out[g] = (left, bt, left + RIBBON_WIDTH.get(g, 42), bb)
            guessed.append(g)
    if guessed:
        print("Ribbon controls placed by offset from Button (not exposed by name): " + ", ".join(guessed))
    return out


def open_screen(main_w, want):
    """Open screen `want` (its name, e.g. 'sensors', or number, e.g. '2') from the Project tree."""
    key = want.strip().lower()

    def matches(name):
        m = re.fullmatch(r"\s*(\d+)\s*-\s*(.+?)\s*", name or "")
        return bool(m) and key in (m.group(1), m.group(2).lower(), name.strip().lower())

    title = main_w.window_text()
    m = re.search(r"\[(.+)\]\s*$", title)
    if m and matches(m.group(1)):
        print(f"Screen {m.group(1)} is already open.")
        return
    items = main_w.descendants(control_type="TreeItem")
    hit = next((t for t in items if matches(t.window_text())), None)
    if hit is None:                                   # the Screen branch may be collapsed
        for t in items:
            if t.window_text() == "Screen":
                try:
                    t.expand()
                    time.sleep(0.5)
                except Exception:
                    pass
        items = main_w.descendants(control_type="TreeItem")
        hit = next((t for t in items if matches(t.window_text())), None)
    if hit is None:
        names = [t.window_text() for t in items if re.fullmatch(r"\s*\d+\s*-.+", t.window_text() or "")]
        sys.exit(f"Screen '{want}' not found in the Project tree. Screens: {', '.join(names) or '(none seen)'}")
    name = hit.window_text()
    try:
        hit.iface_scroll_item.ScrollIntoView()        # the tree may be scrolled past it
        time.sleep(0.2)
    except Exception:
        pass
    hit.double_click_input()
    for _ in range(20):
        time.sleep(0.3)
        if main_w.window_text().rstrip().endswith(f"[{name}]"):
            print(f"Opened screen {name}.")
            time.sleep(0.8)
            return
    sys.exit(f"Double-clicked '{name}' but the window title still says: {main_w.window_text()}")


def other_windows(pid, main_handle, main_w=None):
    """Visible DIAScreen windows besides the main one: top-level ones, plus dialogs owned by the main
    window (e.g. 'Screen property setting'), which UIA lists as its children."""
    from pywinauto import Desktop
    out = {}
    if main_w is not None:
        try:
            for w in main_w.children(control_type="Window"):
                out[w.handle or ("untitled-handle", w.window_text())] = w.window_text()
        except Exception:
            pass
    for w in Desktop(backend="uia").windows(process=pid, visible_only=True):
        try:
            if w.handle != main_handle:
                out[w.handle] = w.window_text()
        except Exception:
            pass
    return out


def _glide_click(cx, cy, button="left"):
    from pywinauto import mouse
    for d in (6, 3, 0):                       # glide in so the canvas sees the pointer arrive
        mouse.move(coords=(cx - d, cy - d))
        time.sleep(0.08)
    time.sleep(0.1)
    mouse.press(button=button, coords=(cx, cy))
    time.sleep(0.1)
    mouse.release(button=button, coords=(cx, cy))
    time.sleep(0.4)


def click_shape(x, y, w, h):
    """Polygon: left-click each corner, right-click to finish (tested 2026-11-23).
    Double-click discards it and opens Screen Properties; Enter and Escape don't finish it, and while
    it is unfinished EVERY left click (even off the page) adds a corner."""
    pts = [(x + w // 2, y), (x + w, y + h), (x, y + h)]
    for p in pts:
        _glide_click(*p)
    _glide_click(*pts[-1], button="right")


def place_reverse(x, y, w, h):
    """Drag from the bottom-right corner to the top-left: starts clear of a neighbour's spilled label."""
    from pywinauto import mouse
    mouse.move(coords=(x + w, y + h))
    mouse.press(button="left", coords=(x + w, y + h))
    for i in range(1, 11):
        mouse.move(coords=(x + w - w * i // 10, y + h - h * i // 10))
        time.sleep(0.03)
    mouse.release(button="left", coords=(x, y))


def try_label(main_w, label, click_at, send_keys):
    """Type `label` into the Properties pane's Text row if the selected element has one. Never guesses."""
    pt = None
    for _ in range(3):
        pt = text_value_cell(main_w)
        if pt is not None:
            break
        time.sleep(0.4)
    if pt is None:
        return False
    click_at(*pt)
    time.sleep(0.3)
    send_keys("^a")
    send_keys(literal_keys(label), with_spaces=True)
    send_keys("{TAB}")          # Tab commits; Enter would add a line break to the (multi-line) Text cell
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--screen", help="screen to place them on: its name (sensors) or number (2). "
                                     "Default: the screen that is open")
    ap.add_argument("--size", type=int, nargs=2, default=(80, 45), metavar=("W", "H"), help="panel px")
    ap.add_argument("--start", type=int, nargs=2, default=(20, 20), metavar=("X", "Y"), help="panel px")
    ap.add_argument("--gap", type=int, default=8, help="panel px")
    ap.add_argument("--page", type=int, nargs=2, default=(1024, 600), metavar=("W", "H"))
    ap.add_argument("--zoom", type=float, help="DIAScreen zoom in percent, as its zoom box shows (e.g. 50)")
    ap.add_argument("--only", nargs="+", metavar="NAME", help="only these groups / elements")
    ap.add_argument("--from", dest="first", type=int, default=1, metavar="N", help="start at element N")
    ap.add_argument("--numbers", type=int, nargs="+", metavar="N",
                    help="only these plan numbers, in their usual spots (redo the ones a run reported)")
    ap.add_argument("--no-labels", action="store_true", help="don't type the type name into Text")
    ap.add_argument("--list", action="store_true", help="print the catalogue and stop")
    ap.add_argument("--dry-run", action="store_true", help="print the plan; click nothing")
    a = ap.parse_args()

    if a.list:
        for i, (g, item, _) in enumerate(catalogue(), 1):
            print(f"{i:3d}. {g:22s} {item}")
        return
    if a.zoom is None:
        ap.error("--zoom is required (the % in DIAScreen's zoom box, bottom right), e.g. --zoom 50")
    zoom = a.zoom / 100

    plan = pick(a.only)
    spots = layout(len(plan), a.start, a.size, a.gap, a.page)
    jobs, hidden = [], 0
    for i, ((g, item, y), (px, py)) in enumerate(zip(plan, spots), 1):
        rect = to_screen(px, py, a.size[0], a.size[1], zoom)
        ok = visible(rect)
        hidden += not ok
        print(f"{i:3d}. {g + ' > ' + item:42s} panel ({px},{py})" + ("" if ok else "   ! off the view: skipped"))
        if ok and i >= a.first and (not a.numbers or i in a.numbers):
            jobs.append((i, g, item, y, rect))
    if len(spots) < len(plan):
        print(f"! only {len(spots)} of {len(plan)} fit on the {a.page[0]}x{a.page[1]} page at "
              f"{a.size[0]}x{a.size[1]}: use a smaller --size or --only.")
    if hidden:
        print("! some are outside the visible view: zoom out in DIAScreen and pass that --zoom.")
    if a.dry_run or not jobs:
        return

    from pywinauto.keyboard import send_keys
    from place_momentary import by_name, click_at, find_window, place

    main_w = find_window().wrapper_object()
    pid, handle = main_w.process_id(), main_w.handle
    if a.screen:
        open_screen(main_w, a.screen)
    else:
        m = re.search(r"\[(.+)\]\s*$", main_w.window_text())
        print(f"Placing on the open screen: {m.group(1) if m else main_w.window_text()}")

    tab = by_name([main_w], "Elements")
    if tab is not None:
        tab.click_input()
        time.sleep(0.5)
    rects = control_rects(main_w)
    before = other_windows(pid, handle, main_w)

    placed, failed, dialogs, unlabelled = 0, [], [], []
    for i, g, item, menu_y, (x, y, w, h) in jobs:
        name = f"{g} > {item}"
        left, _, right, bottom = rects[g]
        x_off = 61 if g == "Button" else 45
        for attempt in (1, 2):
            deselect(click_at)
            click_at((left + right) // 2, bottom - 8)               # open the group's menu
            time.sleep(0.5)
            click_at(left + x_off, bottom + menu_y - MENU_BOTTOM)   # pick the entry
            time.sleep(0.4)
            if (g, item) in CLICK_SHAPES:
                click_shape(x, y, w, h)
            elif attempt == 1:
                place(x, y, w, h)
            else:
                place_reverse(x, y, w, h)
            time.sleep(0.6)
            if attempt == 1 and (g, item) not in CLICK_SHAPES and shows_screen(main_w) \
                    and not {k for k in other_windows(pid, handle, main_w) if k not in before}:
                send_keys("{ESC}")                                   # retry once, dragging the other way
                time.sleep(0.3)
                continue
            break

        popups = {k: v for k, v in other_windows(pid, handle, main_w).items() if k not in before}
        if popups:
            # A dialog opened (e.g. asking for a setting): cancel it, note it, carry on.
            send_keys("{ESC}")
            time.sleep(0.5)
            dialogs.append(f"{i}. {name}: dialog '{', '.join(popups.values())}' cancelled")
            print(f"{i:3d}. {name}: a dialog opened ({', '.join(popups.values())}); cancelled it")
            continue
        if shows_screen(main_w) and (g, item) in CLICK_SHAPES:
            # An unfinished click-drawn shape turns every later click into one of its points: stop.
            sys.exit(f"{i:3d}. {name}: not finished. Stopped so later clicks don't add points to it. "
                     "Right-click on the page to finish it, delete it, then carry on with --from "
                     f"{i + 1} (same options).")
        if shows_screen(main_w):
            failed.append(f"{i}. {name}")
            print(f"{i:3d}. {name}: nothing got selected after drawing; probably not placed")
            send_keys("{ESC}")                                   # leave any half-finished draw mode
            continue
        placed += 1
        msg = f"{i:3d}. {name}: placed"
        if not a.no_labels:
            if try_label(main_w, item, click_at, send_keys):
                msg += ", labelled"
            else:
                unlabelled.append(item)
        print(msg)

    print(f"\nDone: {placed} placed.")
    if failed:
        print("Not placed (check by hand):\n  " + "\n  ".join(failed))
    if dialogs:
        print("Opened a dialog instead (cancelled):\n  " + "\n  ".join(dialogs))
    if unlabelled and not a.no_labels:
        print(f"No Text property, so not labelled: {', '.join(unlabelled)}")


if __name__ == "__main__":
    main()
