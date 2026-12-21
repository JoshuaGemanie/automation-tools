# Add a display or entry to a DIAScreen screen: `hmi_add_element.py`

Written 2026-12-08. Adding D50, D51 and D52 to BM Infeed (screen 2) took 25-35 tool calls each, because the steps
had to be looked up again every time. This script does the same steps in 4-6 commands. Every step below has
already worked on `NewHMI2_Test.dpa`.

The new element is a **copy of an existing element** of the same kind (display → display, entry → entry). The
copy gets a new address (or DIA tag), a new position and the next free id. The screen background, which holds the
label, frame and hint text, comes from StitchHMIdesign's `gen.py`.

## Steps

| # | Step | Mouse? | Command |
|---|---|---|---|
| 0 | **Mock-up first:** show the user a picture of the page with the new control and get a yes. Nothing is changed | no | `hmi_mockup.py` (see "Mock-up first" below) |
| 1 | Edit the page in `StitchHMIdesign\<project>\gen.py`: label, box (`vb(...)` / `setting(...)`), and the row in the DIA tag table | no | by hand (Edit tool) |
| 2 | Regenerate the background, check that no other box moved, render a PNG | no | `background` |
| 3 | Look at the PNG | no | Read the PNG |
| 4 | Import the SVG into a **new** bank, set it as the screen background, Ctrl+S, close DIAScreen | **yes** | `ds-import` |
| 5 | Copy the element in the .dpa file with the new address and position; compare | no | `clone` |
| 6 | Reopen DIAScreen, open the screen, zoom 50 % (slider drag, checked), screenshot | **yes** | `ds-open` |
| 7 | Check every HMI address against the PLC project | no | `check` |

Steps 4 and 6 use the PC (mouse/keyboard): **ask the user first.** Compiling is still done by the user.

## Example: D52 "Drop delay" (Update 16b), BM Infeed

```
cd C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto

python hmi_add_element.py background --page bm_infeed --name bg1208c_02_bm_infeed --show val-ls-drop-delay
#   -> "ok: no existing box moved", "new val-ls-drop-delay: [653, 411.5, 118, 38]", svg + png paths

python hmi_add_element.py ds-import --svg ..\StitchHMIdesign\bagmaker_test_v1\build_bg1207\bg1208c_02_bm_infeed.svg ^
    --bank BG1208K --screen 2 --click 295 485 --dpa C:\Users\DELL\Documents\DIATag_Test\NewHMI2_Test.dpa

python hmi_add_element.py clone --dpa C:\Users\DELL\Documents\DIATag_Test\NewHMI2_Test.dpa ^
    --screen 2 --src 36 --addr D52 --y 412
#   -> "address D50 -> D52 (2 refs)", "#38 at 653,412 90x38", "TOTAL differences: 1"

python hmi_add_element.py ds-open --dpa C:\Users\DELL\Documents\DIATag_Test\NewHMI2_Test.dpa --screen 2 --shot C:\...\ds.png

python hmi_add_element.py check --dpa C:\Users\DELL\Documents\DIATag_Test\NewHMI2_Test.dpa ^
    --plc C:\Users\DELL\Documents\DIATag_Test\BagMachineV13_Real_20261208
#   -> "0 address(es) not in the PLC project"
```

## Mock-up first: `hmi_mockup.py` (added 2026-12-09)

Before step 1, make a picture of the page with the new control on it so the user can say where it goes and how it
looks. The script copies the page's `code.html`, puts an HTML block in front of a piece of text you choose, and
renders it at 1024×600 with headless Edge (no Playwright needed). It changes nothing: not the page, not gen.py, not
the .dpa.

1. Write the new control as a small HTML file. Use the page's own classes (`lc`, `hd`, `lbl mono`, `rr`, `lamp`,
   `btn2`, `tog`) so it matches the style. For a control that already exists on another page, copy its look from
   that page in `gen.py` (e.g. the BM Infeed Empty control: `lamp-cv06-empty` / `btn-cv06-empty`, amber `#F59E0B`).
2. Pick a piece of `code.html` that occurs **exactly once**, for the block to go in front of (the script stops if
   it occurs 0 or 2+ times).
3. Run it and look at the PNG. Keep mock-ups in `StitchHMIdesign\<project>\mockups\`.

```
cd C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto
python hmi_mockup.py --page ..\StitchHMIdesign\bagmaker_test_v1\home_v5 ^
    --block ..\StitchHMIdesign\bagmaker_test_v1\mockups\home_empty_block.html ^
    --before "  <div style=\"flex:1\"></div>" ^
    --out ..\StitchHMIdesign\bagmaker_test_v1\mockups\home_empty.png
#   -> "ok: ...\mockups\home_empty.png"  (and home_empty.html next to it)
```

**Built 2026-12-09 into `C:\Users\DELL\Documents\DIATag_Test\NewHMI2_Test.dpa`** (backup before:
`NewHMI2_Test_before_empty_home_1026.dpa`). Not compiled yet: compile in DIAScreen. What was done:

1. Hint shortened to one line ("No dumps · bags all pockets, ends") so the E-stop box does **not** move (checked:
   `lamp-estop` stays at 832,550). Block in `home_v5\code.html` (backup `code_before_empty.html`) and in
   `sample_home_v5\gen.py` (backup `gen_before_empty.py`) so a rebuild keeps it. The block as built:
   `mockups\home_empty_block_built.html`.
2. `python editor\generate.py bagmaker_test_v1/home_v5 --no-render` → `generated\background.svg`, copied to
   `build_bg1207\bg1209_01_home_v5.svg`. Only the two new ids were added; nothing moved.
3. `ds-import --bank BG1209A --screen 1 --click 700 555` (logo strip = only background) → picture on Home's
   State Graphic #40, saved, closed.
4. `clone --screen 1 --src 4 --addr M216 --x 923 --y 426` → lamp **#76** (copy of the RUNNING lamp).
   `clone --screen 1 --from-screen 2 --src 29 --addr M216 --x 830 --y 446 --w 173 --h 44` → maintained EMPTY
   button **#77** (copy of BM Infeed's button). M216 = `hmi_xCV06_Empty`.
5. `check` vs `BagMachineV13_Real_20261208`: 0 addresses missing. `ds-open`: Home shows the group (zoom came up at
   60 %, not 50 %).

Found on the way: `render.py` (Edge `--headless=new`) fails on every page today ("no image"), so `generate.py`
needs `--no-render`; old-style `msedge --headless --screenshot` still works. `home_v5\code.html` has drifted 2 lines
from `sample_home_v5\gen.py` (a `.n2.key` colour and the nav title, which the editor overrides).

**The mock-up (approved by the user):** `mockups\home_empty.png`: an "EMPTY
LINE" group in the right-hand panel under Line START / STOP / RESET, with the amber lamp (EMPTYING), an EMPTY button
and the hint "No Ishida dumps · bags every pocket, then ends". Both would use `hmi_xCV06_Empty`, the same tag as the
Empty control on BM Infeed (screen 2), so both screens show the same state. Not built yet. Two things to know
before building it:

- The group pushes the E-stop box down to the bottom edge of the screen. Drop the hint line if it is too tight.
- **Home is not built by `gen.py`.** Home v5 has its own chain: `sample_home_v5\gen.py` (the page) →
  `home_v5_build.py` (background + boxes, `build_home_v5\`) → `home_v5_dpa.py` (elements in a .dpa copy). Add the
  block there, then use `clone` (step 5) for the lamp and the button: copy an existing **State Graphic** for the lamp
  and a **toggle button** (e.g. the BM Infeed EMPTY button) for the button, with `--tag hmi_xCV06_Empty`.

## Notes

- **Picture names and banks must be new.** DIAScreen keeps pictures by name, so give every new background a new
  `--name` (bg1208**d**_…) and a new `--bank` (BG1208**L** …). A bank holds at most 20 pictures. Used so far:
  BG1207, BG1208I, BG1208J, BG1208K, BG1208R, BG1209A, BG1209B (D49 entry, 2026-12-09: clone #38 → #39 at
  653,459, then MaxValue 11, IntNum 2, DotNum 0, wTextLen0 "##" set with `dpa_file.set`/`set_wtext`), BG1209C
  (BM Infeed legend without fault codes 1/2, Update 20; backup `NewHMI2_Test_before_legend_fix.dpa`).
- **Check a background swap** by reading element #34's `PIB Name` / `Picture Name` (dpa_file `get` on its block),
  not by searching the whole file text: the name is plain ASCII in the element block.
- **Playwright measure timeout:** `background` once failed with "Page.goto: Timeout 30000ms" while measuring the
  boxes; running it again worked.
- **Copy across screens:** `clone --from-screen N` copies an element from screen N onto `--screen` (added
  2026-12-09; used for the EMPTY button, BM Infeed → Home).
- **`background`** keeps the other pages as they were. gen.py rewrites every page's `code.html` and removes the
  editor layer from the bagmaker page; the script puts back every page except the one you are changing. Its exit
  code is 2 when an existing box moved or disappeared (a longer text can wrap and push boxes down): shorten the
  text in gen.py and run it again.
- **`--click X Y`** (ds-import) must be a point on the screen where only the background is, with no other element
  on top. On BM Infeed, `295 485` works.
- **`ds-import`** clicks the Project tab when the Output tab is covering the project tree, then imports again.
- **`clone`** refuses while DIAScreen has the file open, because DIAScreen would overwrite the edit on its next
  save. It backs the .dpa up next to itself first (`<name>_before_<addr>_<time>.dpa`). With several addresses on
  the source element, give `--map D50=D52 D60=D62`. If the source is bound by DIA tag, give `--tag <new tag>`. The
  copy keeps the source's size unless you give `--w` / `--h`.
- **Element ids** come from `python dpa_cli.py list <dpa> --screen 2`. The `--x/--y` position is the box from
  `background` (`--show <id>`), rounded.
- The order matters: save and close DIAScreen (step 4) **before** the file edit (step 5), then reopen (step 6).

## Tested

2026-12-08: `clone` on a scratch copy of `NewHMI2_Test.dpa` (#38 → D53 and #37 → D53 at a new position) gave the
same result as the manual D52 edit: one difference, the right refs, `Numeric Entry_039` description. The error
cases (wrong id, wrong `--map`) stop without writing. `background` with gen.py unchanged gave an SVG
byte-identical to the imported `bg1208c_02_bm_infeed.svg` and put the bagmaker page back. `ds-import` and
`ds-open` are the commands from the D51/D52 runs put into the script; they haven't been run through the script
yet.

## Many elements at once: `clone_from_table.py` (added 2026-12-15, Atlantis Silo)

For a whole screen from a StitchtoDIA slim table: build the background and one element of each kind by mouse
(`build_screen.py`), close DIAScreen, then run `clone_from_table.py` (see its docstring). It copies the templates
per row (Time Display, Momentary, Goto Screen, Numeric Display, Numeric Entry, State Graphic grey/green and
grey/red), binds DIA tags from `<screen>_addresses.csv`, sets REAL format, Goto targets and screen names. Result:
87 elements on six screens in seconds instead of about 2 min each. Banks used: BG1215A (partial, delete), BG1215B
(six backgrounds + three shared lamp pictures). Link name must be the project's own (`EtherLink1` there).
Also fixed: `simkit.py` docstring made raw (a `\U` in a path broke `ds-open --shot`).

