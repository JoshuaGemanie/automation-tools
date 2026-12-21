"""Draw DIAScreen Button elements listed in a CSV, side by side, left to right, wrapping to new rows,
and type each one's label into the Properties pane's Text row.

CSV (make it in Excel, File > Save As > "CSV (Comma delimited)"):
    Type,Count,Label
    Momentary,1,start
    Momentary,1,stop
    Goto Screen,2,
Type  = an entry of DIAScreen's Button menu (see BUTTON_TYPES).
Count = optional, default 1 (every copy gets the same Label).
Label = optional text shown on the button. Blank = no label.
No addresses are set.

Run with DIAScreen open, window maximised, the screen scrolled to its top-left corner:
    python draw_buttons.py buttons.csv --dry-run          # show the plan, click nothing
    python draw_buttons.py buttons.csv                    # draw + label
    python draw_buttons.py buttons.csv --labels-only      # label buttons an earlier run drew
Positions and sizes are PANEL pixels (like the checklist's X/Y/W/H), any zoom:
    --start 20 20   first button's top-left        --size 90 40   button W H        --gap 10
    --page 1024 600 panel size (wrap / stop at its edges)
The zoom is read from DIAScreen's status bar (override with --zoom 50). Buttons that would fall
outside the visible part of the screen are skipped, never drawn off it. Stop any time with Ctrl+C.
--labels-only needs the same CSV order and --start/--size/--gap as the run that drew them.
"""
import argparse
import csv
import io
import re
import sys
import time
from pathlib import Path

# y position of each Button-menu entry, measured on screen with the Button ribbon control's
# bottom edge at y=124 (the menu opens just under it). Stored as offsets from that edge.
_MENU_Y = {
    "Set to On": 137, "Set to Off": 159, "Momentary": 181, "Maintained": 203, "Multistate": 225,
    "Set Value": 247, "Set Constant": 269, "Increment": 291, "Decrement": 313, "Goto Screen": 335,
    "System Date and Time": 357, "Password Table": 379, "Enter Password": 401,
    "Contrast Brightness": 423, "Set Low Security": 445, "System Menu": 467, "Print Output": 489,
    "Report List": 511, "Template Output": 533, "Screen Capture": 555, "Remove Storage": 577,
    "Import/Export Recipe": 599, "Calibration": 621, "Language Change": 643,
    "Import/Export FileSlot": 665, "Multiple Actions": 687,
}
BUTTON_TYPES = {k.lower(): (k, y - 124) for k, y in _MENU_Y.items()}
MENU_X_FROM_BUTTON_LEFT = 61          # menu text x (69) minus Button control left (8)

# Screen point of the panel's (0,0) when the screen is scrolled to its top-left, and the visible
# drawing view's right/bottom edge, measured on maximised 1366x768 screenshots (50% and 70% zoom).
ORIGIN = (260, 171)
VIEW_EDGE = (1040, 505)


def _xlsx_rows(path: Path) -> list[dict]:
    """Rows of an Excel sheet as dicts keyed by the header row (values as text)."""
    from openpyxl import load_workbook
    try:
        wb = load_workbook(path, read_only=True, data_only=True)
    except PermissionError:
        sys.exit(f"{path}: can't open it (is it still open in Excel with unsaved changes? save it first).")
    ws = wb["Buttons"] if "Buttons" in wb.sheetnames else wb.worksheets[0]
    values = list(ws.iter_rows(values_only=True))
    wb.close()
    if not values:
        return []
    head = [str(h).strip() if h is not None else "" for h in values[0]]
    out = []
    for r in values[1:]:
        cells = ["" if v is None else (str(int(v)) if isinstance(v, float) and v.is_integer() else str(v))
                 for v in r]
        out.append({h: c for h, c in zip(head, cells) if h})
    return out


def read_plan(path: Path) -> list[tuple[str, str]]:
    """(button type, label) in order, each repeated Count times. Exits with a clear message on bad rows.
    Reads a .csv, or an Excel .xlsx directly (sheet 'Buttons' if present, else the first sheet)."""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        rows = _xlsx_rows(path)
    else:
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:            # Excel's plain "CSV" is the Windows code page
            text = raw.decode("cp1252")
        first = text.splitlines()[0] if text.strip() else ""
        delim = ";" if first.count(";") > first.count(",") else ","   # some locales save with ;
        rows = list(csv.DictReader(io.StringIO(text), delimiter=delim))
    if not rows or "type" not in {(k or "").strip().lower() for k in rows[0]}:
        sys.exit(f"{path}: needs a header row with a 'Type' column (and optional 'Count', 'Label').")
    plan, bad = [], []
    for n, row in enumerate(rows, start=2):
        row = {k.strip().lower(): (v or "").strip() for k, v in row.items()
               if isinstance(k, str) and isinstance(v, (str, type(None)))}   # skip Excel's extra cells
        t = row.get("type", "")
        if not t:
            continue                       # blank line
        if t.lower() not in BUTTON_TYPES:
            bad.append(f"  row {n}: '{t}' is not a Button type")
            continue
        try:
            count = int(float(row.get("count") or 1))
        except ValueError:
            bad.append(f"  row {n}: Count '{row.get('count')}' is not a number")
            continue
        plan += [(BUTTON_TYPES[t.lower()][0], row.get("label", ""))] * max(count, 0)
    if bad:
        sys.exit("CSV problems:\n" + "\n".join(bad) + "\nValid types: " + ", ".join(_MENU_Y))
    return plan


def layout(n, start, size, gap, page):
    """Panel positions (x, y) for n buttons, left to right, wrapping at the page's right edge,
    stopping at its bottom edge."""
    x, y = start
    w, h = size
    out = []
    for _ in range(n):
        if x + w > page[0]:
            x, y = start[0], y + h + gap
        if y + h > page[1]:
            break
        out.append((x, y))
        x += w + gap
    return out


def to_screen(px, py, pw, ph, zoom, origin=ORIGIN):
    """Panel rectangle -> screen rectangle (left, top, width, height) at this zoom."""
    return (round(origin[0] + px * zoom), round(origin[1] + py * zoom),
            max(4, round(pw * zoom)), max(4, round(ph * zoom)))


def visible(rect, view=VIEW_EDGE):
    left, top, w, h = rect
    return left + w <= view[0] and top + h <= view[1]


def detect_zoom(main_w):
    """DIAScreen's zoom from the status bar (e.g. '50%'), as a factor; None if it can't be read."""
    r = main_w.rectangle()
    for e in main_w.descendants():
        try:
            m = re.fullmatch(r"(\d{2,3})\s?%", e.window_text().strip())
            if m and e.rectangle().top > r.bottom - 70:
                return int(m.group(1)) / 100
        except Exception:
            continue
    return None


def literal_keys(s: str) -> str:
    """Escape characters pywinauto's send_keys treats as commands, so the label is typed as written."""
    return "".join("{%s}" % c if c in "+^%~(){}[]" else c for c in s)


def snapshot(path, x, y):
    """Save the screen with a red cross where the script just clicked (to check the click lands on the button)."""
    try:
        from PIL import ImageDraw, ImageGrab
        img = ImageGrab.grab()
        d = ImageDraw.Draw(img)
        d.line([(x - 15, y), (x + 15, y)], fill="red", width=3)
        d.line([(x, y - 15), (x, y + 15)], fill="red", width=3)
        img.save(path)
        print(f"    screenshot of the click saved: {path}")
    except Exception as ex:
        print(f"    (could not save a screenshot: {ex})")


def select_at(x, y):
    """Select a canvas object: glide onto it, then press and release. Done twice, 0.7 s apart,
    because the first click can be swallowed to activate the drawing view (too slow for a double-click)."""
    from pywinauto import mouse
    for _ in range(2):
        mouse.move(coords=(x - 6, y - 6))
        time.sleep(0.1)
        mouse.move(coords=(x - 3, y - 3))
        time.sleep(0.1)
        mouse.move(coords=(x, y))
        time.sleep(0.15)
        mouse.press(button="left", coords=(x, y))
        time.sleep(0.08)
        mouse.release(button="left", coords=(x, y))
        time.sleep(0.7)


_PANE = {}          # (window handle, what) -> control: the Properties pane's list and dropdown, found once


def forget_pane():
    _PANE.clear()


def _alive(ctl, ok):
    try:
        return ctl.is_visible() and ok(ctl.rectangle())
    except Exception:                        # gone (DIAScreen rebuilt the pane, or closed)
        return False


def pane_control(main_w, what, control_type, ok):
    """A control of the Properties pane, found once per window and reused while it is still there. Searching
    DIAScreen's whole window for it took most of each step's time."""
    key = (getattr(main_w, "handle", None), what)
    ctl = _PANE.get(key)
    if ctl is not None and _alive(ctl, ok):
        return ctl
    _PANE.pop(key, None)
    for c in main_w.descendants(control_type=control_type):
        try:
            if ok(c.rectangle()):
                _PANE[key] = c
                return c
        except Exception:
            continue
    return None


def props_rows(main_w):
    """(list control, its row items) of the Properties pane: the ListBox on the right of the window."""
    r = main_w.rectangle()
    lst = pane_control(main_w, "list", "List", lambda rr: rr.left > r.right - 330)
    if lst is None:
        return None, []
    return lst, lst.children(control_type="ListItem")


def row_names(rows):
    out = []
    for e in rows:
        try:
            out.append(e.window_text())
        except Exception:
            out.append("?")
    return out


def text_value_cell(main_w):
    """Screen point of the Properties pane's 'Text' value cell (scrolled into view), or None."""
    lst, rows = props_rows(main_w)
    if lst is None:
        return None
    named = [e for e, n in zip(rows, row_names(rows)) if n == "Text"]
    if not named:
        return None
    row = named[-1]                                     # the group header is also "Text"; the row comes after it
    try:
        row.iface_scroll_item.ScrollIntoView()          # it may be scrolled out of the pane
        time.sleep(0.2)
    except Exception:
        pass
    rr, lr = row.rectangle(), lst.rectangle()
    if rr.top < lr.top or rr.bottom > lr.bottom:        # still not visible: don't click outside the list
        return None
    y = (rr.top + rr.bottom) // 2
    if rr.right - rr.left > 200:                        # whole row exposed: value is the right part
        return rr.left + (rr.right - rr.left) * 3 // 4, y
    return rr.right + 70, y                             # only the name cell: value is to its right


def shows_screen(main_w):
    """True while the Properties pane shows the screen itself (nothing selected)."""
    _, rows = props_rows(main_w)
    return "Screen Name" in row_names(rows)


def set_label(main_w, label, by_name_all, click_at, send_keys):
    time.sleep(0.5)                                     # let the Properties pane show the new button
    if shows_screen(main_w):
        # The pane still shows the screen's own properties: typing now would change the screen.
        sys.exit("Stopped: the button did not get selected (Properties still shows the screen), "
                 "so no label was typed.")
    pt = None
    for _ in range(4):                                  # the pane can take a moment to refill
        pt = text_value_cell(main_w)
        if pt is not None:
            break
        time.sleep(0.5)
    if pt is None:
        # Never click a guessed spot: on the wrong pane it types into another field (e.g. screen Width).
        _, rows = props_rows(main_w)
        sys.exit("Stopped: the Properties pane's 'Text' row could not be found, so no label was typed.\n"
                 f"Rows the pane shows: {', '.join(row_names(rows)) or '(none)'}")
    click_at(*pt)
    time.sleep(0.3)
    send_keys("^a")
    send_keys(literal_keys(label), with_spaces=True)
    send_keys("{TAB}")          # Tab commits; Enter would add a line break to the (multi-line) Text cell
    return "found by name"


def deselect(click_at, view=VIEW_EDGE):
    """Click an empty bit of the grey area beside the page, so nothing stays selected before the next
    draw. Then 'Properties shows a button' can only mean the NEW button got selected."""
    click_at(view[0] - 8, view[1] - 8)
    time.sleep(0.3)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv", type=Path)
    ap.add_argument("--start", type=int, nargs=2, default=(20, 20), metavar=("X", "Y"), help="panel px")
    ap.add_argument("--size", type=int, nargs=2, default=(90, 40), metavar=("W", "H"), help="panel px")
    ap.add_argument("--gap", type=int, default=10, help="panel px")
    ap.add_argument("--page", type=int, nargs=2, default=(1024, 600), metavar=("W", "H"))
    ap.add_argument("--zoom", type=float, help="DIAScreen zoom in percent (default: read from the status bar)")
    ap.add_argument("--from", dest="first", type=int, default=1, metavar="N",
                    help="start at button N (to carry on after a stop; earlier ones are left alone)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan; click nothing")
    ap.add_argument("--labels-only", action="store_true",
                    help="don't draw: click each button an earlier run drew and set its label")
    a = ap.parse_args()

    plan = read_plan(a.csv)
    spots = layout(len(plan), a.start, a.size, a.gap, a.page)

    main_w = None
    zoom = a.zoom / 100 if a.zoom else None
    if not a.dry_run:
        from place_momentary import find_window          # GUI only past this point
        main_w = find_window().wrapper_object()
        if zoom is None:
            zoom = detect_zoom(main_w)
            if zoom is None:
                sys.exit("Could not read DIAScreen's zoom from the status bar: run again with --zoom 50 "
                         "(or whatever the zoom box at the bottom right shows).")
    zoom = zoom or 1.0
    print(f"zoom {zoom:.0%}")

    jobs, hidden = [], 0
    for i, ((t, label), (px, py)) in enumerate(zip(plan, spots), 1):
        rect = to_screen(px, py, a.size[0], a.size[1], zoom)
        ok = visible(rect)
        print(f"{i:3d}. {t:22s} {label[:20]!r:24s} panel ({px},{py}) {a.size[0]}x{a.size[1]}"
              + ("" if ok else "   ! outside the visible view: skipped"))
        hidden += not ok
        if ok and i >= a.first:
            jobs.append((i, t, label, rect))
    if len(spots) < len(plan):
        print(f"! only {len(spots)} of {len(plan)} fit on the {a.page[0]}x{a.page[1]} page; the rest are skipped.")
    if hidden:
        print("! some buttons are outside the visible view: zoom out in DIAScreen (e.g. 50%) and run again.")
    if a.dry_run or not jobs:
        return

    from pywinauto.keyboard import send_keys
    from place_momentary import by_name, click_at, place

    def by_name_all(root, name, budget=3.0):
        deadline, out = time.monotonic() + budget, []
        for e in root.descendants():
            if time.monotonic() > deadline:
                break
            try:
                if e.window_text() == name and e.is_visible():
                    out.append(e)
            except Exception:
                pass
        return out

    if a.labels_only:
        for i, t, label, (x, y, w, h) in jobs:
            if not label:
                continue
            deselect(click_at)
            select_at(x + w // 2, y + h // 2)                   # select the existing button
            snapshot(Path(__file__).with_name(f"debug_select_{i}.png"), x + w // 2, y + h // 2)
            how = set_label(main_w, label, by_name_all, click_at, send_keys)
            print(f"labelled {i}: {t} = {label!r} (Text row {how})")
        print("Done.")
        return

    tab = by_name([main_w], "Elements")
    if tab is not None:
        tab.click_input()
    time.sleep(0.5)
    r = main_w.rectangle()
    btn = by_name([main_w], "Button", max_top=r.top + 160)
    if btn is None:
        sys.exit("Could not find the Button control on the Elements ribbon.")
    b = btn.rectangle()
    arrow = ((b.left + b.right) // 2, b.bottom - 8)

    for i, t, label, (x, y, w, h) in jobs:
        deselect(click_at)
        click_at(*arrow)                                   # open the Button menu
        time.sleep(0.5)
        click_at(b.left + MENU_X_FROM_BUTTON_LEFT, b.bottom + BUTTON_TYPES[t.lower()][1])
        time.sleep(0.4)
        place(x, y, w, h)
        time.sleep(0.4)
        msg = f"drew {i}: {t}"
        if label:
            how = set_label(main_w, label, by_name_all, click_at, send_keys)
            msg += f", label {label!r} (Text row {how})"
        print(msg)
    print("Done.")


if __name__ == "__main__":
    main()
