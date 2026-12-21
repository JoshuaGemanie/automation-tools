#!/usr/bin/env python3
r"""stitch2table - make a DIAScreenAuto build_screen.py table from a screen stitch2svg converted.

  python stitch2table.py svg_out/<screen>            # writes svg_out/<screen>/<screen>_table.xlsx
  python stitch2table.py svg_out                     # every converted screen in svg_out
  python stitch2table.py svg_out/<screen> -o pump.csv --keep-keypad

One row per live element (buttons, lamps, values, clock) at its box on the panel; panels, icons and plain text
stay in the background picture. Fill in the yellow Write/Read Address cells (M0, D100, X0.1 ...), then:
  cd C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto
  python build_screen.py <table> --zoom 50 --dry-run
  python build_screen.py <table> --zoom 50 --screen <name>
Buttons and lamps get their Stitch pictures (Picture 0/1 columns; --no-pictures for the old labelled
table). It also writes <screen>_pictures.txt (the files to import into the picture bank, in bank order) and,
if a button or lamp state has no picture, <screen>_missing_pictures.txt + a "Missing pictures" sheet naming
the file to draw. Nothing is drawn for you: put the file in elements/ and run stitch2table.py again.
The Skipped sheet says what was left out and why (keypad keys, parts hidden in the Stitch design, overlaps).
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

from s2s.inputs import parse_wh
from s2s.addresses import add_placeholders, read_tracking, tracking_rows, write_tracking
from s2s.table import make_rows, missing_pictures, picture_files, read_outputs, write_table


def screens(paths):
    for p in paths:
        p = Path(p)
        if (p / "elements.csv").exists():
            yield p
        elif p.is_dir():
            found = sorted(d for d in p.iterdir() if (d / "elements.csv").exists())
            if not found:
                sys.exit(f"{p}: no elements.csv here or in its folders (run stitch2svg.py first)")
            yield from found
        else:
            sys.exit(f"{p}: not a stitch2svg output folder")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folders", nargs="+", type=Path, help="stitch2svg output: svg_out/<screen>, or svg_out")
    ap.add_argument("-o", "--out", type=Path, help="table file (.xlsx or .csv); only with one screen")
    ap.add_argument("--page", type=parse_wh, default=(1024, 600), help="panel size (default 1024x600)")
    ap.add_argument("--no-pictures", action="store_true",
                    help="labelled buttons/indicators at their touch box, no picture columns (the old table)")
    ap.add_argument("--keep-keypad", action="store_true", help="also draw keypad keys (id key-*) as buttons")
    a = ap.parse_args()

    todo = list(screens(a.folders))
    if a.out and len(todo) > 1:
        sys.exit("-o works with one screen; leave it out to write <screen>_table.xlsx in each folder")
    for folder in todo:
        els, texts = read_outputs(folder)
        pics = not a.no_pictures
        have = {f.name for f in (folder / "elements").iterdir()} if (folder / "elements").is_dir() else None
        rows, skipped = make_rows(els, texts, page=a.page, keep_keypad=a.keep_keypad, pictures=pics, have=have)
        missing = missing_pictures(rows, els, have) if pics else []
        out = a.out or folder / f"{folder.name}_table.xlsx"
        # named after the table (x_table.xlsx / x.csv -> x_addresses.csv), as DIAScreenAuto looks for it
        track_path = out.with_name(out.stem.removesuffix("_table") + "_addresses.csv")
        track = tracking_rows(rows, els, texts, old=read_tracking(track_path) if track_path.exists() else None)
        add_placeholders(rows, track)             # the tracked address, else an internal placeholder
        try:
            write_table(out, rows, skipped, folder.name, missing=missing)
            write_tracking(track_path, track)
        except PermissionError as ex:
            sys.exit(f"{ex.filename}: can't write it (open in Excel?). Close it and run again.")
        kinds = ", ".join(f"{n} {t}" for t, n in Counter(r["Type"] for r in rows).most_common())
        print(f"{folder.name}: {len(rows)} elements ({kinds}) -> {out}")
        live = [t for t in track if t["Uses"] != "-"]
        mine = sum(1 for t in live if t["Variable"] or t["Address"])
        print(f"   {len(live)} addresses ({len(live) - mine} placeholders, {mine} set by you) -> {track_path}")
        for src, why in skipped:
            print(f"   skipped {src}: {why}")
        if not pics:
            continue
        imports = picture_files(rows, folder.name)
        listed = folder / f"{folder.name}_pictures.txt"
        listed.write_text("\n".join(imports) + "\n", encoding="utf-8")
        print(f"   {len(imports)} pictures to import (bank order) -> {listed}")
        gaps = folder / f"{folder.name}_missing_pictures.txt"
        if not missing:
            gaps.unlink(missing_ok=True)
            print("   no pictures missing")
            continue
        lines = [f"{m['Source']:<22} state {m['State']}  {m['File']:<38} {m['Size']:>7}  like {m['Like']}"
                 for m in missing]
        gaps.write_text("Draw these, save them in elements/ under exactly these names (.svg or .png), then run "
                        "stitch2table.py again.\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
        print(f"   {len(missing)} pictures missing -> {gaps}")
        for line in lines:
            print(f"      {line}")


if __name__ == "__main__":
    main()
