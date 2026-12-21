# Place every element with its pictures (pipeline step 5) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** From one Stitch `.zip`, build a DIAScreen screen where every button and lamp is a native element at
its Stitch position wearing its Stitch pictures (normal + pressed), on top of the full-screen background picture.

**Architecture:** StitchtoDIA's table step (`s2s/table.py`) decides *what* goes where and *which picture files*
each element wears, and writes the list of files to import. DIAScreenAuto's `build_screen.py` draws each row
(existing), then, through a new `pictures.py` module (lifted from the proven `set_pictures.py`), opens the
Picture Name picker, fills each state slot, sets Style by dropdown, reads the result back, and guards the zoom.

**Tech Stack:** Python 3.11, pywinauto (UIA + win32), Pillow, openpyxl, pytest.

**Spec:** `docs/design-elements.md` (what an element is) plus the facts measured on 2026-11-25 below.

## Measured facts this plan relies on (DIAScreen 1.9, project "test", 1366×768 maximised, zoom 50 %)

- Button / State Graphic Properties have a **Picture Name** row; clicking its value shows a `...` button that opens
  a Qt picker (untitled `#32770` window of DIAScreen's process): category tree (Private → bank name), tile list,
  one slot per state (`State 0`, `State 1`), green OK / red Cancel (first / last UIA Button; `invoke()` them, their
  lower half is under the taskbar).
- A bank's tiles load only after a **real click** on the bank's tree item. Tiles are UIA ListItems without names,
  4 per row, in the bank's order (Conveyor01: file-name order). Tile 16 (17th) is below the visible list.
- Putting a picture in a slot = click the slot, then **double-click** the tile (single click only selects).
- After OK the Picture Name row reads `Private/<file name>` for state 0.
- The spin box right of the Properties object dropdown (Edit at about (1303,169)) is the element's state number.
- Style is a dropdown row (Standard / Raised / Round / Invisible). Choosing with pywinauto `ComboBox.select()`
  **zooms the canvas to 202 %**; opening it with its arrow and clicking the entry does not.
- Zoom reset recipe (user): status-bar 100 % button (1349,708), then zoom-out (1206,708) five times → 50 %.
  Zoom check: at 50 % the page is white at screen x = 260+512−20 and grey at 260+512+20 (y = 271).
- A drag that starts on an existing element moves it; `build_screen.py` refuses overlapping rows.

## Global Constraints

- DIAScreen maximised on the 1366×768 screen, Elements ribbon tab, screen scrolled to top-left, **zoom 50 %**.
- Panel 1024×600. Pictures live in a Private bank named after the project (e.g. `Conveyor01`).
- No git in these folders: no commits. Record each task's result and rulings in `docs/plans/progress.md`
  (the existing ledger format).
- Any step that clicks in DIAScreen first checks DIAScreen (or its picker) is the foreground window and stops
  if not; it never sends keys or clicks to another window.
- Every run that touched DIAScreen ends at 50 % zoom (checked; reset by the recipe; stop and say so if it can't).

## Mouse use (the user asked)

| Task | Uses the mouse/keyboard in DIAScreen? |
|---|---|
| 1 Table with pictures | No: code and tests only |
| 2 `pictures.py` module | Yes, once, about 1 min: live check on the HOME button |
| 3 Background picture | Yes, about 2 min: probe + one placement |
| 4 `build_screen.py` integration | Yes, about 10–15 min: the whole Conveyor screen |
| 5 End-to-end from the zip | Yes, about 15–20 min: import 17+ pictures, then build |

While a DIAScreen step runs: hands off mouse and keyboard. Clicking another window pauses it safely
(it stops before its next click; rerun with `--from <row>`).

## Review Focus

1. **Bank order differs from file-name order** (pictures imported by hand in another order, or extra pictures in
   the bank) → expect a stop naming the element, not a wrong picture. Task 4 reads Picture Name back for every
   state and stops on mismatch; Task 2's `tile_index` test pins the order rule.
2. **Bank has fewer/more tiles than the import list** → stop before any picture is set, with both counts (Task 4).
3. **A tile below the visible list** (background, banks with > 16 pictures) → scrolled into view, not refused
   (Task 2 `test_tile_below_view_is_scrolled` live check on tile 16 in Task 3).
4. **Zoom changes mid-run** → that row is finished, zoom reset, run continues; if the reset fails, stop with
   "set 50 % by hand, rerun --from N" (Task 4).
5. **Picture box below an element's DIAScreen minimum size** (17×17 FAULT lamp as a State Graphic) → placed,
   reported as resized, not skipped (Task 1 `test_lamp_uses_picture_box_and_min_size`; Task 4 live build shows
   whether DIAScreen grows it).

---

### Task 1: Table rows carry picture boxes and picture files; write the import list

Mouse: **no**.

**Files:**
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\s2s\table.py` (`COLUMNS`, `make_rows`, new `picture_files`)
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\stitch2table.py` (write `<screen>_pictures.txt`)
- Test: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\tests\test_table.py`

**Interfaces:**
- Produces: `COLUMNS` gains `"Picture 0", "Picture 1", "Style"` (after `"Height"`).
  `make_rows(elements, texts, page=(1024, 600), keep_keypad=False, pictures=True) -> (rows, skipped)`.
  `picture_files(rows, screen: str) -> list[str]`: sorted file names to import: the screen SVG
  `<screen>.svg` plus every non-empty `Picture 0/1` cell, no duplicates.
  `stitch2table.py` writes `svg_out/<screen>/<screen>_pictures.txt`, one file name per line, in that order.

Rules (pictures=True):
- button → its own Type (unchanged), placed at the **picture box** (`x,y,w,h`), `Picture 0` = first file in
  `files`, `Picture 1` = the `_pressed` file, `Style` = `Invisible`, `Label` empty (the text is in the picture).
- lamp → `Graphic:State Graphic` at the picture box, `Data Type` = `Bit` (two states: 0 off, 1 on), `Style`
  empty. **No pictures are made or guessed (user, 2026-11-25: "a converter, not an AI prompt").** Which state
  Stitch drew is read from the data: picture box bigger than hit box = it has a glow = drawn **on** (slot 1);
  same size = drawn **off** (slot 0). The other slot takes `<stem>_off.svg` / `<stem>_on.svg` (or `.png`)
  if the user has put that file in `elements/`; else it stays empty and is listed as missing.
  A lamp whose hit box is under 12×12 px is skipped: `"decoration (under 12 px)"`.
- button with no pressed file → `Picture 1` = `<stem>_pressed.svg` if the user added it, else empty + missing.
- `missing_pictures(rows, elements, have) -> list[dict]` with keys `Source, State, File, Size, Like`
  (Size = picture box `WxH`, Like = the Stitch picture of the other state). `stitch2table.py` prints them,
  writes `<screen>_missing_pictures.txt`, and adds a "Missing pictures" sheet to the table. Rerunning
  after adding the files picks them up (they then appear in Picture 0/1 and the import list).
- `make_rows(..., have=None)`: `have` = file names in the screen's `elements/` folder; `None` = the `files`
  column only.
- a value text whose box lies inside a panel that also contains a slider, and whose top is within 40 px below
  the slider's bottom, is skipped: `"slider scale label: part of the background picture"`.
- everything else unchanged. pictures=False reproduces today's table exactly.

- [ ] **Step 1: Write the failing tests** (fixture: the conveyor `elements.csv`/`text.csv` copied to
  `tests/fixtures/conveyor/`)

```python
def test_button_uses_picture_box_and_both_pictures():
    rows = rows_by_source(conveyor())
    r = rows["E09 btn-start"]
    assert (r["X"], r["Y"], r["Width"], r["Height"]) == (27, 189, 216, 75)
    assert r["Picture 0"] == "E09_btn-start_button.svg"
    assert r["Picture 1"] == "E09_btn-start_button_pressed.svg"
    assert r["Style"] == "Invisible" and r["Label"] == ""

def test_lamp_is_state_graphic_with_one_picture():
    r = rows_by_source(conveyor())["E16 lamp-running"]
    assert r["Type"] == "Graphic:State Graphic"
    assert (r["X"], r["Y"], r["Width"], r["Height"]) == (286, 149, 37, 37)
    assert r["Picture 0"] == "E16_lamp-running_lamp.svg" and r["Picture 1"] == ""

def test_lamp_uses_picture_box_and_min_size():      # E18 picture is 17x17
    r = rows_by_source(conveyor())["E18 lamp-fault"]
    assert (r["X"], r["Y"], r["Width"], r["Height"]) == (296, 249, 17, 17)
    # State Graphic's minimum size is unmeasured: MIN_SIZE has no entry, so no growth here. If DIAScreen
    # grows it, build_screen reports "Width/Height ... (not N: its minimum size?)": then add the measured
    # minimum to MIN_SIZE and change this assert to the grown box.

def test_tiny_lamp_is_decoration():
    rows, skipped = make_rows(*conveyor())
    assert "E35" not in {r["Source"].split()[0] for r in rows}
    assert any(s.startswith("E35") and "decoration" in why for s, why in skipped)

def test_slider_scale_labels_are_skipped():
    rows, skipped = make_rows(*conveyor())
    labels = {"0%", "25%", "50%", "75%", "100%"}
    assert not [r for r in rows if r["Notes"].removeprefix("sample ") in labels]
    assert sum("slider scale label" in why for _, why in skipped) == 5
    assert "E32" in {r["Source"].split()[0] for r in rows}          # the 75 % readout stays

def test_pictures_false_is_unchanged():
    rows, _ = make_rows(*conveyor(), pictures=False)
    assert rows_by_source((rows,))["E09 btn-start"]["X"] == 32       # touch box, as before

def test_picture_files_sorted_unique_with_background():
    files = picture_files(make_rows(*conveyor())[0], "stitch_industrial_conveyor_hmi_panel")
    assert files == sorted(files) and len(files) == len(set(files)) == 17
    assert files[-1] == "stitch_industrial_conveyor_hmi_panel.svg"
```

- [ ] **Step 2: Run** `python -m pytest tests/test_table.py -q` → the new tests FAIL (KeyError `Picture 0`,
  missing `picture_files`).
- [ ] **Step 3: Implement** the rules above in `make_rows`, `picture_files`, and the `_pictures.txt` write in
  `stitch2table.py` (also print `"<n> pictures to import -> <path>"`).
- [ ] **Step 4: Run** `python -m pytest -q` → all pass (the existing 67 + new).
- [ ] **Step 5: Regenerate** `python stitch2table.py "Projects\Test01_Conveyor\svg_out\stitch_industrial_conveyor_hmi_panel"`
  → 17 rows (6 buttons, 4 lamps, 5 Numeric Display, 1 Time Display, 1 Slider), 17 pictures listed.
- [ ] **Step 6: Ledger** line in `progress.md`.

---

### Task 2: `pictures.py`: the proven picker/dropdown/zoom steps as a module

Mouse: **yes, once (~1 min)**, Step 6.

**Files:**
- Create: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\pictures.py`
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\set_pictures.py` (becomes a thin CLI over `pictures.py`)
- Test: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\tests\test_pictures.py` (new folder; pure functions only)

**Interfaces:**
- Consumes: `build_screen.Builder` (`find_row`, `value_of`, `click_at`, `selected_id`, `dismiss`),
  `build_screen.Stop`, `draw_buttons.ORIGIN`.
- Produces:
  - `tile_index(import_list: list[str], file: str) -> int`: position of `file` in the bank (= its index in
    the import list); raises `Stop(f"{file} is not in the import list")`.
  - `at_zoom(main_w, zoom: float) -> bool`: the canvas pixel check (white inside / grey beyond the page edge).
  - `reset_zoom(builder, main_w, zoom: float) -> bool`: the 100 % + 5× zoom-out recipe; only for 50, else False.
  - `set_pictures(builder, main_w, rows: list[str], bank: str, tiles: list[int]) -> None`: open picker from
    the Picture Name row, Private → bank (expand, click), check tile count, per state click slot + double-click
    tile (scrolling the tile into view with its ScrollItem pattern when its bottom is below 715), OK.
    Raises `Stop` (after Cancel) on any failure.
  - `picture_name(builder, rows, state: int) -> str`: set the state spin box to `state`, read the Picture Name
    row, set it back to 0. (Probe in Step 6 first: if changing the spin box does more than switch the shown
    state, fall back to reading state 0 only and say so in the ledger.)
  - `choose(builder, main_w, rows, prop: str, value: str) -> str`: dropdown row by arrow + click of the entry
    (never `ComboBox.select()`); returns the value read back.
  - `bank_tile_count(...)` is internal to `set_pictures`; the count check compares with `len(import_list)`.

- [ ] **Step 1: Write the failing tests**

```python
def test_tile_index_follows_import_list():
    files = ["E09_a.svg", "E09_a_pressed.svg", "E10_b.svg", "screen.svg"]
    assert tile_index(files, "E10_b.svg") == 2

def test_tile_index_unknown_file_stops():
    with pytest.raises(Stop, match="not in the import list"):
        tile_index(["a.svg"], "b.svg")

def test_at_zoom_reads_canvas(tmp_path):          # the user's 50 % and the 202 % screenshots as fixtures
    assert at_zoom_image(Image.open(FIX / "zoom50.png"), 50) is True
    assert at_zoom_image(Image.open(FIX / "zoom202.png"), 50) is False
```
  (`at_zoom_image(img, zoom) -> bool` is the pure half of `at_zoom`; fixtures copied from
  `images\7.png` and `final_check2.png`, the latter offset by the window border: pass the origin in.)

- [ ] **Step 2: Run** `python -m pytest tests -q` (from DIAScreenAuto) → FAIL (no module `pictures`).
- [ ] **Step 3: Implement** `pictures.py` by moving the code from `set_pictures.py` (capture, picker steps, Style
  by click, zoom check/reset) into the functions above; add the ScrollItem scroll and `picture_name`.
- [ ] **Step 4: Run** the tests → PASS.
- [ ] **Step 5: Rewrite** `set_pictures.py` to call `pictures.py`; add `--import-list FILE` and `--files F0 [F1]`
  as an alternative to `--tiles`.
- [ ] **Step 6: Live check (mouse, ~1 min)** on an empty spot: draw HOME
  (`Goto Screen`, 599,547,121,53) with `build_screen.py`, then
  `python set_pictures.py --box 599 547 121 53 --bank Conveyor01 --import-list <..._pictures.txt> --files E36_nav-home_button.svg E36_nav-home_button_pressed.svg --style Invisible --zoom 50`
  Expected: `picture_name` state 0 = `Private/E36_nav-home_button.svg`, state 1 = `..._pressed.svg`;
  `Style now: Invisible` (first real Standard → Invisible change); every zoom line `unchanged`.
- [ ] **Step 7: Ledger.**

---

### Task 3: Background picture

Mouse: **yes (~2 min)**.

The full-screen SVG must sit under everything, but a drag starting on it would move it, and it overlaps every row.

**Files:**
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\pictures.py` (add `set_background(...)`)
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\build_screen.py` (`--background FILE`)

**Interfaces:**
- Produces: `set_background(builder, main_w, bank: str, tile: int) -> str` returning how it was done
  (`"screen property"` or `"element sent to back"`); `build_screen.py --background <file>` runs it after all rows.

- [ ] **Step 1: Probe (mouse)**: with nothing selected, open Screen Properties `Detail...` and dump its controls
  (same dump style as `probe_picker.py`) → is there a background picture field that opens the same picker?
- [ ] **Step 2a (if yes):** `set_background` fills it through the picker (tile 16 → tests the scroll).
- [ ] **Step 2b (if no):** draw `Graphic:State Graphic` at 0,0 1024×600 **after** all rows (the drag starts at
  page (2,2), which no row covers), give it the picture, then send it to back: probe the right-click menu / Arrange
  commands of the selected element for "Send to Back" and use that entry by name.
- [ ] **Step 3: Live check** on the current test screen: buttons still clickable-selectable on top, background
  visible, zoom 50 %. Ledger which way it went.

---

### Task 4: `build_screen.py` sets pictures and dropdowns per row

Mouse: **yes (~10–15 min)**, Step 5.

**Files:**
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\build_screen.py` (`make_plan`, `build`, `main`)

**Interfaces:**
- Consumes: Task 1 table columns; Task 2 `tile_index`, `set_pictures`, `picture_name`, `choose`, `at_zoom`,
  `reset_zoom`; Task 3 `set_background`.
- Produces: CLI `python build_screen.py TABLE --zoom 50 --bank NAME --import-list FILE [--background FILE]
  [--from ROW] [--rows ...] [--dry-run]`.

Behaviour:
- `make_plan`: `Picture 0/1` and `Style` are no longer property columns. A row with pictures needs `--bank` and
  `--import-list`, every file in the list (else listed in "Table problems", nothing clicked), and an element type
  whose probe rows include `Picture Name`. `Style` must be one of the probe's dropdown values for that type.
- `build`: draw → typed cells → coords (as today) → `set_pictures` (if any) → `choose("Style")` (if any) →
  verify `picture_name` for each given state ends with its file → deselect.
- Before the first row: count the bank's tiles once in the picker; stop if ≠ `len(import list)`.
- After each row: `at_zoom`; if not, `reset_zoom`; if that fails, stop: `"zoom changed and couldn't be reset:
  set 50 % by hand, then rerun --from N"`.
- End: switch back to VS Code (as `set_pictures.py` does).

- [ ] **Step 1: Dry run** must list, per row, the pictures and tile numbers:
  `python build_screen.py <table.xlsx> --zoom 50 --bank Conveyor01 --import-list <_pictures.txt> --dry-run`
  → 17 rows, buttons `tiles 0,1 / 2,3 / 4,5 / 10,11 / 12,13 / 14,15`, lamps `6 / 7 / 8 / 9`, no problems.
- [ ] **Step 2: Dry run with a broken import list** (remove one line) → "Table problems" names that file;
  nothing clicked.
- [ ] **Step 3: Implement** the behaviour above.
- [ ] **Step 4: Repeat Steps 1–2** → as expected.
- [ ] **Step 5: Live build (mouse, ~10–15 min)**: user clears Screen_1 (or makes a new screen), 50 %, top-left;
  run with `--background stitch_industrial_conveyor_hmi_panel.svg`. Expected: 17 rows `built and checked`, every
  picture read back, zoom unchanged/reset lines only, background under everything.
- [ ] **Step 6: Ledger.**

---

### Task 5: End-to-end from the zip, and the docs

Mouse: **yes (~15–20 min)**, Steps 3–4.

**Files:**
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\import_pictures.py` (`--list FILE`: import exactly these files,
  in this order, from the folders given)
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\README.md` (new section "Build the screen in DIAScreen")
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\docs\plans\progress.md`

- [ ] **Step 1:** `import_pictures.py --list` dry run on the conveyor import list → 17 files in list order.
- [ ] **Step 2: Fresh run, no mouse**: `stitch2svg.py` + `stitch2table.py` on the conveyor zip into a new
  `svg_out2` → same 17 rows, 17 pictures.
- [ ] **Step 3: Import (mouse)**: new bank `Conveyor02` via `import_pictures.py --list ... --bank Conveyor02`.
- [ ] **Step 4: Build (mouse)** on a new empty screen with `--bank Conveyor02`.
- [ ] **Step 5: User check** in Offline Simulation: pressing START shows the pressed picture; layout matches
  `check/stitch_industrial_conveyor_hmi_panel_reference.png`.
- [ ] **Step 6:** README section: the four commands in order, the DIAScreen setup (maximised, 50 %, top-left,
  hands off), what to fill by hand afterwards (addresses, Goto Screen targets). Ledger.

## Not in this plan (decide later)

- **Lamp on/off pictures:** decided 2026-11-25: the converter only reports them (Task 1 `missing_pictures`);
  the user draws them. Nothing is generated.
- Native Numeric Display styling (transparent background, font/colour from `text.csv`) so values match the design.
- PLC addresses and Goto Screen targets: still filled in the table by hand.
- Other panel sizes / zoom levels / screen resolutions than the measured 1366×768 at 50 %.
