# HMI screen editor

A browser page to change the HMI pages by hand, then generate new images. You can move markers and other
elements, change text and borders, and add rectangles and labels. "Generate" then makes the new mock-up,
the DIAScreen background, and a copy of the DIAScreen project with the moved elements.

## Start

Double-click `Start Screen Editor.bat` (or run `python server.py`). The editor opens at
http://127.0.0.1:8765. Close the black window to stop it. It runs on this PC only, with no installs:
Python's standard library, plus Playwright and Edge, which the toolchain already uses.

## Use

- **Page:** the dropdown lists every page folder (a folder with `code.html`) in `StitchHMIdesign`.
  ✎ = it has edits.
- **Select:** click selects the deepest element under the mouse. Click a name in the path at the top of
  the panel, or Alt+click, to select its parent.
  - Green box = a DIAScreen element (`nav-`, `btn-`, `lamp-`, `val-`, `ind-`, `clock-` ids).
  - Blue box = artwork only.
- **Move:** drag (start inside the selection box), or use the arrow keys (1 px; Shift = 10 px).
- **Resize:** drag the corner square, or type W / H.
- **Text:** double-click an element, then change its text in the panel (Enter applies it). You can also
  set the font size and colour.
- **Borders:** set the width, style (solid / dashed / dotted / none), colour, corner radius and fill.
- **Add:** "+ Rectangle" (a border box) and "+ Text" (a label). Delete removes them.
- **Hide:** the Del key hides a page element. "Hidden elements" lists them, with Show to bring them back.
- **Undo / Redo:** Ctrl+Z / Ctrl+Y. "Undo all on this" resets the selected element.
- **Save:** Ctrl+S.
- **Generate:** saves, then makes:

| Output | What |
|---|---|
| `<page>/screen.png` | the new mock-up (render.py) |
| `<page>/generated/background.svg` | the new DIAScreen background (stitch2svg `--no-elements`; bag maker pages in their build variant: lamps off, values blank) |
| `<page>/generated/moved.csv` | the DIAScreen elements you moved, resized or hid |
| `<page>/generated/boxes_before.json`, `boxes_after.json` | every DIAScreen element id's box without / with the edits |
| `<page>/generated/NEXT_STEPS.txt` | what is left to do in DIAScreen |
| `.dpa out` (with "update .dpa copy") | `.dpa in` with the moved elements of **every** edited bag maker page moved |

### The .dpa copy

This only applies to the bag maker pages (`bagmaker_test_v1/<screen>`). `home_v5` is screen 1; the old
`home` page has no screen now.

- **Defaults:** `.dpa in` = `HMI_dpa_work\NewHMI2_home_v5.dpa`, `.dpa out` = `HMI_dpa_work\NewHMI2_edited.dpa`.
  They are saved in `settings.json`.
- **How elements are found:** each moved element is found near its box *without* the edits (same element
  type, within 24 px), then shifted by how far its box moved and resized by the same amount.
- **Running it again is safe:** an element already at its new box is left alone, so a `.dpa in` that has
  some of the moves already is fine.
- **Not found / hidden:** an element that isn't found is listed ("not found"); move it in DIAScreen. A hidden
  element is not deleted from the project; delete it in DIAScreen.
- **Pictures are not changed.** Import `generated/background.svg` into the picture bank and set it as the
  screen's background, either by hand or by asking Claude, which uses the mouse. Then compile.
- The input file is never overwritten.

## How edits are stored

- `<page>/edits.json` holds the edits.
- `code.html` gets them as a small `<script>` just before `</body>`, between `<!-- screen-editor:start -->`
  and `<!-- screen-editor:end -->`. Every renderer (render.py, stitch2svg, the box measurement, build.py)
  therefore sees the edits.
- The first Save keeps the untouched page as `code_before_editor.html`.
- If a `gen.py` rewrites a page, the script is gone but `edits.json` is not. To put the edits back, run
  `python editor/edits_layer.py apply <page folder>`, or open the page in the editor and Save. Generate does
  this too. Elements that have no id are found by their position in the page (`nth-child`), so a big
  layout change in `gen.py` can make such an edit miss; ids are always safe.
- `python editor/edits_layer.py strip <page folder>` takes the script out (edits.json is kept).

## Files

| File | What |
|---|---|
| `server.py` | local web server: pages, save, generate job |
| `editor.html` | the editor page |
| `apply_edits.js` | puts the edits on a page (used by the editor and inside code.html) |
| `edits_layer.py` | edits.json ↔ code.html, page list, CLI apply/strip |
| `generate.py` | screen.png, background.svg, moved elements, .dpa copy (`python generate.py PAGE [--dpa-in IN --dpa-out OUT] [--no-render]`) |
| `tests/test_editor.py` | `python -m pytest editor/tests -q` from StitchHMIdesign (9 tests) |
