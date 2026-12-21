"""Build a DIAScreen screen from a table: one element per row, drawn at its X/Y/Width/Height, then its
Properties typed in (label, PLC addresses, any other property). Every value is read back to check it stuck.

    python build_screen.py screen.csv --zoom 50 --dry-run           # check the table; clicks nothing
    python build_screen.py screen.csv --zoom 50 --screen probe      # build it on screen "3 - probe"
    python build_screen.py screen.xlsx --zoom 50 --from 6           # carry on at table row 6 after a stop
    python build_screen.py --props "Numeric Display"               # what you can set for a type

The table (.csv, or .xlsx: sheet 'Screen' if there is one, else the first sheet). Headers are not
case-sensitive:
    Type            element name as in `place_elements.py --list` (Momentary, Numeric Display, Rectangle).
                    Use Group:Element when a name is in two groups (Basic Shape:Pie Chart, Pie:Pie chart).
    Label           the element's text (only for types that have a text label, see --props)
    X, Y            top-left on the page, panel px (required)
    Width, Height   panel px (default: --size)
    Style, Data Type  chosen from their list; checked before drawing against dropdown_values.json
                    (probe_dropdowns.py) for the types probed there, any case
    anything else   a Properties row of that name: Write Address, Read Address, Invisible Address,
                    Interlock Address, Element Description, ... An empty cell leaves the default.
    Source, Notes   ignored (for your own notes), as is any column whose name starts with #
Addresses: write M0, D100, X0.1, SM400, or 2@M5 for station 2; the tool adds the link, giving
{EtherLink1_1}1@M0 (--link / --station change it). Internal memory ($10.0 bit, $100 word), a full
{Link}n@... address and None (clears it) are typed as written.

If DIAScreen refuses a value (e.g. "The address is incorrect": a word address in a bit row, Y3 instead
of Y0.3) or a value doesn't stick, the run stops and names the table row and column. That row's
half-built element is deleted again; the rows before it are finished. Fix the table, rerun with --from.

To pause a run, click any other window: before each element it checks DIAScreen is still in front and
stops cleanly if not (then carry on with --from). Ctrl+C in its terminal also stops it.

Run with DIAScreen open and maximised, the screen scrolled to its top-left. --zoom must match DIAScreen's
zoom box (bottom right). Each element is drawn where it goes, so the spots must be EMPTY on the screen
(a drag that starts on an existing element moves that element instead).
"""
import argparse
import csv
import io
import json
import re
import sys
import time
from pathlib import Path

from draw_buttons import deselect, literal_keys, props_rows, shows_screen, to_screen, visible
from place_elements import (CLICK_SHAPES, MENU_BOTTOM, catalogue, click_shape, control_rects, open_screen,
                            other_windows, place_reverse)

HERE = Path(__file__).parent
PROBE = HERE / "properties_probe.json"      # every element's Properties rows, from probe_properties.py
COORDS = ("Width", "Height", "X", "Y")      # typed last: a new label can resize a button
FIXED = {"type", "label", "x", "y", "width", "height"}
IGNORED = {"source", "notes"}               # your own columns (stitch2table.py writes these two)
PICTURES = ("picture 0", "picture 1", "picture 2")   # state pictures: set through the Picture Name picker
DROPDOWNS = {"data type": "before", "style": "after", "goto screen": "after"}  # chosen from their list, before/after the pictures
PAGE = (1024, 600)                          # the panel page (the background covers all of it)
DROPDOWN_FILE = HERE / "dropdown_values.json"   # each type's Style / Data Type entries (probe_dropdowns.py)
DROPDOWN_VALUES = json.loads(DROPDOWN_FILE.read_text(encoding="utf-8")) if DROPDOWN_FILE.exists() else {}
BG_ADDRESS = "$300"                         # the background State Graphic's Read Address
BG_CORNER = 4                               # the background is drawn from the page's top-left corner


from stop import Stop  # noqa: E402  (one class for this script and pictures.py)
from draw_buttons import props_rows  # noqa: E402
from pace import wait, wait_until  # noqa: E402
import pace  # noqa: E402


# ----------------------------------------------------------------------------------------------- table
def read_table(path: Path) -> list[dict]:
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        try:
            wb = load_workbook(path, read_only=True, data_only=True)
        except PermissionError:
            sys.exit(f"{path}: can't open it (still open in Excel with unsaved changes? save it first).")
        ws = wb["Screen"] if "Screen" in wb.sheetnames else wb.worksheets[0]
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
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:                  # Excel's plain "CSV" is the Windows code page
        text = raw.decode("cp1252")
    first = text.splitlines()[0] if text.strip() else ""
    delim = ";" if first.count(";") > first.count(",") else ","
    return list(csv.DictReader(io.StringIO(text), delimiter=delim))


def resolve_type(name):
    key = re.sub(r"\s*[>:]\s*", ":", name.strip()).lower()
    return [c for c in catalogue() if key in (c[1].lower(), f"{c[0]}:{c[1]}".lower())]


def full_address(value, link, station):
    """M0 -> {link}station@M0; 2@M5 -> {link}2@M5; $.., {..}.., None: as written."""
    v = value.strip()
    if v.lower() == "none":
        return "None"
    if v.startswith(("{", "$")):
        return v
    if "@" in v:
        st, dev = v.split("@", 1)
        return f"{{{link}}}{st.strip()}@{dev.strip()}"
    return f"{{{link}}}{station}@{v}"


def same(prop, want, got):
    if got is None:
        return False
    if want.lstrip("-").isdigit() and got.strip().lstrip("-").isdigit():
        return int(want) == int(got)
    if prop == "Text":
        return got == want
    return got.strip().lower() == want.strip().lower()


def make_plan(rows, probe, a):
    """Check the whole table before anything is clicked. Returns jobs; exits listing every problem."""
    jobs, bad, rects = [], [], []
    for n, raw in enumerate(rows, start=2):                     # n = the row number in Excel
        row = {(k or "").strip(): (v or "").strip() for k, v in raw.items()
               if isinstance(k, str) and isinstance(v, (str, type(None)))}
        low = {k.lower(): v for k, v in row.items()}
        t = low.get("type", "")
        if not t:
            continue
        hits = resolve_type(t)
        if len(hits) != 1:
            bad.append(f"  row {n}: Type '{t}' " + (
                "is in several groups: write " + " or ".join(f"'{g}:{i}'" for g, i, _ in hits) if hits
                else "is unknown (see: python place_elements.py --list)"))
            continue
        g, item, menu_y = hits[0]
        props = [p for p, _ in probe.get(f"{g} > {item}", {}).get("rows", [])]
        try:
            x, y = int(float(low.get("x", ""))), int(float(low.get("y", "")))
            w = int(float(low.get("width") or a.size[0]))
            h = int(float(low.get("height") or a.size[1]))
        except ValueError:
            bad.append(f"  row {n}: X and Y are required and X/Y/Width/Height must be numbers")
            continue
        files = [low.get(c, "") for c in PICTURES]
        while files and not files[-1]:
            files.pop()
        tiles = []
        if files:
            if "Picture Name" not in props:
                bad.append(f"  row {n}: {item} has no Picture Name row, so it can't show a picture")
            elif not (getattr(a, "bank", None) and getattr(a, "import_list", None)):
                bad.append(f"  row {n}: pictures need --bank and --import-list")
            else:
                for f in files:
                    if f and f not in a.import_list:
                        bad.append(f"  row {n}: picture {f} is not in the import list")
                tiles = [a.import_list.index(f) if f in a.import_list else None for f in files]
        chosen = {"before": [], "after": []}
        for col, when in DROPDOWNS.items():
            v = low.get(col, "")
            if not v:
                continue
            match = [p for p in dict.fromkeys(props) if p.lower() == col]
            if not match:
                bad.append(f"  row {n}: {item} has no property '{col.title()}' (see --props '{item}')")
                continue
            known = DROPDOWN_VALUES.get(f"{g} > {item}", {}).get(match[0])
            if known:                                   # a probed list: check the value, take its spelling
                hit = [k for k in known if k.lower() == v.lower()]
                if not hit:
                    bad.append(f"  row {n}: {match[0]} '{v}' is not in {item}'s list ({', '.join(known)})")
                    continue
                v = hit[0]
            chosen[when].append((match[0], v))
        cells = []                                              # (column, property, occurrence, value)
        label = low.get("label", "")
        if label:
            if props.count("Text") < 2:
                bad.append(f"  row {n}: {item} has no text label (see --props '{item}'); clear its Label")
            else:
                cells.append(("Label", "Text", 1, label))      # 2nd "Text" row; the 1st is the heading
        for col, v in row.items():
            if (col.lower() in FIXED or col.lower() in IGNORED or col.lower() in PICTURES
                    or col.lower() in DROPDOWNS or col.startswith("#") or not v):
                continue
            match = [p for p in dict.fromkeys(props) if p.lower() == col.lower()]
            if not match:
                bad.append(f"  row {n}: {item} has no property '{col}' (see --props '{item}')")
                continue
            prop = match[0]
            if props.count(prop) > 1:
                bad.append(f"  row {n}: '{prop}' appears {props.count(prop)} times for {item}; can't tell which")
                continue
            if prop.lower().endswith("address"):
                v = full_address(v, a.link, a.station)
            cells.append((col, prop, 0, v))
        # The Coordinates group is the last one; shapes also have a line "Width" above it, so use the
        # last row of each name.
        coords = [(c, str(val), props.count(c) - 1) for c, val in zip(COORDS, (w, h, x, y)) if c in props]
        rect = to_screen(x, y, w, h, a.zoom / 100)
        if not visible(rect):
            bad.append(f"  row {n}: ({x},{y}) {w}x{h} is outside the visible view at {a.zoom:g}% zoom")
        for m, (ox, oy, ow, oh) in rects:
            if x < ox + ow and ox < x + w and y < oy + oh and oy < y + h:
                bad.append(f"  row {n}: overlaps row {m}; a drag starting on an element moves it instead")
                break
        rects.append((n, (x, y, w, h)))
        jobs.append(dict(n=n, source=row.get("Source", ""), g=g, item=item, menu_y=menu_y, rect=rect,
                         panel=(x, y, w, h),
                         cells=cells, coords=coords, props=props, files=files, tiles=tiles,
                         before_pictures=chosen["before"], after_pictures=chosen["after"]))
    bg = getattr(a, "background", None)
    if bg:
        if not (getattr(a, "bank", None) and getattr(a, "import_list", None)):
            bad.append("  --background needs --bank and --import-list")
        elif bg not in a.import_list:
            bad.append(f"  --background {bg} is not in the import list")
        if not visible(to_screen(0, 0, *PAGE, a.zoom / 100)):
            bad.append(f"  --background: the whole page is outside the visible view at {a.zoom:g}% zoom (use 50)")
        for m, (ox, oy, _, _) in rects:
            if ox < BG_CORNER and oy < BG_CORNER:
                bad.append(f"  row {m}: covers the page's top-left corner, where the background is drawn from")
    if bad:
        sys.exit("Table problems (nothing was clicked):\n" + "\n".join(bad))
    return jobs


# ------------------------------------------------------------------------------------------- DIAScreen
class Builder:
    def __init__(self, main_w, verify=True):
        from pywinauto.keyboard import send_keys
        from place_momentary import click_at, place
        self.w, self.send_keys, self.click_at, self.place = main_w, send_keys, click_at, place
        self.right = main_w.rectangle().right
        self.verify = verify                 # read every typed value back (--verify none skips that)

    # -- the Properties pane's controls (found once; see draw_buttons.pane_control)
    def dropdown(self):
        from draw_buttons import pane_control
        return pane_control(self.w, "dropdown", "ComboBox",
                            lambda r: r.left > self.right - 330 and 100 < r.top < 200)   # not the ribbon Language box (y ~70)

    def pane_find(self, control_type, pred, fallback=True):
        """Controls of `control_type` matching pred(control), looked for inside the Properties pane only. If none
        are there and `fallback`, the whole window is searched once; when that finds them, later searches go to
        the whole window straight away (DIAScreen put them outside the pane)."""
        def search(scope):
            out = []
            for c in scope.descendants(control_type=control_type):
                try:
                    if pred(c):
                        out.append(c)
                except Exception:
                    continue
            return out
        scope = None
        if not getattr(self, "_whole", False):
            lst, _ = props_rows(self.w)
            try:
                scope = lst.parent() if lst is not None else None
            except Exception:
                scope = None
        hits = search(scope or self.w)
        if hits or not fallback or scope is None:
            return hits
        hits = search(self.w)
        if hits:
            self._whole = True
        return hits

    def selected(self):
        """Properties object dropdown: 'Momentary_003 {START}' for an element, the screen name otherwise."""
        try:
            return self.dropdown().selected_text()
        except Exception:
            return None

    def selected_id(self):
        s = self.selected() or ""
        return s.split(" {")[0] if " {" in s else None

    # -- dialogs
    def dialogs(self):
        return [d for d in self.w.children(control_type="Window")]

    def dismiss(self):
        """Close any DIAScreen message box (OK); return its message text, or ''."""
        msgs = []
        for d in self.dialogs():
            texts = [c.window_text() for c in d.descendants(control_type="Text") if c.window_text()]
            msgs.append(" ".join(texts) or d.window_text())
            ok = [b for b in d.descendants(control_type="Button") if b.window_text() == "OK"]
            if ok:
                ok[0].click_input()
            else:
                self.send_keys("{ESC}")
            h = getattr(d, "handle", None)
            wait_until(lambda: all(getattr(x, "handle", None) != h for x in self.dialogs()), 0.6)
        return "; ".join(msgs)

    # -- Properties rows
    def find_row(self, prop, occurrence, probe_props):
        """(list, row) of the `occurrence`-th row named `prop`, scrolled into view. Rows that were never on
        screen have no name until scrolled to, so try the probe's row position first, then scan."""
        lst, rows = props_rows(self.w)
        if lst is None:
            return None, None

        def show(e):
            try:
                e.iface_scroll_item.ScrollIntoView()
                wait(0.15)
            except Exception:
                pass

        if len(rows) == len(probe_props):
            idx = [i for i, p in enumerate(probe_props) if p == prop]
            if len(idx) > occurrence:
                e = rows[idx[occurrence]]
                show(e)
                if e.window_text() == prop:
                    return lst, e
        named = []
        for e in rows:                      # scan: scrolling a row in also names its neighbours
            if not e.window_text():
                show(e)
            named = [r for r in rows if r.window_text() == prop]
            if len(named) > occurrence:
                show(named[occurrence])
                return lst, named[occurrence]
        return lst, None

    def value_of(self, prop, occurrence, probe_props):
        _, e = self.find_row(prop, occurrence, probe_props)
        if e is None:
            return None
        texts = [c.window_text() for c in e.children()]
        return texts[1] if len(texts) > 1 else ""

    def set_cell(self, prop, occurrence, value, probe_props):
        lst, e = self.find_row(prop, occurrence, probe_props)
        if e is None:
            raise Stop(f"its '{prop}' row wasn't found in the Properties pane")
        rr, lr = e.rectangle(), lst.rectangle()
        if rr.top < lr.top or rr.bottom > lr.bottom:
            raise Stop(f"its '{prop}' row couldn't be scrolled into view")
        y = (rr.top + rr.bottom) // 2
        x = rr.left + (rr.right - rr.left) * 3 // 4 if rr.right - rr.left > 200 else rr.right + 70

        def editor(fallback=False):
            r = e.rectangle()
            return self.pane_find("Edit", lambda c: r.top <= c.rectangle().top and c.rectangle().bottom <= r.bottom + 2
                                  and c.rectangle().left > r.left + 100, fallback=fallback)

        ed, tried = [], []
        # A dropdown row chosen before (Style, Data Type) stays open and moves onto the next value cell
        # clicked, which then opens no text box (seen 2026-11-25). Clicking this row's NAME cell first ends
        # that edit. Then: 1st value click selects the row, a 2nd opens its text box.
        self.click_at(rr.left + 40, y)
        wait(0.5)
        for attempt in (1, 2, 3):
            if attempt > 1:
                lst, e = self.find_row(prop, occurrence, probe_props)
                if e is None:
                    break
                rr = e.rectangle()
                y = (rr.top + rr.bottom) // 2
                x = rr.left + (rr.right - rr.left) * 3 // 4 if rr.right - rr.left > 200 else rr.right + 70
            self.click_at(x, y)
            tried.append((x, y, e.rectangle().top, e.rectangle().bottom))
            ed = wait_until(editor, 0.6) or editor(fallback=True)   # go on as soon as the text box is open
            if ed:
                time.sleep(0.05)                                     # let it take the keyboard
                break
        if not ed:
            from pictures import capture
            capture(self.w.handle)[0].save(HERE / "set_cell_fail.png")
            print(f"  [set_cell {prop}: clicked (x, y, row top, row bottom) {tried}; edits in the pane: "
                  f"{[(c.rectangle().top, c.rectangle().bottom, c.rectangle().left) for c in self.w.descendants(control_type='Edit') if c.rectangle().left > self.right - 330]}]")
            raise Stop(f"clicking its '{prop}' value opened no text box (a list or Detail... cell? "
                       "those can't be typed into yet)")
        self.send_keys("^a")
        self.send_keys(literal_keys(value), with_spaces=True)
        self.send_keys("{TAB}")             # Tab commits; Enter would add a line break to Text
        wait(0.7)                           # time for a refusal message to appear
        msg = self.dismiss()
        if msg:
            raise Stop(f"DIAScreen refused '{value}' for '{prop}': {msg}")
        if not getattr(self, "verify", True):
            return value                    # --verify none: a refusal still stops the run; no read-back
        return self.value_of(prop, occurrence, probe_props)

    # -- drawing
    def draw(self, job, rects, before):
        g, item = job["g"], job["item"]
        x, y, w, h = job["rect"]
        left, _, right, bottom = rects[g]
        x_off = 61 if g == "Button" else 45
        pid, handle = self.w.process_id(), self.w.handle
        from pictures import in_front
        if not in_front(self):
            # Someone switched windows (that's how to pause a run): don't click into whatever is in front now.
            raise Stop("DIAScreen is no longer the window in front (another window was clicked), so it stopped "
                       "before clicking anything")
        for attempt in (1, 2):
            deselect(self.click_at)
            if not shows_screen(self.w):
                raise Stop("something was still selected before drawing; click empty canvas first")
            self.click_at((left + right) // 2, bottom - 8)              # open the group's menu
            wait(0.5)
            self.click_at(left + x_off, bottom + job["menu_y"] - MENU_BOTTOM)
            wait(0.4)
            if (g, item) in CLICK_SHAPES:
                click_shape(x, y, w, h)
            elif attempt == 1:
                self.place(x, y, w, h)
            else:
                place_reverse(x, y, w, h)
            wait(0.7)
            popups = {k for k in other_windows(pid, handle, self.w) if k not in before}
            if attempt == 1 and (g, item) not in CLICK_SHAPES and shows_screen(self.w) and not popups:
                self.send_keys("{ESC}")                                 # retry once, dragging the other way
                wait(0.3)
                continue
            break
        if {k for k in other_windows(pid, handle, self.w) if k not in before}:
            raise Stop(f"DIAScreen said: {self.dismiss() or 'a dialog opened'} (not drawn)")
        if shows_screen(self.w):
            if (g, item) in CLICK_SHAPES:
                sys.exit(f"row {job['n']}: {item} isn't finished. Stopped so later clicks don't add points to "
                         f"it: right-click the page to finish it, delete it, then rerun with --from {job['n']}.")
            self.send_keys("{ESC}")
            raise Stop("nothing got selected after drawing (not drawn?)")
        sid = self.selected_id()
        if not sid:
            raise Stop(f"drawn, but the Properties dropdown shows '{self.selected()}'")
        return sid

    def delete_selected(self, sid):
        """Delete the element `sid` if it is the one selected (checked via the dropdown)."""
        from probe_properties import focus_canvas
        if self.selected_id() != sid:
            return False
        from pictures import in_front
        focus_canvas(self.w)                 # Delete must go to the drawing, not the Properties pane
        if self.selected_id() != sid or not in_front(self):     # never type Delete into another program
            return False
        self.send_keys("{DELETE}")
        wait(0.8)
        return shows_screen(self.w)


def check_target(jobs):
    """The element to click after Send to Back (it must now select that element, not the background): the
    largest one built, so the click can't miss it. None if only the background was built."""
    rows = [j for j in jobs if j["n"] != "background"]
    return max(rows, key=lambda j: j["panel"][2] * j["panel"][3], default=None)


def from_row(s):
    """--from value: a table row number, or 'background' (only the background job)."""
    return "background" if s.strip().lower() == "background" else int(s)


def pick_jobs(jobs, first, rows):
    """The table jobs to build for --from/--rows; none for --from background."""
    if first == "background":
        return []
    return [j for j in jobs if j["n"] >= first and (not rows or j["n"] in rows)]


def check_background(b, sid, target, select_at):
    """Stop (carrying the background's id, so it gets deleted and --from background can redraw it) if the
    background is still on top of `target` after Send to Back."""
    if background_on_top(b, sid, target, select_at):
        ex = Stop(f"the background is still on top of row {target['n']} after Send to Back")
        ex.sid = sid
        raise ex


def background_on_top(b, sid, target, select_at):
    """After Send to Back: does a click on `target` still select the background `sid`? Deselect first: a click
    inside the selected element keeps it selected, whatever is drawn above it (seen 2026-11-26)."""
    deselect(b.click_at)
    wait(0.4)
    l, t, sw, sh = target["rect"]
    select_at(l + sw // 2, t + sh // 2)
    wait(0.8)
    return b.selected_id() == sid


class Timer:
    """Seconds spent per step of a row (draw, dropdowns, cells, pictures, coords), to see where a build's time
    goes. Printed after each row and summed at the end."""
    STEPS = ("draw", "dropdowns", "cells", "pictures", "coords")

    def __init__(self):
        self.row, self.total, self._t, self._step = {}, {}, None, None

    def start(self, step):
        self.stop()
        self._step, self._t = step, time.perf_counter()

    def stop(self):
        if self._step:
            dt = time.perf_counter() - self._t
            self.row[self._step] = self.row.get(self._step, 0) + dt
            self.total[self._step] = self.total.get(self._step, 0) + dt
        self._step = None

    def new_row(self):
        self.stop()
        self.row = {}

    def text(self, parts=None):
        parts = self.row if parts is None else parts
        s = sum(parts.values())
        return f"{s:.1f} s" + (" (" + ", ".join(f"{k} {parts[k]:.1f}" for k in self.STEPS if parts.get(k)) + ")"
                               if parts else "")


def build(job, b, rects, before, bank=None, bank_size=None, timer=None):
    """Draw one table row's element: Data Type (it decides which other rows apply), typed values (e.g. State
    Counts), pictures, Style, then exact coordinates. Returns its id and a summary."""
    from pictures import choose, choose_screen, picture_name, set_pictures
    timer = timer or Timer()
    timer.start("draw")
    sid = b.draw(job, rects, before)
    done, moved = [], []

    def still(what):
        if b.selected_id() != sid:
            raise Stop(f"the selection changed to '{b.selected()}' before {what}")
    try:
        timer.start("dropdowns")
        for prop, value in job.get("before_pictures", []):
            still(f"'{prop}'")
            choose(b, job["props"], prop, value)
            done.append(prop)
        timer.start("cells")
        for col, prop, occ, value in job["cells"]:
            still(f"'{col}'")
            got = b.set_cell(prop, occ, value, job["props"])
            if not same(prop, value, got):
                raise Stop(f"'{col}' = '{value}' didn't stick: the pane shows '{got}'")
            done.append(col)
        if job.get("tiles"):
            timer.start("pictures")
            still("its pictures")
            dropped = set_pictures(b, job["props"], bank, job["tiles"], bank_size)
            for st in dropped:
                moved.append(f"{job['files'][st]} not set: {job['item']} has no state {st} picture slot")
            states = len(job["tiles"]) - len(dropped)
            for st, f in enumerate(job["files"]):
                if f and st < states and getattr(b, "verify", True):   # read back: ~1-2 s of state-box clicks
                    got = picture_name(b, job["props"], st, states) or ""
                    if not got.endswith(f):
                        raise Stop(f"state {st}'s Picture Name shows '{got}', not {f}")
            done.append("pictures")
        timer.start("dropdowns")
        for prop, value in job.get("after_pictures", []):
            still(f"'{prop}'")
            (choose_screen if prop == "Goto Screen" else choose)(b, job["props"], prop, value)
            done.append(prop)
        timer.start("coords")
        for prop, value, occ in job["coords"]:   # the drag lands within a px or two; type exact numbers
            if b.selected_id() != sid:
                raise Stop(f"the selection changed to '{b.selected()}' before '{prop}'")
            if same(prop, value, b.value_of(prop, occ, job["props"])):
                continue
            got = b.set_cell(prop, occ, value, job["props"])
            if not same(prop, value, got):
                moved.append(f"{prop} {got} (not {value}: its minimum size?)")
    except Stop as ex:
        ex.sid = sid
        raise
    finally:
        timer.stop()
    return sid, done, moved


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("table", type=Path, nargs="?", help=".csv or .xlsx, one element per row")
    ap.add_argument("--zoom", type=float, help="DIAScreen zoom in percent, as its zoom box shows (e.g. 50)")
    ap.add_argument("--screen", help="screen to build on: name (probe) or number (3). Default: the open one")
    ap.add_argument("--project", help="DIAScreen project to build in, when several are open (e.g. DirectDrop)")
    ap.add_argument("--size", type=int, nargs=2, default=(80, 45), metavar=("W", "H"),
                    help="Width/Height when the table leaves them empty (panel px)")
    ap.add_argument("--link", default="EtherLink1_1", help="PLC link added to short addresses")
    ap.add_argument("--station", default="1", help="station number added to short addresses")
    ap.add_argument("--from", dest="first", type=from_row, default=0, metavar="ROW",
                    help="start at this table row (its row number in Excel); 'background': only the background")
    ap.add_argument("--rows", type=int, nargs="+", metavar="ROW",
                    help="only these table rows (Excel row numbers), e.g. --rows 29 to try one element")
    ap.add_argument("--dry-run", action="store_true", help="check the table and print the plan; click nothing")
    ap.add_argument("--keep-failed", action="store_true",
                    help="after a stop, leave the half-built element instead of deleting it")
    ap.add_argument("--props", metavar="TYPE", help="list the Properties rows of an element type and stop")
    ap.add_argument("--bank", help="Private picture bank holding the table's pictures (e.g. Conveyor01)")
    ap.add_argument("--import-list", type=Path, metavar="FILE",
                    help="the bank's import list (stitch2table's <screen>_pictures.txt): tiles are found by name")
    ap.add_argument("--background", metavar="PICTURE",
                    help="after the rows, draw a full-page State Graphic with this picture and send it to the back")
    ap.add_argument("--verify", choices=("each", "none"), default="each",
                    help="each (default): read every typed value and picture back. none: skip the read-backs "
                         "(a value DIAScreen refuses still stops the run); for tables that already built cleanly")
    pace.add_argument(ap)
    a = ap.parse_args()
    try:
        pace.set_pace(a.pace)
    except ValueError as ex:
        ap.error(str(ex))
    if a.import_list:
        a.import_list = [x.strip() for x in a.import_list.read_text(encoding="utf-8").splitlines() if x.strip()]

    if not PROBE.exists():
        sys.exit(f"{PROBE.name} is missing: run probe_properties.py first.")
    probe = json.loads(PROBE.read_text(encoding="utf-8"))

    if a.props:
        hits = resolve_type(a.props)
        if len(hits) != 1:
            sys.exit(f"'{a.props}': " + ("several groups: " + ", ".join(f"{g}:{i}" for g, i, _ in hits)
                                         if hits else "unknown type"))
        g, item, _ = hits[0]
        rows = probe.get(f"{g} > {item}", {}).get("rows", [])
        names = [p for p, _ in rows]
        print(f"{g} > {item}: {len(rows)} Properties rows (default value). Use the name as a column header.")
        print("  Label column: " + ("yes" if names.count("Text") >= 2 else "no (no text label)"))
        for p, v in rows:
            print(f"  {p:40s} {v}")
        return
    if a.table is None or a.zoom is None:
        ap.error("give the table and --zoom (the % in DIAScreen's zoom box), e.g. screen.csv --zoom 50")

    jobs = make_plan(read_table(a.table), probe, a)
    for j in jobs:
        x, y, w, h = j["panel"]
        what = ", ".join([f"{c}={v}" for c, _, _, v in j["cells"]]
                         + [f"{c}={v}" for c, v in j["before_pictures"] + j["after_pictures"]]
                         + ([f"tiles {','.join('-' if t is None else str(t) for t in j['tiles'])}"]
                            if j["tiles"] else [])) or "-"
        print(f"row {j['n']:3d}: {j['g'] + ' > ' + j['item']:34s} ({x},{y}) {w}x{h}  {what}")
    table_jobs = jobs                        # all rows: the background check clicks one of them
    jobs = pick_jobs(jobs, a.first, a.rows)
    if a.rows and len(jobs) < len(set(a.rows)):
        sys.exit(f"--rows: no table row {sorted(set(a.rows) - {j['n'] for j in jobs})}")
    if a.background:
        print(f"then: background {a.background} (tile {a.import_list.index(a.background)}) on the whole page, "
              "sent to the back")
    if a.dry_run or not (jobs or a.background):
        print("(dry run: nothing clicked)" if a.dry_run else "Nothing to do.")
        return

    from place_momentary import by_name, find_window
    main_w = find_window(a.project).wrapper_object()
    main_w.set_focus()                       # bring DIAScreen in front of the terminal
    wait(0.8)
    if a.screen:
        open_screen(main_w, a.screen)
    else:
        m = re.search(r"\[(.+)\]\s*$", main_w.window_text())
        print(f"Building on the open screen: {m.group(1) if m else main_w.window_text()}")
    tab = by_name([main_w], "Elements")
    if tab is not None:
        tab.click_input()
        wait(0.5)
    rects = control_rects(main_w)
    b = Builder(main_w, verify=a.verify == "each")
    timer, t_start = Timer(), time.monotonic()
    if a.pace != 1 or a.verify != "each":
        print(f"(pace {a.pace:g}, verify {a.verify})")
    if b.dialogs():
        sys.exit("A DIAScreen dialog is open: close it first.")
    before = other_windows(main_w.process_id(), main_w.handle, main_w)

    from pictures import at_zoom, back_to_code, reset_zoom, send_to_back
    pics = dict(bank=a.bank, bank_size=len(a.import_list) if a.import_list else None)
    if a.background:
        g, item, menu_y = resolve_type("Graphic:State Graphic")[0]
        props = [p for p, _ in probe.get(f"{g} > {item}", {}).get("rows", [])]
        w, h = PAGE
        jobs.append(dict(n="background", g=g, item=item, menu_y=menu_y, rect=to_screen(0, 0, w, h, a.zoom / 100),
                         # a State Graphic needs a Read Address or the compile fails ("Element address input
                         # error"): an unused internal word, always 0 = state 0
                         panel=(0, 0, w, h), cells=[("Read Address", "Read Address", 0, BG_ADDRESS)],
                         props=props, files=[a.background],
                         tiles=[a.import_list.index(a.background)], before_pictures=[], after_pictures=[],
                         coords=[(c, str(v), props.count(c) - 1) for c, v in zip(COORDS, (w, h, 0, 0))]))

    print()
    for n, job in enumerate(jobs, 1):
        timer.new_row()
        try:
            sid, done, moved = build(job, b, rects, before, timer=timer, **pics)
            if job["n"] == "background":
                send_to_back(b)
                done.append("sent to back")
                first = check_target(jobs) or check_target(table_jobs)   # a row built now, else earlier
                if first:
                    from draw_buttons import select_at
                    check_background(b, sid, first, select_at)
            deselect(b.click_at)
            wait(0.4)
            if not at_zoom(b, a.zoom) and not reset_zoom(b, a.zoom):
                print(f"\nrow {job['n']} is finished, but DIAScreen's zoom changed and couldn't be reset: set "
                      f"{a.zoom:g} % by hand, then rerun --from {jobs[n]['n'] if n < len(jobs) else 'the end'}.")
                back_to_code()
                sys.exit(1)
        except Stop as ex:
            sid = getattr(ex, "sid", None)
            print(f"\nStopped at table row {job['n']} ({job['item']}): {ex}")
            if sid and not a.keep_failed:
                gone = b.delete_selected(sid)
                print(f"  Its half-built element {sid} was " + ("deleted." if gone else
                      "NOT deleted (select it in the Properties dropdown and press Delete)."))
            elif sid:
                print(f"  Its half-built element {sid} was left on the screen (--keep-failed).")
            if n > 1:
                print(f"  Rows before it are finished.")
            back_to_code()
            sys.exit(f"  Fix the table, then rerun with --from {job['n']}.")
        print(f"row {str(job['n']):>3}: {job['item']} -> {sid}"
              + (f"; set {', '.join(done)}" if done else "")
              + (f"; ! {', '.join(moved)}" if moved else "")
              + f"  [{timer.text()}]")
        if job["n"] != "background":
            from addresses import record_element
            record_element(a.table, job.get("source", ""), sid)      # into <screen>_addresses.csv, if it is there
    deselect(b.click_at)
    back_to_code()
    took = time.monotonic() - t_start
    print(f"\nDone: {len(jobs)} element(s) built" + (" and checked." if b.verify else " (not read back)."))
    print(f"Time: {took / 60:.1f} min, {took / max(len(jobs), 1):.1f} s per element; "
          f"steps {timer.text(timer.total)}")


if __name__ == "__main__":
    main()
