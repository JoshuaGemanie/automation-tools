# PLC addresses for built screens (pipeline step 6) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every built element gets a placeholder internal address at build time, and `set_addresses.py` puts the
real addresses in from DIADesigner variable CSVs, tracked in `<screen>_addresses.csv`.

**Architecture:** StitchtoDIA decides which address rows each element uses, gives placeholders, and writes the
tracking CSV (pure, `s2s/addresses.py`). DIAScreenAuto resolves variables to addresses (pure, `addresses.py`)
and types them into the built screen (`set_addresses.py`). It finds an element by clicking the centre of its
table box, then checks the Properties dropdown name, type and X/Y before typing anything.

**Tech Stack:** Python 3.11, pywinauto, openpyxl, pytest. No git: the record is the ledger
`docs/plans/progress.md` (a new `# SDD ledger — plan: docs/plans/2026-11-26-addresses.md (Native)` section).

**Spec:** `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\docs\design-addresses.md` (approved 2026-11-26).

## Global Constraints

- Tracking CSV columns, in this order: `Row, Element, Type, What, Source, Uses, Kind, Placeholder, Variable, Address, In screen, Status`.
- Tracking file name: `<screen>_addresses.csv`, next to `<screen>_table.xlsx`; written `utf-8-sig` (Excel opens it).
- Uses/Kind per type: Momentary and other buttons with a Write Address → `Write`/`bit`; State Graphic (Data Type Bit) and Simple Indicator → `Read`/`bit`; Numeric Display → `Read`/`word`; Slider → `Write+Read`/`word`; Goto Screen, Time Display → `-`/`-`.
- Placeholders: bits `$1000.0 … $1000.15`, then `$1001.0`; words `$2000`, `$2001`, …; one per element, in table order.
- Variables CSV columns: `Class, Identifiers, Address, Type, Initial Value, Comment`; several files allowed.
- Address forms: Delta (`X0.1`, `Y0.0`, `M2000`, `D0`) as is, with link/station added as `build_screen.full_address`; `%IX<a>.<b>` → `X<a>.<b>`, `%QX<a>.<b>` → `Y<a>.<b>`; other `%` forms are a problem.
- Problems, never typed: unknown variable; same variable in two files with different addresses; empty address; bit/word mismatch; `X` in a Write row; unsupported `%` form.
- Variable wins over a hand-typed Address. Target address = Address, else Placeholder.
- Mouse rules as in DIAScreenAuto: maximised, `--zoom`, `pictures.front()` before every click, `pause()` for waits, `back_to_code()` at the end and on stop.

## Review Focus

1. A variables CSV saved by Excel (cp1252, or `;` separators on a comma-decimal locale) must still be read, or refused with a clear message. Test: Task 2 `test_variables_csv_cp1252_and_semicolons`.
2. The user sorts or deletes rows of the tracking CSV in Excel: rows are matched by Source, never by position. Tests: Task 1 `test_rerun_keeps_user_cells_by_source`, Task 2 `test_resolve_ignores_row_order`.
3. The tracking CSV is open in Excel when the program saves it: clear message, and the work done is reported, not lost silently. Test: Task 2 `test_save_tracking_open_in_excel`.
4. An element deleted and redrawn by hand in DIAScreen (stale Element name): nothing is typed into a different element. Test: Task 4 `test_element_check_refuses_other_element`.
5. Identifier case: IEC identifiers are case-insensitive, so `I_XSTART` finds `i_xStart`. Test: Task 2 `test_variable_names_ignore_case`.

---

### Task 1: Tracking CSV and placeholders in StitchtoDIA (no mouse)

**Files:**
- Create: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\s2s\addresses.py`
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\stitch2table.py` (after `write_table`; with `--no-pictures` too)
- Test: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\tests\test_addresses.py` (conveyor fixture `tests/fixtures/conveyor/`)

**Interfaces:**
- Produces:
  - `TRACK_COLUMNS: list[str]` (Global Constraints order).
  - `uses(type_: str) -> tuple[str, str]`, which returns (Uses, Kind). `type_` as in the table (`Graphic:State Graphic` → `State Graphic`).
  - `place_holders(rows: list[dict], bit_word=1000, word=2000) -> list[str]`: one per row, `""` for `-`.
  - `what(row: dict, elements, texts) -> str`: the row's Label if any. Otherwise the nearest plain-text label (not a number, not a clock) whose box is left of or above the element's box, inside the smallest panel holding the element, within 160 px; `""` if none.
  - `tracking_rows(rows, elements, texts, old: list[dict] | None = None) -> list[dict]`: Row = table index + 2. Keeps old Variable, Address, In screen and Element by Source.
  - `add_placeholders(rows) -> None`: puts each placeholder into the row's `Write Address` and/or `Read Address` per Uses.
  - `read_tracking(path) -> list[dict]`, `write_tracking(path, rows) -> None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_uses_per_type():
    assert uses("Momentary") == ("Write", "bit") and uses("Graphic:State Graphic") == ("Read", "bit")
    assert uses("Numeric Display") == ("Read", "word") and uses("Slider") == ("Write+Read", "word")
    assert uses("Goto Screen") == ("-", "-") and uses("Time Display") == ("-", "-")

def test_placeholders_bits_then_words_in_table_order():
    rows = [{"Type": t} for t in ["Momentary"] * 17 + ["Numeric Display", "Goto Screen", "Slider"]]
    ph = place_holders(rows)
    assert ph[0] == "$1000.0" and ph[15] == "$1000.15" and ph[16] == "$1001.0"
    assert ph[17:] == ["$2000", "", "$2001"]

def test_conveyor_tracking_rows():        # the fixture's 17 rows
    t = {r["Source"]: r for r in tracking_rows(*conveyor())}
    start = t["E09 btn-start"]
    assert (start["Row"], start["Uses"], start["Kind"], start["Placeholder"]) == (3, "Write", "bit", "$1000.0")
    assert start["What"] == "START" and t["E16 lamp-running"]["What"] == "RUNNING"
    assert all(r["Status"] == "placeholder" for r in t.values() if r["Uses"] != "-")

def test_placeholders_go_into_the_table():
    rows = [{"Type": "Momentary", "Write Address": "", "Read Address": ""},
            {"Type": "Slider", "Write Address": "", "Read Address": ""}]
    add_placeholders(rows)
    assert rows[0]["Write Address"] == "$1000.0" and rows[0]["Read Address"] == ""
    assert rows[1]["Write Address"] == rows[1]["Read Address"] == "$2000"

def test_rerun_keeps_user_cells_by_source():
    first = tracking_rows(*conveyor())
    edited = [dict(r) for r in reversed(first)]                # the user sorted it in Excel
    for r in edited:
        if r["Source"] == "E09 btn-start":
            r.update(Variable="i_xStart", Address="X0.1", Element="Momentary_002")
    again = {r["Source"]: r for r in tracking_rows(*conveyor(), old=edited)}
    assert (again["E09 btn-start"]["Variable"], again["E09 btn-start"]["Element"]) == ("i_xStart", "Momentary_002")

def test_cli_writes_tracking_csv(tmp_path):   # run stitch2table on a copy of the fixture folder
    ...  # assert <screen>_addresses.csv exists, header == TRACK_COLUMNS, and the table's START row has Write Address $1000.0
```

(`conveyor()` returns `(rows, elements, texts)` from the fixture via `make_rows(..., pictures=True)`. The two
`What` values are checked against the fixture; if the fixture's labels are elsewhere, the test asserts what
the fixture's text.csv really holds, and the ledger notes it.)

- [ ] **Step 2: Run** `python -m pytest tests/test_addresses.py -q`. Expected: FAIL, `ModuleNotFoundError: s2s.addresses`.
- [ ] **Step 3: Implement** `s2s/addresses.py`. In `stitch2table.py`, call `add_placeholders(rows)` before `write_table`. Then `tracking_rows(rows, els, texts, old=read_tracking(path) if path.exists() else None)` and `write_tracking`; a `PermissionError` exits like the table's. Print `   N addresses (N placeholders, N set by you) -> <path>`.
- [ ] **Step 4: Run** `python -m pytest tests/test_addresses.py tests/test_table.py -q`. Expected: all pass.
- [ ] **Step 5: Ledger** line. Run `stitch2table.py` on `Projects/Test01_Conveyor/svg_out2/stitch_industrial_conveyor_hmi_panel` and check the CSV by eye: 17 rows, 4 with `-`.

---

### Task 2: Resolve variables to addresses: `set_addresses.py --check` (no mouse)

**Files:**
- Create: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\addresses.py`, `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\set_addresses.py`
- Test: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\tests\test_addresses.py` (variables fixture: a copy of `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\libraries\samples\Example Conveyor Project Variables\GVL_*.CSV` in `tests/fixtures/vars/`)

**Interfaces:**
- Consumes: the tracking CSV of Task 1 (columns only: DIAScreenAuto keeps whatever header it reads, in order).
- Produces:
  - `read_variables(paths: list[Path]) -> tuple[dict[str, dict], list[str]]`: key = identifier lower-cased, value `{"name","address","type","file"}`; plus problems for the same name with different addresses. Encodings tried: utf-8-sig, then cp1252. Delimiter sniffed from `,` / `;`. A file without an `Identifiers` column → `SystemExit("<file>: not a DIADesigner variables export (no Identifiers column)")`.
  - `delta_address(addr: str) -> tuple[str, str]`: returns (address, problem). For example `("X0.1","")`, `("%IX0.0" → "X0.0","")`, `("", "no address in DIADesigner")`, `("%MW3" → "", "IEC address %MW3: give the Delta address")`.
  - `kind_of(var_type: str) -> str`: `bit` for BOOL, else `word`.
  - `address_kind(addr: str) -> str`: `bit` for X/Y/M/SM/S or any `<dev><n>.<bit>`; `word` for D/SR/W/HC; `either` for T/C and `$` forms without a dot; `$n.b` → bit.
  - `resolve(track: list[dict], variables: dict) -> list[dict]`: returns the rows with Address and Status filled. Status is `to set`, `set` (target == In screen), `placeholder`, `-`, or the problem text.
  - `target(row) -> str`: Address or Placeholder.
  - `save_tracking(path, rows) -> None`: raises `SystemExit("<path> is open in Excel: close it and run again (nothing was typed)")` on `PermissionError`.
  - `update_table(table: Path, track: list[dict]) -> None`: writes target addresses into the `.xlsx` Write/Read Address cells of each Row per Uses.
  - CLI: `set_addresses.py TRACK --variables F [F ...] [--check] [--zoom Z] [--find] [--link L] [--station S]`.

- [ ] **Step 1: Write the failing tests**

```python
def test_conveyor_variables_resolve():
    v, problems = read_variables(sorted(VARS.glob("*.CSV")))
    assert v["i_xstart"]["address"] == "X0.1" and problems == []

def test_variable_names_ignore_case():
    v, _ = read_variables(sorted(VARS.glob("*.CSV")))
    rows = resolve([track_row("Write", "bit", Variable="I_XSTART")], v)
    assert rows[0]["Address"] == "X0.1"

def test_button_writing_an_input_is_a_problem():
    rows = resolve([track_row("Write", "bit", Variable="i_xStart")], vars_of(i_xStart=("X0.1", "BOOL")))
    assert "input" in rows[0]["Status"] and rows[0]["Address"] == ""

def test_problems_are_reported_not_typed():
    v = vars_of(a=("", "BOOL"), b=("D10", "INT"), c=("%MW3", "INT"), d=("M5", "BOOL"))
    st = [r["Status"] for r in resolve([track_row("Read", "bit", Variable=n) for n in "abcd"]
                                        + [track_row("Read", "bit", Variable="zz")], v)]
    assert st[0].startswith("no address") and "word" in st[1] and "%MW3" in st[2] and st[3] == "to set"
    assert "not in the variables" in st[4]

def test_iec_bits_become_delta():
    assert delta_address("%IX0.3") == ("X0.3", "") and delta_address("%QX1.2") == ("Y1.2", "")

def test_variable_wins_and_placeholder_is_the_fallback():
    r = resolve([track_row("Write", "bit", Variable="d", Address="M9"), track_row("Write", "bit")],
                vars_of(d=("M5", "BOOL")))
    assert r[0]["Address"] == "M5" and target(r[1]) == "$1000.0" and r[1]["Status"] == "to set"

def test_resolve_ignores_row_order():   # resolve() returns rows in the order given, each by its own data
    a, b = track_row("Write", "bit", Source="E1", Variable="d"), track_row("Read", "word", Source="E2")
    assert [r["Source"] for r in resolve([b, a], vars_of(d=("M5", "BOOL")))] == ["E2", "E1"]

def test_same_name_two_addresses_is_a_problem(tmp_path):
    ...  # two files, i_xStart X0.1 and M2000 -> problems == ["i_xStart: X0.1 in A.CSV, M2000 in B.CSV"]

def test_variables_csv_cp1252_and_semicolons(tmp_path):
    ...  # write "Class;Identifiers;Address;Type;Initial Value;Comment\nVAR;bTemp°;D5;INT;;\n" as cp1252 -> address D5

def test_save_tracking_open_in_excel(tmp_path, monkeypatch):
    ...  # monkeypatch open/Path.write_text to raise PermissionError -> SystemExit mentioning "open in Excel"

def test_update_table_writes_targets(tmp_path):
    ...  # a 3-row xlsx (Momentary, Slider, Goto Screen); after update_table: Write $1000.0 / Write+Read M5 resolved / untouched
```

(`track_row(uses, kind, **cells)` builds a TRACK_COLUMNS dict with Placeholder `$1000.0` (bit) or `$2000`
(word). `vars_of(**name=(address, type))` builds the `read_variables` dict.)

- [ ] **Step 2: Run** `python -m pytest tests/test_addresses.py -q`. Expected: FAIL, `ModuleNotFoundError: addresses`.
- [ ] **Step 3: Implement** `addresses.py`, plus the `--check` path of `set_addresses.py`: read, resolve, save, update the table, print the summary `N to set, N unchanged, N problems, N left on placeholder` and each problem with its What and Variable. A row whose `Uses` is `-` stays `-`.
- [ ] **Step 4: Run** `python -m pytest tests -q`. Expected: all pass.
- [ ] **Step 5: Dry run** on the conveyor CSV with the example GVL files and two Variables typed in (START = `i_xStart`, RUNNING = `q_xStartLightGreen`). Expected: START reports the X-input problem, RUNNING resolves to `Y0.0`, and the others stay on placeholders. Ledger.

---

### Task 3: The build records each element's DIAScreen name (no mouse for the tests)

**Files:**
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\build_screen.py` (`main`, after a row's print; not for the background)
- Test: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\tests\test_addresses.py`

**Interfaces:**
- Consumes: `addresses.save_tracking`.
- Produces: `addresses.tracking_path(table: Path) -> Path` (`x_table.xlsx` → `x_addresses.csv`); `addresses.record_element(table: Path, row_n: int, sid: str) -> bool` (False when there is no tracking file or no such Row; an open-in-Excel file prints a warning and the build carries on).

- [ ] **Step 1: Tests:**
  - `test_record_element_fills_the_row`: Row 3 gets `Momentary_002`, and the other rows are unchanged;
  - `test_record_element_without_tracking_file`: returns False;
  - `test_tracking_path`.
- [ ] **Step 2: Run.** Expected: FAIL (`AttributeError`).
- [ ] **Step 3: Implement.** In `build_screen.main`, call `record_element(a.table, job["n"], sid)` for table rows.
- [ ] **Step 4: Run** `python -m pytest tests -q`. Expected: all pass. Ledger.

---

### Task 4: `set_addresses.py`: find and type (mouse)

Mouse: **yes (~5 min)**, Step 6, on the conveyor screen (Screen_1 of project "test"). Ask the user for "go".

**Files:**
- Modify: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\set_addresses.py`
- Test: `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\tests\test_addresses.py`

**Interfaces:**
- Consumes:
  - from Task 2: `resolve`, `target`, `save_tracking`;
  - from build_screen: `Builder` (`selected_id`, `value_of`, `set_cell`, `click_at`), `full_address`, `same`, `read_table`, `PROBE`;
  - from draw_buttons: `select_at`, `to_screen`, `deselect`;
  - from pictures: `front`, `pause`, `at_zoom`, `back_to_code`.
- Produces:
  - `element_ok(name: str, type_: str, xy: tuple[str, str], want: tuple[int, int]) -> bool`: name starts with the type's DIAScreen item name (`State Graphic`, `Momentary`, …), and X/Y are within 3 px of the table's.
  - `rows_to_type(track) -> list[dict]`: rows whose Uses ≠ `-`, Status not a problem, and target ≠ In screen.
  - `select_row(b, row, table_row, zoom) -> str`: deselect, click the centre of the row's box, check with `element_ok`, and return the name. Raises `Stop` if a different element is selected.
  - `type_row(b, row, props, link, station) -> str`: `set_cell` for `Write Address` and/or `Read Address` with `full_address(target)`, reads each back with `same`, and returns the value read.

- [ ] **Step 1: Tests:**
  - `test_element_check_refuses_other_element`: `State Graphic_018` at (0,0) for a lamp at (286,149) → False; `Momentary_002` at (27,189) → True; `Momentary_003` at (27,267) for (27,189) → False;
  - `test_rows_to_type_skips_problems_and_done`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement** the mouse path in `set_addresses.py`.
  - **Find** (`--find`, or a row with an empty Element): `select_row`, then record Element.
  - **Type:** for each row in `rows_to_type`, `select_row`. If the name ≠ Element, Status = `element changed: run --find` and skip the row. Then `type_row`. On success, In screen = the target and Status = `set`.
  - Save the tracking CSV after every row (`save_tracking`).
  - On `Stop`: save, print `Stopped at <What> (row N): <why>. Rerun to carry on.`, then `back_to_code()`.
  - Check the zoom after every row, as in build_screen.
- [ ] **Step 4: Run** `python -m pytest tests -q`. Expected: all pass.
- [ ] **Step 5: Dry check:** `set_addresses.py <conveyor CSV> --variables <fixture GVLs> --check`. Expected: 13 to set (all placeholders), 0 problems.
- [ ] **Step 6: Live, with the user's go:**
  1. `--find --zoom 50`. Expected: 13 Elements recorded, the same names as the build log (Momentary_002 …).
  2. Run without `--find`. Expected: 13 set, each read back.
  3. The user compiles in DIAScreen: 0 errors.
  4. Ledger.

---

### Task 5: Data size, real variables, README

Mouse: **yes (~3 min)**, Steps 1 and 3.

**Files:**
- Modify: `set_addresses.py`, `addresses.py`, tests, `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\README.md` (section "Addresses")

- [ ] **Step 1: Probe (read-only):** select `Numeric Display_009`. Find where its data type is set: no Properties row has it (properties_probe.json), so look in `Detail...`, record the dialog's controls (like `probe_background.py`), and Cancel.
  - If it can be set by a dropdown in that dialog: `data_size(var_type) -> str` (INT/UINT/WORD → 16-bit, DINT/UDINT/DWORD → 32-bit, REAL → float, with the dialog's exact value names). Test `test_data_size_per_type`. `type_row` sets it for word rows.
  - Otherwise, ledger a ruling: Status gets `set; check data type by hand: <size>` for word rows whose type isn't 16-bit.
- [ ] **Step 2: Run** `python -m pytest tests -q`. Expected: all pass.
- [ ] **Step 3: Live:** type real variables for the conveyor screen. The user picks the variables, or uses the Example Conveyor GVLs (inputs moved to M addresses in a copy, like Direct Drop). Run `--check`, then type. The user compiles.
- [ ] **Step 4: README** section "Addresses":
  - the 3 commands (`stitch2table`, `set_addresses --check`, `set_addresses`, plus `--find` for older screens);
  - the tracking CSV columns;
  - what each problem means and its fix (an X input on a button: give the HMI an M copy in DIADesigner);
  - placeholders.

  Ledger `Task 5: complete`.
