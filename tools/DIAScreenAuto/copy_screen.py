"""Address files for a screen copied from a finished one (build once, copy many).

Building a screen element by element takes minutes; pasting a finished one takes seconds. For screens that
share a layout (every VSD conveyor page): build the first one, copy its elements onto the other screens in
DIAScreen, then let this tool make each copy's address files and set_addresses.py re-point the copy.

    python copy_screen.py svg_out/conveyor/conveyor_addresses.csv --to elevator --replace Conv4=Elevator
    python set_addresses.py svg_out/conveyor/elevator_addresses.csv --variables GVL_IO.csv GVL_HMI.csv --check
    (open the copied screen in DIAScreen at 50 %, scrolled to the top-left)
    python set_addresses.py svg_out/conveyor/elevator_addresses.csv --variables GVL_IO.csv GVL_HMI.csv --zoom 50

Each --replace OLD=NEW changes the Variable column (plain text, case-sensitive, in the order given), so
hmi_xConv4Start becomes hmi_xElevatorStart. A row whose variable changed gets a fresh address; set_addresses
finds its element on the copy by position and types it. A row whose variable stays the same (a mode button
shared by every page) is left as pasted. Writes <to>_addresses.csv and <to>_table.xlsx next to the template's;
never overwrites. The background picture (it shows the template's title) is changed with set_pictures.py.
"""
import argparse
import shutil
import sys
from pathlib import Path

from addresses import read_tracking, save_tracking
from set_addresses import table_of


def copy_rows(rows, replacements):
    """(new rows, rows that keep the template's variable). The template rows are not changed."""
    out, kept, used = [], [], set()
    for row in rows:
        r = dict(row)
        out.append(r)
        r["Element"] = ""                           # the copy's elements have other names
        var = (r.get("Variable") or "").strip()
        if not var:
            continue
        new = var
        for old, rep in replacements:
            if old in new:
                used.add(old)
                new = new.replace(old, rep)
        if new == var:
            kept.append(r)
            continue
        r["Variable"] = new
        for col in ("Address", "From", "In screen", "Status"):
            if col in r:
                r[col] = ""
    unused = [old for old, _ in replacements if old not in used]
    if unused:
        raise SystemExit(f"--replace {', '.join(unused)}: no variable contains it (check the spelling and case)")
    return out, kept


def copy_files(track, to, replacements):
    """Write <to>_addresses.csv and the build table copy; return (tracking path, table path, kept rows)."""
    track = Path(track)
    table = table_of(track)
    if not table.exists():
        raise SystemExit(f"No build table next to {track.name} (looked for {table.name})")
    new_track = track.with_name(f"{to}_addresses.csv")
    suffix = table.name[len(track.name.removesuffix("_addresses.csv")):]     # _table.xlsx, .xlsx, ...
    new_table = track.with_name(f"{to}{suffix}")
    for p in (new_track, new_table):
        if p.exists():
            raise SystemExit(f"{p} already exists: delete it first, or pick another --to name")
    rows, kept = copy_rows(read_tracking(track), replacements)
    shutil.copyfile(table, new_table)
    save_tracking(new_track, rows)
    return new_track, new_table, kept


def pair(s):
    if "=" not in s or not s.split("=", 1)[0]:
        raise argparse.ArgumentTypeError(f"'{s}': write OLD=NEW, e.g. Conv4=Elevator")
    old, new = s.split("=", 1)
    return old, new


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("track", type=Path, help="the finished screen's <screen>_addresses.csv")
    ap.add_argument("--to", required=True, help="name for the copy's files, e.g. elevator")
    ap.add_argument("--replace", type=pair, action="append", required=True, metavar="OLD=NEW",
                    help="text to change in every variable name (repeat for more)")
    a = ap.parse_args()
    new_track, new_table, kept = copy_files(a.track, a.to, a.replace)
    print(f"Wrote {new_track.name} and {new_table.name}")
    if kept:
        print(f"{len(kept)} row(s) keep the template's variable (shared on purpose? e.g. the mode buttons):")
        for r in kept:
            print(f"  row {r['Row']:>3} {r['Source']:<28} {r['Variable']}")
    print("Next: set_addresses.py " + new_track.name + " --variables ... --check, then without --check "
          "(the copied screen open in DIAScreen).")


if __name__ == "__main__":
    sys.exit(main())
