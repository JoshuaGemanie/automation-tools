# Design: PLC addresses for built screens (pipeline step 6)

Status: draft for approval, 2026-11-26.

## Why

A screen built by the pipeline has every element in place with its pictures, but no addresses. DIAScreen
won't compile it until the buttons, lamps and displays point somewhere. Today the user types internal
addresses by hand to get a compile, and later types the real PLC addresses by hand again, one element at a
time. The PLC side already exists as DIADesigner variables, and DIADesigner exports them as CSV.

What the user wants:
1. **A screen that compiles straight after the build**: every element that needs an address gets a
   placeholder internal address.
2. **A program that puts the real addresses in**: it reads DIADesigner variable CSVs and types each
   element's address into the built screen.
3. **A CSV that keeps track of the elements**: which element is which, which variable it uses, and
   whether that address is in the screen.

## Goals, non-goals, anti-goals

Goals
- One tracking CSV per screen, written by the pipeline, that the user edits in Excel.
- The user types a **variable name** (e.g. `i_xStart`) per element; the program looks its address up in
  the DIADesigner export(s).
- The program types the addresses into the elements **on the built screen** (approach 1, chosen by the
  user). It reads each value back, and on a rerun touches only rows whose address changed.
- Works for a screen built before this feature (the conveyor screen) as well as new builds.

Non-goals
- **Guessing the variable from names.** The user chose to fill in every variable by hand.
- DIAScreen "DIA Tag" import (tags by name instead of addresses). It's a different way of linking HMI and
  PLC; not explored here.
- Changing anything in the DIADesigner project. The program only reads its export.
- Goto Screen targets, Numeric Display styling, Invisible/Interlock addresses.

Anti-goals: what would make this a failure even if it works
- An address typed into the **wrong element**.
- An address DIAScreen accepts but the PLC can't use, for example a button writing an `X` input. The
  Direct Drop project hit exactly this, and its inputs were moved to `M2000–M2037` for the HMI.
- Losing the pictures, positions or styles of the built screen.
- Silently keeping an old address when the user changed the variable.

## Approaches (chosen: 1)

1. **Edit the built screen in place (chosen).** Select each element by its DIAScreen name in the
   Properties dropdown, then type its address row(s) and read them back. Pictures and positions are
   untouched. A rerun is quick and touches only changed rows.
2. Put the addresses in the build table and rebuild the screen. This reuses the tested build path, but
   every change means emptying the screen and a 10-minute rebuild, and hand edits are lost. (The table
   still gets the addresses, so a future rebuild keeps them.)
3. DIAScreen's own import, or editing the project file directly. No per-element address import was
   found, and the file format is undocumented, so a wrong write could corrupt the project.

## The tracking CSV: `<screen>_addresses.csv`

Written by `stitch2table.py` next to the table, one row per table row. If the file already exists, the
user's Variable and Address cells are kept (matched by Source); the other columns are refreshed.

| Column | Filled by | Content |
|---|---|---|
| Row | stitch2table | the table row (Excel row number), as `build_screen.py --from` uses |
| Element | build / `--find` | DIAScreen's name, e.g. `Momentary_002` (empty until built or found) |
| Type | stitch2table | Momentary, Goto Screen, State Graphic, Numeric Display, Slider, Time Display |
| What | stitch2table | what the user sees: the button text or nearby label (START, RUNNING, MOTOR SPEED) |
| Source | stitch2table | Stitch id (`E09 btn-start`), the stable key |
| Uses | stitch2table | which address rows the program sets: `Write`, `Read`, `Write+Read` or `-` (rules below) |
| Kind | stitch2table | `bit` or `word`: what the element needs |
| Placeholder | stitch2table | the internal address it gets at build time, e.g. `$1000.0` |
| Variable | **user** | DIADesigner identifier, e.g. `i_xStart`. Empty = keep the placeholder |
| Address | program / user | resolved from Variable; or typed by the user directly (e.g. `M2000`) when there's no variable |
| In screen | program | the address last typed and read back from DIAScreen |
| Status | program | `placeholder`, `set`, `to set`, or the problem in words |

"What" comes from the button's own text, or else from the nearest label in `text.csv` (the label left
of or above the element, inside the same panel). It only helps the user find the row; nothing depends on it.

### Which rows each type uses (from properties_probe.json)

| Type | Uses | Kind | Note |
|---|---|---|---|
| Momentary (and other buttons with a Write Address) | Write | bit | Read stays None, so the pressed picture follows the finger |
| State Graphic lamp (Data Type Bit) | Read | bit | |
| Simple Indicator | Read | bit | |
| Numeric Display | Read | word | |
| Slider | Write+Read | word | the same address in both rows |
| Goto Screen, Time Display | - | - | no address needed |

### Placeholders (my call, can be changed by options)

Internal memory, so it compiles with no PLC: bits from `$1000.0` (16 per word: `$1000.0 … $1000.15`,
then `$1001.0`); words from `$2000`. One per element, in table order. `stitch2table` writes them into the
table's Write/Read Address columns, so the existing build types them in; nothing new is needed in the
build except recording the Element name.

## The program: `set_addresses.py` (DIAScreenAuto)

```
python set_addresses.py <screen>_addresses.csv --variables GVL_INPUTS.CSV GVL_OUTPUTS.CSV --check
python set_addresses.py <screen>_addresses.csv --variables GVL_INPUTS.CSV GVL_OUTPUTS.CSV --zoom 50
python set_addresses.py <screen>_addresses.csv --find --zoom 50
```

1. **Resolve (no mouse; `--check` stops here).** Read every variables CSV (columns `Class, Identifiers,
   Address, Type, Initial Value, Comment`; several files allowed, e.g. one per GVL). For each row with a
   Variable, fill Address and report a problem instead when:
   - the variable isn't in any file, or is in two files with different addresses;
   - its Address is empty (DIADesigner picks one at compile time, so the HMI has nothing fixed to point at;
     the fix is to give it an address in DIADesigner, as Direct Drop did);
   - bit vs word doesn't match: a BOOL on a display, an INT on a button or lamp;
   - a Write row would get an `X` input (an HMI can't drive a physical input);
   - the address form isn't one DIAScreen takes: Delta form `X0.1`, `Y0.0`, `M2000`, `D0` is used as is
     (the link and station are added as in `build_screen.py`); IEC `%IX0.0` → `X0.0` and `%QX0.0` → `Y0.0`;
     any other `%` form is reported.

   Rows with a problem aren't typed. The CSV is written back with Address and Status, and a summary is
   printed: N to set, N unchanged, N problems (listed), N left on placeholder.
   The address a row should have is its Address, or else its Placeholder. So a screen built before
   placeholders existed (the conveyor screen) gets them on the first run. If the user fills both Variable
   and Address, Variable wins and Address is overwritten (my call). `--link` and `--station` work as in
   `build_screen.py`. The resolved addresses are also written into the build table's Write/Read Address
   columns, so a rebuild keeps them.
2. **Type (mouse).** For each row where that address differs from In screen: select its Element in the
   Properties dropdown, check the dropdown shows it, type the address into each row in Uses (with
   `set_cell`), read it back, and record In screen and Status. For words, set the display's data size when
   the variable needs it (16-bit for INT/UINT/WORD, 32-bit for DINT/UDINT/DWORD, float for REAL). The
   exact DIAScreen row and values are probed first. On a stop: everything done so far is saved in the CSV,
   so a rerun carries on.
3. **Find (`--find`, mouse, read-only).** For a screen built before this feature: go through the Properties
   dropdown's elements, read each one's X/Y/Width/Height, and match it to a CSV row by Type and position
   (within 3 px). Fill Element; report rows with no match or two matches.

Same rules as the other DIAScreenAuto tools: DIAScreen maximised at the given zoom, hands off, the mouse
wiggles during waits, clicking another window stops the run, and the run ends back in VS Code.

## Changes to existing tools

- `stitch2table.py`: write `<screen>_addresses.csv` and the placeholders in the table.
- `build_screen.py`: after each row is built, write its Element name into `<screen>_addresses.csv` if
  that file is next to the table.
- README: a section "Addresses".

## Left to the builder

- How to select an element by name in the Properties dropdown without the 202 % zoom side effect that
  `ComboBox.select()` had on the Style dropdown (probe first; the arrow + click recipe is the fallback).
- The Numeric Display / Slider data-size row names and values (probe with `build_screen.py --props`).
- How the "What" label is picked when several labels are near an element.
