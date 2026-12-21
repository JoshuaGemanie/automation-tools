"""Give one DIAScreen element its state pictures from a Picture Bank, then set dropdown rows (e.g. Style
Invisible, so only the picture shows), deselect, and switch back to VS Code. The steps are in pictures.py.

    python set_pictures.py --box 27 189 216 75 --bank Conveyor01 --tiles 0 1 --style Invisible --zoom 50
    python set_pictures.py --box 599 547 121 53 --bank Conveyor01 --import-list <screen>_pictures.txt \\
        --files E36_nav-home_button.svg E36_nav-home_button_pressed.svg --style Invisible --zoom 50

--box          the element's panel X Y W H (selected by clicking its centre if nothing is selected)
--tiles        each state's tile in the bank (0 = first, left to right, top to bottom); state 0 first
--import-list  the bank's import list (stitch2table's <screen>_pictures.txt): with --files, the tiles are
               found by file name, and the bank must hold exactly that many pictures
--set ROW=VAL  any other dropdown row, e.g. --set "Data Type=Bit" (repeatable)

Click another window to stop it.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from build_screen import Builder, Stop
from draw_buttons import deselect, select_at, to_screen
from pictures import at_zoom, back_to_code, choose, front, picture_name, reset_zoom, set_pictures, tile_index
from place_momentary import find_window

HERE = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--box", type=int, nargs=4, required=True, metavar=("X", "Y", "W", "H"))
    ap.add_argument("--bank", required=True)
    ap.add_argument("--tiles", type=int, nargs="+")
    ap.add_argument("--import-list", type=Path)
    ap.add_argument("--files", nargs="+")
    ap.add_argument("--style")
    ap.add_argument("--set", action="append", default=[], metavar="ROW=VALUE")
    ap.add_argument("--zoom", type=float, default=50)
    a = ap.parse_args()
    bank_size = None
    if a.files:
        if not a.import_list:
            sys.exit("--files needs --import-list")
        listed = [x.strip() for x in a.import_list.read_text(encoding="utf-8").splitlines() if x.strip()]
        a.tiles, bank_size = [tile_index(listed, f) for f in a.files], len(listed)
    if not a.tiles:
        sys.exit("give --tiles, or --import-list with --files")
    choices = ([("Style", a.style)] if a.style else []) + [tuple(s.split("=", 1)) for s in a.set]

    w = find_window().wrapper_object()
    w.set_focus()
    time.sleep(0.8)
    b = Builder(w)
    at_zoom(b, a.zoom, "start")
    if b.dialogs():
        sys.exit("A DIAScreen dialog is open: close it first.")
    if not b.selected_id():
        l, t, sw, sh = to_screen(*a.box, a.zoom / 100)
        front(b)
        select_at(l + sw // 2, t + sh // 2)
        time.sleep(0.8)
    sid = b.selected_id()
    if not sid:
        sys.exit(f"No element got selected at {a.box}: is it there?")
    item = sid.rsplit("_", 1)[0]
    probe = json.loads((HERE / "properties_probe.json").read_text("utf-8"))
    key = next((k for k in probe if k.endswith(f"> {item}")), None)
    rows = [p for p, _ in probe[key]["rows"]] if key else []
    print(f"selected {b.selected()}")

    for state in set_pictures(b, rows, a.bank, a.tiles, bank_size):
        print(f"  state {state}'s picture not set: this element has no state {state} slot")
    print(f"Picture Name now: {picture_name(b, rows)}")
    at_zoom(b, a.zoom, "after picker OK")
    for prop, value in choices:
        print(f"{prop} now: {choose(b, rows, prop, value)}")
        at_zoom(b, a.zoom, f"{prop} chosen")

    front(b)
    deselect(b.click_at)
    time.sleep(0.5)
    if not at_zoom(b, a.zoom, "after deselect") and not reset_zoom(b, a.zoom):
        print(f"! DIAScreen's zoom changed and couldn't be put back to {a.zoom:g} %: set it by hand")
    back_to_code()
    time.sleep(0.8)
    at_zoom(b, a.zoom, "after switching to VS Code")
    print("Done.")


if __name__ == "__main__":
    try:
        main()
    except Stop as ex:
        back_to_code()
        sys.exit(f"Stopped: {ex}")
