# stitch2svg

Turns Google Stitch screens into vector SVG pictures that import cleanly into Delta **DIAScreen**
(tested on DIAScreen 1.9 with a DOP-300 panel, DOP-3S07S3E2, 1024×600). Each screen becomes one
picture. There are no tags, buttons or PLC addresses; add native DIAScreen objects on top if you
need them.

## Install (once)

```
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## Use

1. Design the screen in Stitch with the prompts in [docs/stitch-prompt-guide.md](docs/stitch-prompt-guide.md)
   (7" and 10" DOP-300, light or dark), then export it as a **.zip**.
2. Run:

   ```
   python stitch2svg.py stitch_export.zip -o svg_out
   ```

   The input can also be a folder of exported screens, or a single `code.html`.
   You need internet access, because Stitch pages load Tailwind and Google Fonts from CDNs.
3. Check `svg_out/check/<name>_compare.png`. It shows the browser reference, how DIAScreen will
   draw the SVG (Qt5) and the browser's own render, each with a mismatch %.
4. In DIAScreen: **Picture Bank → import** `svg_out/<name>.svg`, then place a Picture element at
   X=0, Y=0, sized to the panel (1024×600).

| Option | Meaning |
|---|---|
| `--size 1024x600` | panel resolution |
| `--design 1280x800` | lay out at this size, then scale down to `--size` (for Stitch screens designed bigger than the panel) |
| `--threshold 3.0` | warn when the mismatch % is above this |
| `--scale 2` | resolution of the glow/shadow images inside the SVG |
| `--keep-intermediate` | also keep the PDF and the unrepaired SVG in `check/` |

## What it does

1. Chromium renders the page at panel size with a frozen clock, so clocks and "live" values
   come out the same every run. It saves a reference PNG and a one-page PDF.
2. PyMuPDF turns the PDF into SVG with all text converted to outlines. The panel doesn't need the
   fonts.
3. Repairs for DIAScreen:
   - PyMuPDF's white mask backdrops become black, which stops faint boxes around glows.
   - Every masked group (Tailwind glows and soft shadows) is drawn by Chromium as a transparent
     PNG and embedded in its place.
4. An audit checks for features DIAScreen can't draw. Qt5 and Chromium render the result, and
   both are compared to the reference.

## What DIAScreen's SVG renderer supports (measured)

| Works | Broken |
|---|---|
| shapes, rounded corners, strokes, dashes | `<style>` CSS block → drawn black |
| linear/radial gradients | `rgba()` colours → drawn black |
| opacity, `style=""` attribute | `mask` → ignored |
| transforms, viewBox | `clip-path` → ignored |
| embedded PNG/JPEG | `filter` (shadows) → ignored |
| `<text>` in system fonts | `<text>` using fonts embedded from a PDF → invisible |

**Known limit:** DIAScreen ignores clip paths. That did no visible harm on the sample screens, but
a design with content cropped by a container (scroll lists, rounded photo corners) may show the
hidden part. Check the compare image.

## Individual elements (buttons, lamps, panels…)

By default every run also cuts each control, indicator and panel out as its own transparent SVG,
in every state, into `svg_out/<screen>/`:

```
svg_out/<screen>/
  elements.csv        one row per element: id, kind, html_id, text, x, y, w, h (picture box, includes glows),
                      hit_x, hit_y, hit_w, hit_h (the control's own box: use it for the touch area),
                      states, files, generated_pressed, qt5_mismatch, problems
  text.csv            every label/value outside the controls: text, font, size, weight, colour, x, y, w, h
  elements/E05_btn-101a-hand_button.svg           normal state
  elements/E05_btn-101a-hand_button_pressed.svg   pressed state
  check/elements_map.png                           reference screen with every element's box and id
  check/E05_states.png                             all states of one element side by side
```

| kind | what it is | states |
|---|---|---|
| `button` | `<button>`, links, `role=button`, `onclick`, checkbox/radio | normal, pressed (`--hover` adds hover) |
| `slider` | `<input type=range>` | normal |
| `lamp` | small round dot with a colour (≤ 24 px) | normal |
| `indicator` | small rounded box with only text/icon in it: status pills, badges | normal |
| `icon` | icon-font glyph or inline `<svg>` outside a control | normal |
| `panel` | card / tile with a background or border, drawn **without** its exported children and labels | normal |

The pressed state is Stitch's own design (its `active:` Tailwind classes), so buttons that shift or
change colour when pressed come out exactly as designed. A button with no pressed design gets a
generated one, 15 % darker, marked `generated_pressed=yes`. Both states share one box, so swapping
them in DIAScreen never moves the picture.

**In DIAScreen:** import `<screen>.svg` and place it as a Picture at 0,0 (the reference layer). Then,
for each row in `elements.csv`, add the matching object at that X/Y/W/H over the picture:
Button → State Graphics, state 0 = the normal file, state 1 = the `_pressed` file; Lamp / State Graphic
for lamps and indicators; Picture for panels and icons. Labels and values in `text.csv` become native
Text / Numeric Display objects.

### Excel build checklist

Each run also writes `svg_out/<screen>/<screen>_checklist.xlsx`: one row per element **and** per
label/value, in Stitch's document order, so you can work down the list in DIAScreen and tick each
row off. Columns:

| Column | Content |
|---|---|
| Done | dropdown ☐ / ☑ (ticked rows grey out; the Progress cell counts them) |
| ID, Element name | `E##` for pieces, `T##` for text rows; the label and/or Stitch id |
| DIAScreen object | the DIAScreen 1.9 element to add: `Button`, `Indicator > Simple Indicator`, `Graphic > State Graphic`, `Analog > Slider`, `Data Display > Numeric Display`, `Drawing > Text` |
| DIAScreen settings | what to set: Button Type suggestion, which SVG is state 0 / state 1, font for text rows, notes |
| SVG files / SVG states | the files for this row and whether pressed is Stitch's own or generated |
| X, Y, W, H, Touch box | position and size on the panel; the touch box is shown when the control is smaller than its picture |
| Notes | export problems or a Qt5 preview that differs from the browser |

The "Notes" sheet explains the mapping. The element per kind is a judgement kept in
`s2s/diascreen.py` (static artwork is mapped to State Graphic with a single state), so adjust the
table there if your project uses a different element.

Options: `--no-elements` (full screen only), `--hover`, `--text bake` (keep labels drawn inside
panels), `--include CSS` / `--exclude CSS` to force or skip elements, `--as KIND=CSS` to force a kind
(e.g. `--as lamp=.status-dot`).

## Build the screen in DIAScreen

Four commands take a Stitch zip to a built DIAScreen screen: every element is placed at its picture box
with its pictures, and the full screen is behind them as the background. The last two drive DIAScreen with
the mouse (DIAScreenAuto). Run all four from this folder, as in "Use" above.

```
python stitch2svg.py stitch_export.zip -o svg_out
python stitch2table.py svg_out/<screen>
python C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\import_pictures.py --bank <Bank> --list svg_out/<screen>/<screen>_pictures.txt svg_out/<screen>/elements svg_out
python C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\build_screen.py svg_out/<screen>/<screen>_table.xlsx --zoom 50 --bank <Bank> --import-list svg_out/<screen>/<screen>_pictures.txt --background <screen>.svg
```

1. **stitch2svg** cuts the screen and each element into SVGs (see above).
2. **stitch2table** writes three files into `svg_out/<screen>/`:
   - `<screen>_table.xlsx`: one row per DIAScreen element (type, X/Y/W/H, Picture 0/1, Style, Data Type,
     State Counts). It also has a "Missing pictures" sheet.
   - `<screen>_pictures.txt`: the import list. The picture bank must hold these files in this order,
     because the build finds each picture by its place in the list.
   - `<screen>_missing_pictures.txt`: only written when pictures are missing (see below).

   Buttons get Style Invisible, so only their picture shows. Lamps become State Graphics with Data
   Type Bit and 2 states. A button or lamp with no picture file at all stays a plain, labelled button
   or Simple Indicator at its touch box. `--no-pictures` gives the old table for every element.
3. **import_pictures** puts exactly the listed files into a Private picture bank, in list order.
   Pictures already in the bank are kept. If it pauses, rerun the same command to carry on.
4. **build_screen** draws each row, sets its pictures, properties and position, and reads every value
   back. Then it draws the background as a full-page State Graphic and sends it to the back. Add
   `--dry-run` first: it checks the table and prints the plan without clicking anything. It also
   checks Style and Data Type values against the lists DIAScreen offers (in DIAScreenAuto's
   `dropdown_values.json`; for a type not in it, run `probe_dropdowns.py <table> --zoom 50` on a built
   screen that has one).

**Before the two DIAScreen commands:**
- maximise DIAScreen;
- open an **empty** screen;
- set the zoom to 50 % and scroll the page to the top-left.

Then keep your hands off the mouse until the command ends. The mouse wiggles during waits so you can
see the run is still going. Clicking another window stops the run safely. After a stop during the
build, rerun with `--from <row>` (the message says which row).

**Missing pictures.** Stitch draws each lamp in one state only. Stitch2table tells which state that is:
a picture with a glow is the ON state, one without is OFF. It lists the other state as missing (file name,
size, and the picture it should match) and leaves that slot empty. To fill it:
1. Draw the picture at that size, as `<name>_off.svg` / `<name>_on.svg` (or `.png`). Give it an opaque
   background, because the screen picture behind already shows Stitch's lamp.
2. Put it in `svg_out/<screen>/elements/`.
3. Rerun `stitch2table.py`, then import into a **new** bank and build again. The new file is sorted
   into the middle of the import list, so the old bank's order no longer matches it. Or give just that
   lamp its picture with DIAScreenAuto's `set_pictures.py`.

**Fill in by hand afterwards:**
- each Goto Screen button's target screen;
- the Numeric Displays' look: they keep DIAScreen's default box.

PLC addresses are filled in by `set_addresses.py` (next section).

Goto Screen buttons have only one picture slot, so their pressed picture is not used. The build
reports it.

## Addresses

Every element is built with a **placeholder** internal address, so the project compiles straight away:
bits `$1000.0, $1000.1 …` for buttons and lamps, words `$2000, $2001 …` for displays and the slider.
To give the elements their real PLC addresses:

1. Export the PLC variables from DIADesigner as CSV (one file per variable list is fine).
2. Open `svg_out/<screen>/<screen>_addresses.csv` in Excel. In the **Variable** column, type the DIADesigner
   variable for each element you want linked (e.g. `i_xStart` next to START). Leave a row empty to keep its
   placeholder. To go back to the placeholder later, clear its Variable. If there's no variable, you can type an address (e.g. `M2000`) in **Address** instead.
   Save it as CSV and close it.
3. Check, without the mouse:

   ```
   python C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\set_addresses.py svg_out/<screen>/<screen>_addresses.csv --variables GVL_INPUTS.CSV GVL_OUTPUTS.CSV --check
   ```

   It fills in Address and Status for every row and writes the addresses into the build table too, so a
   rebuild keeps them.
4. Type them into the screen (DIAScreen set up as for the build: maximised, 50 %, top-left, hands off):

   ```
   python C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\set_addresses.py svg_out/<screen>/<screen>_addresses.csv --variables GVL_INPUTS.CSV GVL_OUTPUTS.CSV --zoom 50 --link EtherLink1_1
   ```

   `--link` is the PLC link's name as DIAScreen's Project > Communication shows it (DIAScreen refuses an
   address on a link the project doesn't have). Placeholders need no link.
   It clicks each element, checks it's the right one (its name, type and position), types the address,
   and reads it back. Only rows whose address isn't in the screen yet are typed, so a rerun after a change
   is quick. The CSV is saved after every element; after a stop, just run it again.

A screen built before this feature has no element names in the CSV yet: run once with `--find --zoom 50`
first. It only clicks each element and records its name.

**Without the mouse (since 2026-12-06).** Save the project in DIAScreen, then let DIAScreenAuto's `dpa_cli.py`
write the addresses straight into the project file. It uses the same CSV and makes a new file, so the
original stays as it was:

```
python C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\dpa_cli.py set-addresses Project.dpa Project_tags.dpa svg_out/<screen>/<screen>_addresses.csv --screen <n> --variables GVL_INPUTS.CSV GVL_OUTPUTS.CSV --link EtherLink1_1
```

`--screen` is the screen's number in the project. Each element is found by the address it has now (its
placeholder, or the address it was last given), so no `--find` is needed. The CSV and the build table are
updated as above. Open `Project_tags.dpa` in DIAScreen and compile it before using it. A Numeric Display
whose variable needs a Data Type other than Word / Unsigned (INT, DINT, REAL…) gets the Status "set its
Data Type by hand". Set that in its Detail.. dialog, or run the mouse version for that screen. More:
`DIAScreenAuto\DPA_TOOLS_GUIDE.md`.

| CSV column | Meaning |
|---|---|
| Row | the build table's row (Excel row number) |
| Element | DIAScreen's name for it, e.g. `Momentary_002` |
| What | the text on it or the label next to it, to help you find the row |
| Uses / Kind | which address rows it gets (Write, Read, Write+Read, `-` for none) and bit or word |
| Placeholder | its internal address until it has a variable |
| Variable | **yours**: the DIADesigner variable name (any case) |
| Address | the address used: from the variable, or typed by you |
| From | the variable Address came from (so clearing the Variable brings the placeholder back) |
| In screen | the address last typed into DIAScreen and read back |
| Status | `set`, `to set`, `-`, or the problem below |

**Problems** are listed by `--check` and never typed:

| Status | Fix |
|---|---|
| `… is not in the variables files` | check the spelling, or add the export that holds it |
| `no address in DIADesigner` | give the variable a fixed address in DIADesigner (with a blank address DIADesigner picks one at compile time, so the HMI has nothing to point at) |
| `… is a PLC input: an HMI button can't write it` | a button can't drive an `X` input. In DIADesigner, give the HMI its own M bit (e.g. move the input to `M2000`, as in Direct Drop) and use that |
| `… is a INT (word) but this … needs a bit` (or the other way) | pick a BOOL for buttons and lamps, a number type for displays and the slider |
| `IEC address …` | `%IX`/`%QX` bits are converted to `X`/`Y`; give other IEC addresses in Delta form (M, D …) |
| `… in A.CSV, … in B.CSV` | the same variable has two addresses in two exports: export again |
| `not found on the screen` / `element changed` | the element was moved or redrawn: run `--find` again |

## Tests

```
python -m pytest -q
```
