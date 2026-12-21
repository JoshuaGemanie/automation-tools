"""Put PLC addresses into a built DIAScreen screen, from DIADesigner variable exports.

    python set_addresses.py <screen>_addresses.csv --variables GVL_INPUTS.CSV GVL_OUTPUTS.CSV --check
    python set_addresses.py <screen>_addresses.csv --variables GVL_INPUTS.CSV GVL_OUTPUTS.CSV --zoom 50
    python set_addresses.py <screen>_addresses.csv --find --zoom 50       # screens built before this tool

<screen>_addresses.csv is written by StitchtoDIA's stitch2table.py: one row per element. Type the DIADesigner
variable name in its Variable column (or an address in Address when there's no variable). --check looks every
variable up, fills Address and Status, writes the addresses into the build table too, and clicks nothing.
Without --check it then types every address that isn't in the screen yet into its element and reads it back.
Rows with a problem (unknown variable, no address in DIADesigner, bit/word mismatch, a button writing an X
input, an IEC address) are reported and never typed. Elements without a variable keep their placeholder
internal address ($1000.0 ..., $2000 ...), so the project still compiles.

DIAScreen maximised, the screen open at --zoom and scrolled to the top-left; hands off the mouse. Click another
window to stop; rerun to carry on (the CSV is saved after every element).
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import pace

from addresses import (DEFAULT_SIZE, data_size, done_status, is_problem, read_tracking, read_variables, resolve,
                       save_tracking, screen_value, target, update_table)

HERE = Path(__file__).parent
PROBE_ROWS = __import__("json").loads((HERE / "properties_probe.json").read_text(encoding="utf-8"))


class NotThere(Exception):
    """Clicking a row's box didn't select its element (a different one, or none)."""


def element_ok(name, type_, xy, want):
    """Is the selected element `name` (at X/Y `xy`, as Properties shows them) the table row's element: its
    DIAScreen type (`Momentary_002` for Momentary) and within 3 px of the row's X/Y?"""
    if not name or not name.startswith(type_ + "_"):
        return False
    try:
        return all(abs(int(got) - w) <= 3 for got, w in zip(xy, want))
    except (TypeError, ValueError):
        return False


def rows_to_type(rows):
    """Rows whose address isn't in the screen yet (problems, '-' and done rows are left alone)."""
    return [r for r in rows if r["Status"] == "to set"]


def link_problem(rows, link):
    """'' if every address to type is internal ($...) or names its link ({Link}n@...), or a --link is given;
    else what to do. The link name is the project's own (Project > Communication): never guessed."""
    if link:
        return ""
    plc = [target(r) for r in rows_to_type(rows) if not target(r).startswith(("$", "{"))]
    if not plc:
        return ""
    return (f"{len(plc)} PLC address(es) to type (e.g. {plc[0]}): give --link with the PLC link's name as "
            "DIAScreen's Project > Communication shows it (e.g. --link EtherLink1_1)")


def item_of(type_):
    """(DIAScreen item name, its Properties rows) for a table Type, e.g. 'Graphic:State Graphic'."""
    from build_screen import resolve_type
    g, item, _ = resolve_type(type_)[0]
    return item, [p for p, _ in PROBE_ROWS.get(f"{g} > {item}", {}).get("rows", [])]


def select_row(b, row, table_row, zoom):
    """Click the centre of the row's box (from the build table) and check the element: returns its name.
    Raises NotThere if another element (or none) got selected."""
    import draw_buttons
    from pictures import front, pause
    item, props = item_of(table_row["Type"])
    x, y, w, h = (int(float(table_row[k])) for k in ("X", "Y", "Width", "Height"))
    left, top, sw, sh = draw_buttons.to_screen(x, y, w, h, zoom / 100)
    if not draw_buttons.visible((left, top, sw, sh)):
        raise NotThere(f"its box is outside DIAScreen's view at {zoom:g} %: run again with a smaller --zoom")
    deselect, select_at = draw_buttons.deselect, draw_buttons.select_at
    front(b)
    deselect(b.click_at)
    pause(0.4)
    front(b)
    select_at(left + sw // 2, top + sh // 2)
    pause(0.8)
    name = b.selected_id()
    xy = (b.value_of("X", 0, props), b.value_of("Y", 0, props)) if name else (None, None)
    if not element_ok(name, item, xy, (x, y)):
        raise NotThere(f"clicking its box selected {name or 'nothing'}" + (f" at {xy[0]},{xy[1]}" if name else ""))
    return name


def type_row(b, row, props, link, station):
    """Type the row's address into each of its address rows (Uses) and read it back; returns the address."""
    from build_screen import Stop, full_address, same
    want = full_address(target(row), link, station)
    for part in row["Uses"].split("+"):
        prop = f"{part} Address"
        got = b.set_cell(prop, 0, want, props)
        if not same(prop, want, got):
            raise Stop(f"{prop} shows '{got}' after typing '{want}'")
    return target(row)


def press_button(d, name):
    """Press the dialog's button `name`; Stop (not a crash) if it has none."""
    from build_screen import Stop
    from pictures import pause
    btn = [c for c in d.descendants(control_type="Button") if c.window_text() == name]
    if not btn:
        raise Stop(f"the Detail dialog has no '{name}' button: close it by hand")
    btn[0].invoke()
    pause(0.8)


def fill_detail(combos, size, press):
    """Pick `size` (Data Type, Data Format) in the Detail dialog's first two lists, each checked; Cancel and
    Stop on anything unexpected, before anything is picked when the lists aren't there."""
    from build_screen import Stop
    from pictures import pause
    if len(combos) < 2:
        press("Cancel")
        raise Stop(f"the Detail dialog has {len(combos)} list(s), not Data Type and Data Format")
    for cb, want in zip(combos[:2], size):
        if want not in cb.item_texts():
            press("Cancel")
            raise Stop(f"the Detail dialog offers no '{want}'")
        cb.select(want)
        pause(0.5)
        if cb.selected_text() != want:
            press("Cancel")
            raise Stop(f"the Detail dialog shows '{cb.selected_text()}', not '{want}'")
    press("OK")


def set_data_size(b, props, size):
    """Numeric Display: Detail.. dialog -> Data Type / Data Format = `size`, checked, OK."""
    from pywinauto import Desktop
    from pywinauto.controls.win32_controls import ComboBoxWrapper
    from build_screen import Stop
    from pictures import front, pause, u32
    from probe_background import in_row, new_windows
    _, e = b.find_row("Detail..", 0, props)
    if e is None:
        raise Stop("its 'Detail..' row wasn't found")
    before = {x.handle for x in Desktop(backend="win32").windows(process=b.w.process_id())}
    rr = e.rectangle()
    front(b)
    b.click_at(rr.left + (rr.right - rr.left) * 3 // 4, (rr.top + rr.bottom) // 2)
    pause(1.0)
    dlg = (new_windows(b.w.process_id(), before) or [None])[0]
    if dlg is None:                          # the first click shows the row's '...' button
        btns = [c for c in in_row(b.w, e.rectangle()) if c.element_info.control_type == "Button"]
        if btns:
            front(b)
            btns[-1].click_input()
            pause(1.5)
            dlg = (new_windows(b.w.process_id(), before) or [None])[0]
    if dlg is None:
        raise Stop("the Detail dialog didn't open")
    combos = [ComboBoxWrapper(c.handle) for c in dlg.children() if c.class_name() == "ComboBox"]
    d = Desktop(backend="uia").window(handle=dlg.handle)
    fill_detail(combos, size, lambda name: press_button(d, name))
    if u32.IsWindow(dlg.handle) and u32.IsWindowVisible(dlg.handle):
        raise Stop("the Detail dialog is still open after OK")


def save_or_stop(path, rows):
    """Save mid-run; a CSV opened in Excel stops the run like any other Stop (so it goes back to VS Code)."""
    from build_screen import Stop
    try:
        save_tracking(path, rows)
    except SystemExit as ex:
        raise Stop(str(ex)) from None


def stopped(a, rows, label, ex):
    """End a stopped run: the reason first, then save what's done, back to VS Code, exit 1."""
    import pictures
    print(f"\nStopped at {label}: {ex}. Rerun to carry on (done rows are saved).")
    try:
        save_tracking(a.track, rows)
    except SystemExit as locked:
        print(f"  ! {locked} (the rows done in this run are not saved: they are typed again next time)")
    pictures.back_to_code()
    sys.exit(1)


def run(a, rows, variables=None):
    """Find (--find, or rows without an Element) and type, saving the CSV after every row."""
    from build_screen import Builder, Stop, read_table
    from draw_buttons import deselect
    from pictures import at_zoom, back_to_code, pause, reset_zoom
    save = save_or_stop
    from place_momentary import find_window
    if not table_of(a.track).exists():
        sys.exit(f"No build table next to {a.track.name} (looked for {table_of(a.track).name})")
    table = read_table(table_of(a.track))
    w = find_window(a.project).wrapper_object()
    w.set_focus()
    pause(0.8)
    b = Builder(w)
    if b.dialogs():
        sys.exit("A DIAScreen dialog is open: close it first.")
    if not at_zoom(b, a.zoom):
        back_to_code()
        sys.exit(f"DIAScreen isn't at {a.zoom:g} %: set it, scroll to the top-left, and run again.")
    todo = [r for r in rows if r["Uses"] != "-"] if a.find else rows_to_type(rows)
    counts = Counter()
    label = "the start"
    try:
        for r in todo:
            trow = table_row_for(table, r)
            label = f"row {r['Row']:>3} {r['What'] or r['Source']}"
            if trow is None:
                r["Status"] = "not in the build table (its Source is gone): rerun stitch2table.py"
                counts["not found"] += 1
                print(f"  ! {label}: {r['Status']}")
                save(a.track, rows)
                continue
            try:
                name = select_row(b, r, trow, a.zoom)
            except NotThere as ex:
                r["Status"] = f"not found on the screen: {ex}"
                counts["not found"] += 1
                print(f"  ! {label}: {r['Status']}")
                save(a.track, rows)
                continue
            if a.find or not r["Element"]:
                record_found(r, name)
            elif name != r["Element"]:
                r["Status"] = f"element changed ({r['Element']} -> {name}): run --find"
                counts["changed"] += 1
                print(f"  ! {label}: {r['Status']}")
                save(a.track, rows)
                continue
            if not a.find:
                props = item_of(trow["Type"])[1]
                type_row(b, r, props, a.link, a.station)
                status = done_status(r, variables or {})
                v = (variables or {}).get((r.get("Variable") or "").strip().lower())
                size = data_size(v["type"]) if v else None
                if r["Type"] == "Numeric Display" and (size or "(" in (r.get("In screen") or "")):
                    size = size or DEFAULT_SIZE        # back to DIAScreen's default when the variable went
                    set_data_size(b, props, size)
                    status = f"set; {size[0]}, {size[1]}"
                r["In screen"] = screen_value(r, variables or {})   # only once everything above stuck
                r["Status"] = status
                counts["set"] += 1
                print(f"  {label}: {name} <- {r['In screen']}" + (f" ({r['Status'][5:]})" if ";" in r["Status"] else ""))
            else:
                counts["found"] += 1
                print(f"  {label}: {name}")
            save(a.track, rows)
            deselect(b.click_at)
            pause(0.3)
            if not at_zoom(b, a.zoom) and not reset_zoom(b, a.zoom):
                raise Stop(f"DIAScreen's zoom changed and couldn't be reset: set {a.zoom:g} % by hand")
    except Stop as ex:
        stopped(a, rows, label, ex)
    deselect(b.click_at)
    back_to_code()
    print(("\n" + ", ".join(f"{n} {k}" for k, n in counts.items())) if counts else "\nNothing to do.")


def table_of(track_path: Path) -> Path:
    """The build table next to x_addresses.csv: x_table.xlsx (stitch2table's default) or x.xlsx / x.csv (-o)."""
    stem = track_path.name.removesuffix("_addresses.csv")
    names = [f"{stem}_table.xlsx", f"{stem}.xlsx", f"{stem}_table.csv", f"{stem}.csv"]
    return next((track_path.with_name(n) for n in names if track_path.with_name(n).exists()),
                track_path.with_name(names[0]))


def table_row_for(table, row):
    """The build table's row for a tracking row, by Source (never by position)."""
    return next((t for t in table if (t.get("Source") or "").strip() == row["Source"].strip()), None)


def record_found(row, name):
    """--find: record the element; a different element than before has none of the old one's addresses."""
    if name != (row.get("Element") or ""):
        row["In screen"] = ""
    row["Element"] = name


def summary(rows):
    c = Counter("problem" if is_problem(r["Status"]) else r["Status"].split(";")[0] for r in rows)
    placeholders = sum(1 for r in rows if r["Uses"] != "-" and not (r.get("Address") or "").strip()
                       and not is_problem(r["Status"]))
    return (f"{c['to set']} to set, {c['set']} unchanged, {c['problem']} problems, "
            f"{placeholders} left on placeholder")


def check(a):
    """Resolve, save the CSV and the table, print the summary; return the resolved rows."""
    track = read_tracking(a.track)
    if not track:
        sys.exit(f"{a.track}: no rows")
    if not a.variables and any((r.get("Variable") or "").strip() for r in track):
        sys.exit("Rows name DIADesigner variables: give the exports with --variables GVL_1.CSV GVL_2.CSV ...")
    variables, problems = read_variables(a.variables or [])
    rows = resolve(track, variables)
    save_tracking(a.track, rows, note=" (nothing was typed)")
    table = table_of(a.track)
    if table.suffix.lower() == ".xlsx" and table.exists():
        update_table(table, rows)
    elif table.exists():
        print(f"  (the build table {table.name} is a CSV: put the addresses in it by hand, or use .xlsx)")
    for p in problems:
        print(f"  ! variables: {p}")
    for r in rows:
        if is_problem(r["Status"]):
            print(f"  ! row {r['Row']:>3} {r['What'] or r['Source']:<20} {r['Status']}")
    a.variables_found = variables
    print(f"{a.track.name}: {summary(rows)}" + (f"; addresses also written into {table.name}"
                                                if table.exists() and table.suffix.lower() == ".xlsx" else ""))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("track", type=Path, help="<screen>_addresses.csv (from stitch2table.py)")
    ap.add_argument("--variables", type=Path, nargs="+", metavar="CSV",
                    help="DIADesigner variable exports (Class, Identifiers, Address, Type, ...)")
    ap.add_argument("--check", action="store_true", help="look the variables up and report; click nothing")
    ap.add_argument("--find", action="store_true", help="record which DIAScreen element each row is")
    ap.add_argument("--zoom", type=float, help="DIAScreen zoom in percent, as its zoom box shows (e.g. 50)")
    ap.add_argument("--project", help="DIAScreen project, when several are open")
    ap.add_argument("--link", help="PLC link added to short addresses, as Project > Communication names it "
                                   "(needed when PLC addresses are typed; placeholders need none)")
    ap.add_argument("--station", default="1", help="station number added to short addresses")
    pace.add_argument(ap)
    a = ap.parse_args()
    try:
        pace.set_pace(a.pace)
    except ValueError as ex:
        ap.error(str(ex))
    if not a.track.exists():
        sys.exit(f"{a.track}: not found (stitch2table.py writes it next to the table)")
    rows = check(a) if a.variables or not a.find else read_tracking(a.track)
    if a.check:
        return
    if a.zoom is None:
        ap.error("give --zoom (the % in DIAScreen's zoom box), e.g. --zoom 50")
    if not a.find and link_problem(rows, a.link):
        sys.exit(link_problem(rows, a.link))
    if not a.find and not rows_to_type(rows):
        print("Nothing to type.")
        return
    run(a, rows, getattr(a, "variables_found", None))


if __name__ == "__main__":
    main()
