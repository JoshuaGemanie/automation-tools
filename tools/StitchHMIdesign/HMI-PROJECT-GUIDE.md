# Malelane Packer HMI: project guide for coding agents

Read this before you write PLC code that the HMI uses, or before you change the HMI pages.

## 1. What this project is

This is the touch-screen HMI for the **Malelane packing line**, a Delta DOP-300 panel (10", 1024 × 600).

The PLC is a Delta AS series, programmed in DIADesigner. The PLC code (Bag Maker program, 4-head / 4 Station
block, Ishida weigher and so on) lives in other folders. This folder only holds the screen design.

The screens are made in three steps:

1. **Design in HTML.** Each screen is one `code.html` page in the "Industrial Precision" style. A headless
   browser renders it to a `screen.png` mock-up, and the user approves the mock-up.
2. **Convert.** `StitchtoDIA` turns the page into a background SVG, element pictures and a build table.
3. **Build in DIAScreen.** `DIAScreenAuto` drives the DIAScreen editor with the mouse and keyboard. It
   places every button and lamp and types in its properties. A second script, `set_addresses.py`, later
   binds the real PLC tags.

**Where things stand:** the user is still approving the HTML mock-ups (`sample_*` folders). Nothing from
the Malelane mock-ups has been built in DIAScreen yet. The earlier 16-screen DIAScreen build in `hmi/` used
the old "Line 2" layout and is now out of date. The bag maker test HMI (`bagmaker_test_v1`, 19 screens,
`Malelane\HMI\NewHMI2.dpa`) is built and running.

**Since 2026-12-06 step 3 has a no-mouse helper:** `DIAScreenAuto\dpa_cli.py` edits the saved `.dpa` file
directly. It binds addresses, copies screens and checks addresses with no mouse, in seconds. Steps that
only change addresses or copy a screen should use it (§6, §7). The mouse is still needed for drawing new
elements and for pictures.

## 2. Folders

| Path | What it is |
|---|---|
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchHMIdesign\STYLE-GUIDE.md` | The look: colours, fonts, sizes, components, element-id rules. **Follow it for every page.** |
| `StitchHMIdesign\sample_home_v4\` | **Current home page** (line picture, markers 1–15, stations legend, line selector). `code_image_only.html` = the version without the legend. |
| `StitchHMIdesign\sample_manual_v3\` | Current manual-control pages. `gen.py` writes them all: `conveyor\` (the template page, device 4), `4station\`, and one page per conveyor in `devices\<nn>_<key>\` from its `DEVICES` list. `overview.png` = all pages on one sheet. |
| `StitchHMIdesign\render.py` | Renders pages to `screen.png` (4 at a time) and makes an overview sheet. Tests: `StitchHMIdesign\tests\`. |
| `StitchHMIdesign\editor\` | **Screen editor** (browser, `Start Screen Editor.bat`). The user moves markers, changes text and borders, and adds rectangles. Edits live in `<page>/edits.json` plus a script layer in `code.html`; `edits_layer.py apply` puts them back after a `gen.py` rewrite. Generate = screen.png, background SVG, moved-element list and a `.dpa` copy with the moved elements. Read its `README.md` before changing a page that has an `edits.json`. |
| `StitchHMIdesign\sample_home_v3\` | Older home page (previous line picture). Reference only. |
| `StitchHMIdesign\hmi\` | Old 16-screen "Line 2" pipeline: `gen.py` (HTML), `prep.py` (addresses + one shared picture bank), `build_all.sh` (DIAScreen build). Reuse the method, not the content. |
| `StitchHMIdesign\bagmaker_test_v1\` | Bag maker test HMI, built in DIAScreen and tested on the AS200 simulator. `build\build.py` is the proven way to fit several screens in one bank (§7). Its look: `STYLE-GUIDE_BAGMAKER.md`. |
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA\` | Converter: `stitch2svg.py` (HTML → SVG), `stitch2table.py` (→ element pictures + build table + `_addresses.csv`). Read its `README.md`. |
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\` | DIAScreen automation: `import_pictures.py`, `build_screen.py`, `set_addresses.py`. Speed tools: `shared_bank.py`, `copy_screen.py`, `pace.py` (§7). Tests in `tests\`. |
| `DIAScreenAuto\dpa_cli.py` + `DPA_TOOLS_GUIDE.md` | **No mouse:** edits the saved project file (`.dpa`) directly. Binds addresses, copies screens, swaps addresses and checks the HMI against the PLC CSVs (§6, §7). Use it before any mouse step that only changes addresses or copies a screen. |
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\projects\4head\new\program\4head\hmi\4station_status\` | 4 Station status page made with the 4-head function block (state numbers, timers, handshake). |
| `C:\Users\DELL\TechnoServe\Technoserve EEE-Atlantis - Documents\Atlantis\Projects\Malelane\VARIABLES\` | `GVL_IO.csv` (PLC I/O list) and `HMI STATIONS AND CONVEYORS.txt` (the user's device list). |

## 3. The screens

All pages share a 48 px header, an AUTO | MANUAL | WASH mode selector, and a 220 px nav on the right
(Home / Overview, Recipes, Alarms, and an E-stop **lamp**). The E-stop is never a touch button.

### Home (`sample_home_v4`)

- The line picture has numbered markers. Tapping a marker, or its row in the legend, opens that device's
  manual-control page.
- A **line selector** sits under the picture: BAG MAKER | VACUUM SEALER.

| # | Device | Drive / signals |
|---|---|---|
| 1 | Incline elevator | VSD2 |
| 2 | Reject conveyor | VSD3 |
| 3 | Line selector | 2 flaps: BMSelectFlap Y2.4/Y2.5, Line3 (now Vacuum Sealer) SelectFlap Y2.6/Y2.7 |
| 4 | 4-station conveyor | VSD4 |
| 5 | 4 station (key, red) | 6 gates, chute light curtains X1.7–X1.10 |
| 6 | Bag maker infeed | VSD5 |
| 7 | Bag maker (key, red) | BM signals in X1.3/X1.4, out Y2.2/Y2.3 |
| 8 | Bagger outfeed | VSD6 |
| 9 | S-curve | VSD7 (shared with 10) |
| 10 | Main transfer | VSD7 |
| 12 | End curve / discharge | VSD8 |
| 13 | Singulator | Y0.0 start |
| 14 | X-ray | not yet in `GVL_IO.csv` |
| 15 | X-ray outfeed | not yet in `GVL_IO.csv` (the PLC chat planned VSD9) |

There is no number 11. Keep the numbering: the user based it on the old home page.

### Conveyor manual pages (`sample_manual_v3\conveyor` and `devices\`)

The same layout serves every conveyor. It has a name, a RUNNING chip, a **Run command** lamp, a
**Drive running / healthy** lamp, and large **START** / **STOP** buttons.

All conveyor pages come from the `DEVICES` list in `sample_manual_v3\gen.py`. Each row holds the marker
number, the id key, the title, the drive line and an optional note. To add a conveyor, add a row and rerun
`gen.py`. The ids follow the key, which is the same key as the home page's `lamp-<key>` / `nav-dev-<key>`:
`btn-<key>-start`, `btn-<key>-stop`, `lamp-<key>-run`, `lamp-<key>-status`, `ind-<key>-state`, `lamp-<key>`.

Pages now in the list:

| Devices | Page notes |
|---|---|
| 1, 2, 4, 6, 8, 12 | Standard layout |
| 9 and 10 | Share VSD7. Each page notes that both start and stop together. |
| 13 Singulator | No VSD, so no drive-health lamp |
| 15 X-Ray Outfeed | VSD9 is still only planned |

There are no pages yet for the selector (3), bag maker (7) or X-ray (14).

### 4 Station manual page (`sample_manual_v3\4station`)

- **Left:** the direct-drop drawing. Each gate has a lamp that is on when the gate is open. Top, Middle A
  and Middle B each have a FULL lamp. ST1–ST4 each have a CLEAR lamp (that station's chute light curtain).
- **Right:** OPEN / CLOSE for Top gate A, Top gate B and Gates ST1, ST3, ST2, ST4, plus **CLOSE ALL**.
- **Unconfirmed mapping** of gates to GVL_IO pistons:

  | Gate | Piston |
  |---|---|
  | Top A | Drop left flap Y1.3/Y1.4 |
  | Top B | Drop right flap Y1.13/Y1.14 |
  | ST1 / ST3 | Left flap back / front |
  | ST2 / ST4 | Right flap back / front |

## 4. The user's rules for HMI pages

- **No I/O addresses on screen** (no "X0.0", "Y1.3"). Live I/O will go on a separate I/O page later.
- **No interlock panels and no JOG** on the manual pages.
- Manual buttons only act in **MANUAL** mode. Enforce this in the PLC, not just on the screen.
- Nav holds only Home / Overview, Recipes and Alarms. There are no Trends, Settings or Manual Control
  pages: a device's manual page opens by tapping it on Home.
- Every page must fit 1024 × 600 with no scrolling. Keep it flat, with no shadows or gradients (see
  STYLE-GUIDE §6).
- The user approves a `screen.png` mock-up before anything is built in DIAScreen.

## 5. Element ids: the contract between HMI and PLC

The converter reads each element's `id`, so ids have to follow these rules (STYLE-GUIDE §7):

| id prefix | Becomes in DIAScreen | PLC side |
|---|---|---|
| `btn-…` | Momentary button | one BOOL the PLC reads (e.g. `btn-4st-conv-start`) |
| `nav-…` | Goto Screen button | none (screen change only) |
| `lamp-…` | 2-state State Graphic, round, 12 px or larger | one BOOL the PLC writes |
| `ind-…` | indicator / status chip | a BOOL or a state word |
| `val-…` | numeric display / entry | a WORD (D register) |

- Write ids in kebab-case. Never put "inc" inside an id: the converter misreads it.
- The **same id on two screens means the same address**.
- At build time every element first gets an internal address: words `$1, $2…`, bits `$100.0, $100.1…`
  (see `hmi/prep.py`).
- The real PLC tags are bound afterwards with `set_addresses.py`. It matches each row of
  `<screen>_addresses.csv` against a **DIADesigner variable export** (CSV: Class, Identifiers, Address, Type…).

**What this means when you write PLC code:**

- Put every HMI tag in the one global table: **`GVL_ALL.csv`**, imported into DIADesigner's `Default_Tag_Table`
  (since 2026-12-07; it was `GVL_HMI.csv` before), named `hmi_…` (e.g. `hmi_xSelVacuumSealer`). Never declare
  HMI tags in a program's local table. One table lets DIAScreen bind elements by DIA Tag name (`dpa_cli.py bind-tags`).
- One HMI element = one tag. Buttons are momentary BOOLs, so the PLC must not expect them to latch.
- When you add a device or a button, tell the user which id on which page it belongs to, so the page and
  the tag stay in step.
- Name each conveyor's tags with one fixed part per conveyor (e.g. `hmi_xConv4Start`, `hmi_xConv4Run`).
  Then `copy_screen.py --replace Conv4=Elevator` can re-point a copied page (§7).

## 6. How to use the pipeline

Make or change a page, then render it:

```sh
cd C:/Users/DELL/OneDrive - TechnoServe/Desktop/code/tools/StitchHMIdesign
python sample_manual_v3/gen.py                                            # writes every manual page
python render.py sample_manual_v3 --sheet sample_manual_v3/overview.png  # all pages + one overview sheet
python render.py sample_home_v4                                           # or one folder / one code.html
```

`render.py` handles the Edge pitfalls itself:

- It uses Edge, because Chrome isn't installed.
- It passes `--virtual-time-budget=8000`. Without it the fonts and icons don't load.
- It renders into a temp folder, because Edge can't write inside `StitchHMIdesign`, and then copies the
  image over.
- If `screen.png` is open (locked), it writes `screen_new.png` and says so.

Show the user the overview sheet so they can approve all the pages in one round.

Convert and build in DIAScreen (only after the user approves the mock-up). §7 gives the faster way:

```sh
cd C:/Users/DELL/OneDrive - TechnoServe/Desktop/code/tools/StitchtoDIA
python stitch2svg.py <page folder or code.html> -o svg_out      # check svg_out/check/*_compare.png
python stitch2table.py svg_out/<screen>                          # table + pictures + _addresses.csv
cd ../DIAScreenAuto
python import_pictures.py --bank <Bank> --list svg_out/<screen>/<screen>_pictures.txt ...
python build_screen.py <screen>_table.xlsx --zoom 50 --project <Project> --screen <n> \
       --bank <Bank> --import-list <list> --background <screen>.svg
python set_addresses.py <screen>_addresses.csv --variables GVL_IO.csv GVL_HMI.csv --check   # report only
```

**Then, without the mouse** (the user saves the project and closes DIAScreen, or you work on a copy). The
`.dpa` tool reads and writes the saved project file, so these steps take seconds:

```sh
cd C:/Users/DELL/OneDrive - TechnoServe/Desktop/code/tools/DIAScreenAuto
# bind the real PLC tags (replaces the mouse run of set_addresses.py; same _addresses.csv)
python dpa_cli.py set-addresses <Project>.dpa <Project>_tags.dpa <screen>_addresses.csv --screen <n> \
       --variables GVL_IO.csv GVL_HMI.csv --link <link>
# check every address on every screen against the PLC folder's CSVs
python dpa_cli.py check <Project>_tags.dpa <PLC folder> -o check.md
```

- It finds each element by the address it has now (the placeholder, or the last address it was given), so
  a rerun after a tag change works. It never writes over its input. Open the new file in DIAScreen and
  compile before using it.
- **One thing it leaves to the mouse:** a Numeric Display whose variable needs a Data Type other than
  Word / Unsigned (INT, DINT, REAL…). Its Status says "set its Data Type by hand"; set that in the Detail..
  dialog, or run the mouse `set_addresses.py` for that screen.
- `check` flags addresses no PLC tag has, writes to non-`hmi_` tags, entries that read one register and
  write another, and `hmi_` tags no screen uses. On 2026-12-06 it found 2 bugs in NewHMI2 (stale preset
  read addresses and the sim E-stop bit M400 on 13 screens); both are fixed in
  `code\projects\HMI_dpa_work\NewHMI2_fixed.dpa`.
- Full guide: `DIAScreenAuto\DPA_TOOLS_GUIDE.md`.

DIAScreen rules:

- **Ask the user before any step that moves the mouse or takes the keyboard.** The DIAScreen scripts take
  over the PC.
- **Confirm before compiling in DIAScreen.** Compiling saves the project.
- Use 50 % zoom and an empty screen.
- A picture bank holds 20 pictures at most. Keep import lists sorted.
- Run `set_addresses.py --check` first, then without `--check`.
- Run long builds with `python -u` and send the output to a log, so a stopped run still leaves its log.
- Tests:
  - `python -m pytest tests` in `DIAScreenAuto`: 138 passed on 2026-12-06.
  - `python -m pytest tests` in `StitchHMIdesign`: 6 passed.

## 7. Building faster

A full `build_screen.py` run took about 20 min per screen (bag maker test build, 2026-12-05). Use these
methods, biggest saving first.

**0. Copy screens in the file (no mouse, about 1 s per screen).** Build one screen of a layout, bind its
tags, save, then make the others with `dpa_cli.py copy-screen`. Each command makes one new screen, with a
new number and name, its own addresses, and elements left out or moved. Chain the commands for several
screens:

```sh
cd C:/Users/DELL/OneDrive - TechnoServe/Desktop/code/tools/DIAScreenAuto
python dpa_cli.py list <Project>.dpa --screen 6          # element ids (#n) for --delete / --set
python dpa_cli.py copy-screen <Project>.dpa a.dpa --from 6 --to 15 --name "Checkweigher Feed" \
       --replace Y0.11=Y1.0 X0.12=X0.13 M230=M246 M220=M229 --set 1:X=443
python dpa_cli.py copy-screen a.dpa b.dpa --from 6 --to 17 --name "Singulator" \
       --replace Y0.11=Y0.2 X0.12=M219 M220=M218 --delete 9 --set 1:X=359
python dpa_cli.py check b.dpa <PLC folder> -o check.md
```

- **Tested 2026-12-06:** bag maker screens 15–19 were rebuilt this way from the pre-Update-12 project in
  about 5 s. They matched the mouse-built screens key for key (`dpa_cli.py compare`), and the project
  compiled.
- **Its one limit is pictures.** The copy keeps the source screen's background, because new pictures can't be
  added to the file yet. Swap each background afterwards with `set_pictures.py` (step 4 below, about 25 s
  per screen; ask first, it uses the mouse). Home's Goto buttons to the new screens are also not added.
- Copy inside one project only. Open the result in DIAScreen and compile before you use it.
- Restart DIAScreen between projects: DIAScreen 1.9 can crash when it compiles one project and then opens
  another.

**1. Build one screen, copy it to the rest (mouse).** Use this when the file method can't be used, e.g.
when the project is open with unsaved work. All the conveyor pages share one layout. Build the first one
with `build_screen.py`, then give it its real tags with `set_addresses.py`. Then, for each other conveyor
(ask the user first, because this uses the mouse):

1. **Copy:** on the built screen, click the grey area beside the page, then press Ctrl+A and Ctrl+C.
2. **Paste:** create the new screen (Project tree: right-click **Screen** > **New Screen** > OK) and check
   it opens at 50 %. Click the grey area beside the page, then press Ctrl+V. The elements land at the same
   X/Y, and the background stays at the back.
3. **Re-point the tags.** Make the copy's address files and set them. `set_addresses.py` has no `--screen`
   option, so it works on whichever screen is open: make sure the copy is open.

   ```sh
   cd C:/Users/DELL/OneDrive - TechnoServe/Desktop/code/tools/DIAScreenAuto
   python copy_screen.py <dir>/conveyor_addresses.csv --to elevator --replace Conv4=Elevator
   python set_addresses.py <dir>/elevator_addresses.csv --variables GVL_IO.csv GVL_HMI.csv --check
   python set_addresses.py <dir>/elevator_addresses.csv --variables GVL_IO.csv GVL_HMI.csv --zoom 50 --link <link>
   ```

4. **New background.** The background still shows the template's title, so import the copy's background
   under a new file name. Then:

   ```sh
   python set_pictures.py --box 0 0 1024 600 --bank <Bank> --import-list <list> --files <new_bg>.svg --zoom 50
   ```

   This selects the background by clicking the page centre (512, 300), so no element may sit there.

How `copy_screen.py` treats each row:

- **Renamed variables** get a new address. The pasted elements get new names (e.g. `Momentary_002`
  instead of `Momentary_001`), so `set_addresses` finds them on the copy by their position.
- **Shared variables** (e.g. the mode buttons) stay as pasted.
- **Safety:** it never overwrites a file, and it stops if a `--replace` matches no variable.

**Tested in DIAScreen on 2026-12-05** (Newtest screen 1 → screen 2, test table in
`DIAScreenAuto\speedtest\`):

| Step | Time |
|---|---|
| Copy and paste the 7 elements | 15 s |
| `set_addresses` for the 4 renamed tags | 69 s |
| Background swap | 25 s |
| **Whole copy** | **about 1.8 min**, against 2.5–3.6 min to build the same screen |

- **Results read back:**
  - Screen 2 got M200, M201, M202 and D200.
  - It kept the shared M10 and both lamp pictures.
  - Screen 1 kept M100, M101, M102, D100 and M10.
- **Bigger screens gain more.** A build costs about 20 s for every element. A copy costs about 15 s per
  tag that changes, and nothing for the rest.
- **One-off cost:** importing the new background (about 90 s). For many copies, import all their
  backgrounds in one run.
- **Before this test:** the user had done this copy by hand for bag maker screens 7–13.

**2. Fewer pictures, fewer banks.** Raw `stitch2table` screens need more than 20 pictures each, because
every button has a normal and a pressed picture. `shared_bank.py` keeps each identical picture once
(compared by content) and packs whole screens into banks of 20 or fewer:

```sh
python shared_bank.py svg_out/*/*_pictures.txt --bank Line --out banks --invisible-buttons
# then run banks/commands.txt: one import_pictures.py per bank, one build_screen.py per screen
```

- `--invisible-buttons` drops the button pictures and sets those rows to Style Invisible, because the
  background already shows the buttons. This is the method that fitted the bag maker test in one bank.
- On the old 16 `hmi/` screens this gave 36 pictures in 2 banks, instead of 110 pictures.
- If it changes a table, it keeps the old one as `<screen>_table.before_shared_bank.xlsx`.

**3. Faster build options**, for `build_screen.py`, `set_addresses.py` and `import_pictures.py`:

- **Always on:**
  - The scripts find the Properties pane once instead of searching the whole DIAScreen window at every
    step.
  - They go on as soon as a text box or dialog is ready, instead of always waiting the full time.
  - `build_screen` prints the seconds per row and per step (`draw`, `cells`, `pictures`...), with a total
    at the end. Use these numbers to see where time still goes.
- **`--pace 0.5`** halves the fixed waits, where there is nothing to watch for (1 = the tested speed and
  the default; allowed range 0.2–2). Try it on a test screen first. If DIAScreen falls behind, the run stops
  with a message, and `--from` carries on.
- **`--verify none`** (`build_screen` only) skips reading each value and picture back. A value DIAScreen
  refuses still stops the run. Use it only for tables that have already built cleanly.

**Tested in DIAScreen on 2026-12-05** (project Newtest, 7-element table `DIAScreenAuto\speedtest\`, logs
in the same folder):

| Run | Seconds per element | All values correct |
|---|---|---|
| Old code, 5 rows without pictures | about 34 | yes (read back) |
| New code, `--pace 1` | about 20 (23 with pictures) | yes (read back) |
| New code, `--pace 0.5` | about 18 (20 with pictures) | yes (read back) |
| New code, `--pace 0.5 --verify none` | 19 with pictures | yes (checked by hand afterwards) |

- **The always-on changes give the main saving.** `--pace 0.5` and `--verify none` add only about 10 %.
- **Where the time still goes:** drawing (5–8 s per element) and typing the exact X/Y/size (4–8 s). Per
  screen, copying (method 1) still saves the most.
- **Two picker bugs found and fixed** (they hit `build_screen` and `set_pictures` alike):
  - The bank list only lists the names in view, so banks lower in the alphabet weren't found. It now
    scrolls to them.
  - The picker remembers "Private" open, and DIAScreen doesn't report open or closed. When the bank wasn't
    in view, the old code clicked the arrow anyway, which closed "Private" and lost the bank. It now treats
    "Private" as open when banks are listed under it.
- **Known quirk:** with `--verify none`, a lamp is left showing its state-1 picture in the editor. It is
  display only: the lamp's pictures and address are correct.
- **Old code:** kept in `DIAScreenAuto\backup_before_speedup\`.

## 8. Open questions (ask the user, don't guess)

1. Is the gate-to-piston mapping in §3 right?
2. Which signals do the X-ray (14) and X-ray outfeed (15) use?
3. What are the HMI tag names for each manual page's buttons and lamps? They need adding to
   `GVL_ALL.csv`, then binding with `set_addresses.py` (or by name with `bind-tags`).
4. Pages still to design: the selector (3), bag maker (7) and X-ray (14) manual pages, Recipes, Alarms
   (alarm words D800–D802 exist in `Alarms.st`), and the live I/O page.
