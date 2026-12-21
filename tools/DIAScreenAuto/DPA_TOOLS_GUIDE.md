# Guide: changing DIAScreen projects without the mouse (`dpa_cli.py`)

`dpa_cli.py` reads and edits a DIAScreen project file (`.dpa`) directly. It checks addresses, swaps
addresses, binds a new screen's PLC tags and copies screens in seconds, with no mouse, no zoom and no
dialogs. It is the no-mouse part of the screen-making toolchain (StitchtoDIA -> `build_screen.py` ->
this). The overall workflow is in `StitchHMIdesign\HMI-PROJECT-GUIDE.md` §6–7. It runs on any PC with Python; DIAScreen is
only needed at the end to open and compile the result.

Tested on DIAScreen 1.9.0.13 with the Malelane NewHMI2 project (2026-12-06): files written by the tool open
without a warning and compile with the same result as the original.

## The safe way to work (always)

1. **Never edit the real project.** The tool refuses to write over its input; give it a new output file.
   Keep the original as your backup.
2. **Check before and after** with `check` (and `compare` when you copied screens).
3. **Open the new file in DIAScreen** and compile (Project > Compile, Ctrl+F7). Expect the same error and warning
   count as before.
4. Only then copy it over the real project (or rename it).

**DIAScreen crash to avoid:** DIAScreen 1.9 can crash when you compile one project and then open another. Close
DIAScreen and start it again for each project. Nothing is lost: the files are already on disk.

## Setup

Python 3.11 and the files in `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto` (`dpa_cli.py` + `dpa_file.py`). Run from
any folder:

```
python C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\dpa_cli.py <command> ...
```

The examples below shorten that to `dpa_cli.py`. Addresses are written without the link: `M400`, `X0.0`, `D41`,
`Y1.0`. The tool keeps each element's own link and station (`{EtherLink2_1}1@`).

## 1. See what is in a project: `list`

```
dpa_cli.py list NewHMI2.dpa                 all screens
dpa_cli.py list NewHMI2.dpa --screen 6      one screen
```

Each element shows its id (`#7`), type, position, size, description and addresses, e.g.

```
Screen 6  Incline Elevator  (22 elements)
  #7   State Graphic  at 33,234 18x18  State Graphic_008  ReadVar=Y0.11
  #18  Momentary      at 505,160 266x170 State Graphic_019  WriteVar=M220
  #19  Goto Screen    at 805,121 219x40  ...   -> 1 Home
```

The id (`#18`) is what `copy-screen --delete` and `--set` use. Ids are per screen.

## 2. Check the HMI against the PLC: `check`

```
dpa_cli.py check NewHMI2.dpa "C:\...\Template\Conveyor_Ishida_BagMaker" -o check.md
```

It reads every CSV in the PLC folder that has an Address column (GVL_ALL, or INPUTS/OUTPUTS/GVL_HMI in older projects, and locals) and reports:

| Finding | Meaning |
|---|---|
| **UNKNOWN** | The HMI uses an address no PLC tag has (wrong address, old address, or a sim-only bit like M400) |
| **WRITE-NON-HMI** | The HMI writes a tag that isn't an `hmi_` tag (e.g. an output Y or an input X) |
| **WRITE-LAMP** | The HMI writes a tag whose comment says "(lamp)" |
| **READ!=WRITE** | A Numeric Entry shows one register and writes another |
| **GOTO** | A Goto button points to a screen number with a different name |
| hmi_ tags with no element | PLC tags meant for the HMI that no screen uses (may be on purpose) |

The report also lists every address on every screen with its PLC tag. Exit code 1 means problems were found.
Point it at the **live** PLC folder, not the sim build (sim inputs use M4xx and would all show as UNKNOWN).

## 3. Swap addresses: `replace`

```
dpa_cli.py replace IN.dpa OUT.dpa OLD=NEW [OLD=NEW ...] [filters] [--dry-run]
```

Filters (all optional, combine as needed):

| Filter | Example | Only changes |
|---|---|---|
| `--screens` | `--screens 6-13,15-19` | those screens |
| `--key` | `--key ReadVar` | read addresses (`WriteVar` = write addresses) |
| `--type` | `--type 7/1` | one element type: `7/1` State Graphic, `1/3` Momentary, `6/1` Numeric Entry, `1/10` Goto Screen |
| `--at` | `--at 830,550` | the element at that X,Y |

Always try `--dry-run` first: it prints every change and writes nothing.

**Example: the two NewHMI2 fixes of 2026-12-06** (step 1 makes a temporary file, step 2 the result):

```
dpa_cli.py replace NewHMI2.dpa step1.dpa D2=D41 D3=D42 D12=D43 D10=D44 D11=D45 D14=D46 --key ReadVar --type 6/1 --screens 2-3
dpa_cli.py replace step1.dpa NewHMI2_fixed.dpa M400=X0.0 --key ReadVar --type 7/1 --screens 6-19
```

**Example: make a simulator copy of the HMI** (live X inputs -> the sim M bits, from `Sim_IO\INPUTS_SIM.CSV`):

```
dpa_cli.py replace NewHMI2.dpa NewHMI2_SIM.dpa X0.0=M400 X0.12=M412 X0.13=M413 ... --key ReadVar
```

## 4. Make a new screen from an existing one: `copy-screen`

```
dpa_cli.py copy-screen IN.dpa OUT.dpa --from 6 --to 15 --name "Checkweigher Feed"
    --replace Y0.11=Y1.0 X0.12=X0.13 M230=M246 M220=M229
    [--delete 9,18] [--set 1:X=443] [--dry-run]
```

| Option | What it does |
|---|---|
| `--from` / `--to` | source screen number / new screen number (must be free) |
| `--name` | the new screen's name |
| `--replace` | address swaps on the new screen only |
| `--delete` | element ids (from `list`) to leave out, e.g. a jog button the device doesn't have |
| `--set ID:KEY=VALUE` | set one value on one element, e.g. `1:X=443` moves element #1; X/Y also move its pictures |

For several screens, chain the commands (each output is the next input), e.g. the five Update 12 screens:

```
dpa_cli.py copy-screen pre.dpa a.dpa --from 6 --to 15 --name "Checkweigher Feed" --replace Y0.11=Y1.0 X0.12=X0.13 M230=M246 M220=M229 --set 1:X=443
dpa_cli.py copy-screen a.dpa b.dpa --from 6 --to 16 --name "Line 3 S-Curve" --replace Y0.11=Y1.1 X0.12=X0.14 M230=M247 M220=M217 --set 1:X=400
dpa_cli.py copy-screen b.dpa c.dpa --from 6 --to 17 --name "Singulator" --replace Y0.11=Y0.2 X0.12=M219 M220=M218 --delete 9 --set 1:X=359
dpa_cli.py copy-screen c.dpa d.dpa --from 6 --to 18 --name "Checkweigher" --replace Y0.11=Y2.9 X0.12=X1.13 M230=M248 --delete 18 --set 1:X=396
dpa_cli.py copy-screen d.dpa out.dpa --from 6 --to 19 --name "Vacuum Sealer" --replace Y0.11=M219 X0.12=X1.11 M230=M249 --delete 18 --set 1:X=401
```

This took about 5 seconds; by mouse it took about 5 minutes per screen. The result matched the mouse-built screens
key for key.

**The one thing it can't do: new pictures.** Pictures are stored in an encoded block of the file, so a copied
screen keeps the source screen's pictures, **including its background**. Change the background afterwards in
DIAScreen with `set_pictures.py` (about 25 s per screen) or by hand. Copy screens inside one project only.

Goto buttons on other screens (e.g. Home markers that should open the new screen) are not added; add them in
DIAScreen, or copy an existing Goto button by mouse.

## 5. Compare two projects: `compare`

```
dpa_cli.py compare A.dpa B.dpa [--screens 15-19]
```

Compares screens with the same number, element by element (matched by type, position and size). It ignores
element ids and picture references (DIAScreen renumbers those on every save). Use it to check a script-built
screen against a hand-built one, or to see what changed between two versions. Exit code 1 means differences.

## 6. Bind a new screen's PLC tags: `set-addresses`

The file version of `set_addresses.py`, for screens built with StitchtoDIA + `build_screen.py`. Those
elements start with placeholder addresses (`$1000.0`, `$2000`…). This command writes the real addresses from
the same `<screen>_addresses.csv`, with no mouse.

```
dpa_cli.py set-addresses Project.dpa Project_tags.dpa svg_out/home/home_addresses.csv --screen 1
    --variables GVL_ALL.csv --link EtherLink2_1 [--dry-run]
```

| Option | What it does |
|---|---|
| `--screen` | the screen's number in the project (the CSV belongs to one screen) |
| `--variables` | DIADesigner variable exports, for rows whose **Variable** column is filled in |
| `--link` | the PLC link's name as Project > Communication shows it; needed for every PLC address |
| `--station` | station number (default 1) |

- **How it finds each element:** by the address the element has now: its "In screen" value, else its
  Placeholder. A rerun after you change a Variable just moves that element to the new tag. An element
  someone changed by hand in DIAScreen is reported as "not found"; fix that row by hand.
- **What it writes:** the new project file, plus the CSV (Address, In screen, Status, Element) and the build
  table's Write/Read Address columns, as `set_addresses.py --check` does. With nothing to change it writes no
  `.dpa`.
- **Problem rows are never written:** unknown variable, bit/word mismatch, a button writing an X input. They
  show as `!` lines. Exit code 1 means some rows weren't set.
- **Left to DIAScreen:** a Numeric Display whose variable needs a Data Type other than Word / Unsigned
  (INT, DINT, REAL…). The row's Status says "set its Data Type by hand"; set it in the Detail.. dialog.

## 7. Bind elements to DIADesigner tags by name: `bind-tags`

```
dpa_cli.py bind-tags Project.dpa Project_tags.dpa --tags <DIADesigner project folder or DiaTag\<id>.xml> [--screens 1-19] [--dry-run]
dpa_cli.py bind-tags Project_tags.dpa Project_back.dpa --tags <same> --to-address
```

Every element address that exactly one DIA Tag has becomes `DIA_TAG@{EtherLink2_1}1.<table>.<tag>` (tested
2026-12-07: 386 elements bound, DIAScreen compiled 0 errors, lamps and buttons worked in the emulator). Addresses
with no tag or several tags are listed and left alone. `--to-address` turns names back into addresses. `list`
shows bound elements as `ReadVar=tag:<name>`, and `check` looks those names up in the CSVs. DIADesigner writes
the tag file when it **compiles**, so compile there first.

It never replaces an existing output file (add `--force` if you mean to). It prints a WARNING when the
.dpa has no DIA Tag source yet (DIATagResource=0: add the project under All tags > DIA Tag in DIAScreen
first), reads a different tag file than `--tags`, or links DIA Tags through another PLC link.

**Same HMI, another PLC project** (new version, or the simulator build with the inputs on M400+): don't rebind.
`python C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\SimTestKit\dpa_point_tags.py Bound.dpa New.dpa <DIADesigner project folder>`
swaps the embedded tag file and its path/name; DIAScreen resolves the names against it at Compile All. Then
`check` New.dpa against that project's CSV. Testing on the emulator: `SimTestKit\SIM_TEST_GUIDE.md` §4.

## 8. Pictures and security level (2026-12-17)

```
python dpa_cli.py pictures       project.dpa
python dpa_cli.py set-picture    in.dpa out.dpa --screen 10 --element 22 --state 1 --png pic.png [--transparent]
python dpa_cli.py prune-pictures in.dpa out.dpa
python dpa_cli.py set-level      in.dpa out.dpa --screen 1 --elements 41,42 --level 3
```

- `pictures` lists every stored picture (offset, size, PNG-type `dib WxH` or `svg`) and how many states use it.
- `set-picture` adds a PNG and shows it in one state of one element (State Graphic, lamp, button). `--transparent`
  makes pure black see-through. The picture bank name is taken from the project (DIAScreen renames banks on save
  anyway). Pictures no element uses are dropped afterwards.
- `prune-pictures` only drops unused pictures (they make the file bigger).
- `set-level` = Properties > Others > **User Security Level** (0-9). Accounts and passwords are stored encrypted:
  set those in DIAScreen (Project tree > Security setting; the Level drop-down picks which level's account list
  you edit). The default highest security password is 12345678: change it before site.
- DIAScreen shows a script-added picture under its own name (e.g. `Private/Silo_HMI00020`), not `--name`.
- Proven on Atlantis `Silo19_stitch.dpa` (pipe paths, mode pills; and 2026-12-17 20:26 a copy made by
  `set-picture` + `set-level`: opened clean, RUN showed User Security Level 3, the picture showed): DIAScreen opens the result, and PNG pictures
  are stored byte for byte as DIAScreen stores them. Code: `dpa_pictures.py`.

## DIAScreen window layout (no mouse)

With DIAScreen **closed**, from a real terminal (Claude's own shell sees a private copy of the registry):

```
powershell -ExecutionPolicy Bypass -File reset_layout.ps1            # = View > Window > Reset Window Layout
powershell -ExecutionPolicy Bypass -File set_panes.ps1 -Off Project,Property   # or -On ...
```

The layout lives in `HKCU\Software\Delta Industrial Automation\HMI\DIAScreen 1.9.0.13\DOPSoft\Settings` (the
reset script backs it up to `layout_backup_<time>.reg`, then deletes it) and the pane switches in
`C:\ProgramData\Delta Industrial Automation\DIAStudio\DIAScreen 1.9\DOPSoft.ini`. DIAScreen reads the ini on start
and writes it on exit, so never edit it while DIAScreen runs. Tested 2026-12-17 (panes hidden offline, then reset).

## Editor zoom (mouse)

DIAScreen's status-bar zoom buttons react late and queue clicks, so the zoom jumps (seen 2026-12-17: 20 -> 300 %).
`pictures.reset_zoom(b, zoom)` (used by `--zoom` in build_screen / set_addresses / set_pictures and by
`hmi_add_element.py ds-open`) drags the slider knob instead, then measures the zoom from the page edge and corrects:
~4 s, any zoom up to ~75 % is checked. Above that the page edge is off screen, so the zoom is set by calibration
(~3.2 % per px, 55 % at x 1232) and not checked. Needs DIAScreen maximised on 1366x768.

## Things DIAScreen does on its own

- **Saving rewrites some values every time**, even with no change: `MeMeCode`, the project GUID, group ids,
  picture bank names and numbers. `compare` ignores these, so don't worry when a file looks different after a save.
- **A save makes a backup** next to the project: `<name><date>_<time>.dpa.bak` (the previous version).
- Compile starts with "Save all data", so compiling can save the project.

## If something goes wrong

| Problem | What to do |
|---|---|
| DIAScreen won't open the new file or shows a warning | Keep the original; note the message and send it with the command you ran |
| Compile shows new errors | Run `check` and `compare` against the original to see what changed |
| `screen N already exists` | Pick a free `--to` number (see `list`) |
| `element ids [...] are not on screen` | Look the ids up with `list --screen N` |
| `refusing to overwrite the input` | Give a different output file name |

## For whoever maintains the tool

- Code: `dpa_cli.py` (commands) on top of `dpa_file.py` (file format: thumbnail + gzip + XOR 0x64, CRLF text,
  UTF-16 texts after `w...Len=N` lines). Format notes: `dpa_file.py` docstring, `DPA_FILE_TESTS_RESULTS.md`.
- Tests: `python -m pytest tests/test_dpa_cli.py tests/test_dpa_pictures.py` (fixture `tests/fixtures/elementlist.dpa`).
- A screen is `[Screen]` + `[AuxKeyElement]` + `[Element]`/`[State]` blocks; new screens go before the first other
  section after the last screen. Section headers can share a CRLF (an empty `[AuxKeyElement]` directly before
  `[Screen]`): match headers with a lookahead, not `\r\n[...]\r\n`.
- `[Picture]` blob: decoded for PNG (raw DIB) records, see `dpa_pictures.py`. Still open: writing the encoded
  `imgSvg` records (SVG backgrounds still go in with `set_pictures.py` / the mouse).
