# QET_Automation v2: brief for Claude Code

Start with: "Read NEW_TOOL_BRIEF.md and PROJECT_SUMMARY_FOR_CLAUDE.md, then do Phase 0 only."

## Decisions (edit before handing this over)

| Decision | My choice |
| --- | --- |
| New folder | `C:\Users\DELL\QET_Automation_v2` |
| Screen technology | Local web app (see section 10), unless Phase 0 gives a strong reason for PySide6 |
| PLC I/O page style | As weigher_demo_v3 pages 12–15 (not the `make_io.py` "example Project2" style) |
| Default interface relay | Finder 46.52.9.024.0040, as used in weigher_demo_v3 |
| First PLC family | Delta AS series. Siemens later. |

---

## 1. What to build

Build a new version of the drawing generator. It replaces the CSV files and the command chain with screens:

- I describe the panel on screen: devices, PLC, connections.
- I place the parts on a 2D mounting plate and door.
- One button produces the QET drawing set.

Setup:
- The new folder starts as a copy of `src/`, `library/`, `assets/` and the docs from `C:\Users\DELL\QET_Automation`.
- **The old folder is read-only.** It must keep working exactly as it does now.
- Put the new folder under git and commit at the end of every phase.
- Read these first:
  - `PROJECT_SUMMARY_FOR_CLAUDE.md`
  - `README.md`
  - `DECISIONS.md`
  - `LIBRARY_PROGRESS.md` ("Start here")
  - the files in `projects/weigher_demo_v3` (read-only)

## 2. The workflow I want

1. **New project:** I enter the name, plant (=), location (+), drawn by and revision. These go to the title block and cover page.
2. **PLC:** I pick the CPU and the expansion modules from the library, in bus order.
   - The I/O count, channel types (DI, DO relay or transistor, AI, AO), commons and addresses come from the part data. I don't type them.
   - I only type signal names.
3. **Devices:** I add devices from templates (section 4). Each template asks only for its own fields.
4. **Connections:** the tool proposes a PLC channel for every device signal. I accept it, change it, or drag the signal to another channel. Unassigned signals and spare channels are always visible.
5. **Checks:** a check list (section 6). Each item must be fixed or accepted by me before I can generate.
6. **Layout:** I place the parts on the mounting plate and the door (section 7).
7. **Generate:** writes `output/project.qet` and preview PNGs of every page using `render.py`. I export the PDF in QET.

At any step I can open the preview (section 8) to see the drawings before generating.

## 3. One project file is the source of truth

Everything I enter is saved in one file per project, `projects/NAME/project.yaml`. It holds the title block, PLC, devices, connections and layout.

- The screens edit this file. The generator reads only this file.
- It must stay readable and hand-editable, so either of us can change it without the screens.
- **Import:** an existing project's `circuits.csv` + `io.csv` + `panels.yaml` → `project.yaml`.
- **Export:** the I/O list as CSV.

The example below shows the shape only. Design the full schema in Phase 0.

```yaml
project:
  title: Weigher batching panel
  plant: PS1
  location: MCC1
  drawn_by: J. Gemanie
  revision: A

plc:
  cpu: AS228R-A
  modules: [AS08AM10N-A, AS16AN01R-A]   # bus order, left to right of the CPU

devices:
  - tag: M2
    template: motor_dol
    name: KAB MAX
    supply: 400 V 3~
    power_kw: 11
    flc_a: null          # from the motor nameplate. Required; the check list flags it until filled.
    mounting: field
  - tag: DIV1
    template: diverter
    name: Diverter 1
    valve_coil: 24 V DC
    valve_current_a: null # from the valve datasheet
    mounting: field

connections:
  - signal: M2.run
    plc: Y0.3
    via_relay: true
    locked: true          # placed by hand; auto-assign must not move it

layout:
  plate: {width_mm: null, height_mm: null}
  rails: []
  ducts: []
  parts: []
```

## 4. Device templates (the main time saver)

A template is one kind of device together with everything it needs. Adding a template creates all of these in one go:
- its parts (with tags)
- its wires
- its terminals
- its PLC signals
- its links between contacts and coils

### Templates needed first (all from the weigher panel)

| Template | I enter | It adds |
| --- | --- | --- |
| Motor DOL | name, kW, nameplate FLC, supply | <ul><li>Breaker and MPCB</li><li>Contactor</li><li>Terminals U1 V1 W1 PE</li><li>Signals: run (DO via interface relay); tripped (DI from the MPCB aux contact, linked to that MPCB); running feedback (DI, optional)</li></ul> |
| Motor star-delta | name, kW, nameplate FLC, supply | <ul><li>Main, star and delta contactors with the hard-wired star/delta interlock</li><li>Overload</li><li>Three outputs via interface relays, as weigher_demo_v3 pages 4 and 9</li><li>Six motor terminals plus PE</li><li>Tripped input</li></ul> |
| Solenoid valve | coil voltage AC/DC, coil current or power, NO/NC | <ul><li>Output, either direct or via interface relay</li><li>Field terminals</li><li>24 V / 0 V or L / N connection</li></ul> |
| Diverter (2-position valve) | name, valve coil data, sensor data | <ul><li>Two solenoids (open, close)</li><li>Two position sensors (open, closed)</li><li>Two DO, two DI, and their terminals</li></ul> |
| Sensor | type (PNP, NPN, 2-wire, dry contact, 4–20 mA, 0–10 V, PT100), supply voltage, current, number of wires | <ul><li>An input of the matching type</li><li>Field terminals</li><li>24 V / 0 V connection</li></ul> |
| Pushbutton, selector, lamp | contact type or colour, mounting | <ul><li>Input or output</li><li>Terminals if mounted in the field</li></ul> |
| Incoming supply, 24 V PSU, E-stop circuit | the values on the device's own page in weigher_demo_v3 | The same circuits as weigher_demo_v3 pages 3, 7 and 8 |

Later (not in this build): motor on VFD, soft starter, analogue output devices.

### Template rules

- **Template files:** templates live as files in `library/templates/`, so I can add a new one without changing code.
- **Tags:** tags are given automatically: IEC 81346 letter codes, no "-" prefix, numbered per project. I can edit any tag.
- **Mounting:** every device has a mounting of field, door or plate.
  - Field devices always get numbered terminals on a strip.
  - Door devices go on the door layout.
  - This fixes today's sensors and valves that have no terminal strip.
- **Ratings come from the parts:** a rating or order number in a template comes from the library part it uses, never from the template's own text.

## 5. PLC and connection rules

- **Type match:** a signal can only go on a channel of the right type.
  - An analogue sensor can't take a DI.
  - A 230 V AC coil can't sit on a transistor output.
- **Current:** the device current I entered must be within the channel rating and the common group rating. Where a rating is missing from the library, the check list says so.
- **Interface relays:** each output can be wired direct or via an interface relay. The default comes from the Decisions table.
- **Auto-assign:** fills channels in device order. Anything I placed by hand is locked and never moved.
- **Expansion addresses:** show addresses on expansion modules as "unverified" until I confirm them against ISPSoft HWCONFIG.
- **Spares:** show the spare count per module.

## 6. Checks before generating

The check list shows each item with three things: where it is (page, tag), what's wrong, and what's needed. Nothing is ever fixed by guessing a value.

- **Missing data:** any rating, size or order number without a source shows as "unverified" or "TBC", and is listed.
- **Motor protection range:** the MPCB or overload setting range must contain the motor FLC I entered.
  - weigher_demo_v3 has GV2ME06 (1–1.6 A) on the 11 kW and 5.5 kW motors.
  - This check must catch that.
- **Contactor rating:** the contactor AC-3 rating must be at least the motor FLC.
- **24 V DC budget:** the sum of the entered currents against the PSU rating.
- **PLC:**
  - unassigned signals
  - channels used twice
  - type mismatches
  - over-current on a channel or common
- **Links:** every trip or aux contact must be linked to its main device. weigher_demo_v3 has the RV1M, RV2M and BLM trip contacts unlinked.
- **Layout:**
  - parts not placed
  - parts with no dimensions
  - overlapping parts

## 7. Mounting plate and door editor

- **Sizes:** the plate size comes from the enclosure part I pick, or I type it in mm. The same applies to the door.
- **Parts at real size:** parts are drawn at their real width × height from the library.
  - A missing dimension shows as a grey box marked "size unverified" and goes on the check list.
  - Never guess a size.
- **Rails and duct:** DIN rails and cable duct are objects I can add, move and resize. Parts snap to rails.
- **Placing parts:**
  - A "not placed" list feeds drag-and-drop.
  - Overlaps are warned.
  - Rail fill is shown, in mm used out of mm available.
- **Door:** the door holds the HMI, pushbuttons, lamps and E-stop, taken from the devices with mounting = door.
- **Auto-place:** fills the rails in a sensible order that I then adjust: supply → protection → contactors → PSU → PLC → relays → terminals.
- **Output:** the layout pages (mounting plate, door, cable entry) are produced through `layout.py`, on A4 with the title block.

## 8. Preview before generating

At any point I can see the drawings the project will produce, without writing the real project file.

- **One engine, not two.** The preview runs the real generator into a scratch file in `projects/NAME/preview/`, then draws it with `render.py`. Don't build a separate drawing engine for the preview: it would drift from what QET gets.
- **Safe with QET open:** the preview never writes `output/project.qet`, so I can keep QET open while I work.
- **Limits:** the preview is only as close to QET as `render.py` is today. QET stays the final check.
- **Highlighting:** `render.py`'s SVG must carry the device tag on every part and the wire number on every wire, so the screens can highlight them.
- **Speed:** the preview should update within a few seconds of a change.
  - In Phase 0, measure how long a full build plus render of the weigher panel takes.
  - If that's too slow, redraw only the pages a change affects.

### Views

| View | What I see |
| --- | --- |
| Pages | Every page as a thumbnail; click one to open it full size. Updates when I save a change. |
| Device | Pick a device and see every page it appears on, with its parts, wires, terminals and wire numbers highlighted. |
| Connection | Pick a signal and see its whole path highlighted: field device → terminal → interface relay → PLC channel. The same path also appears as one line of text (format example: `SEN3 → X?:n → wire 109 → A1 X0.9`). |
| Plate | The mounting plate and door at real size. Selecting a part on the plate highlights it on the schematic pages, and the other way round. |
| Problems | Check-list items marked on the pages and the plate, for example a red outline on a part with an unverified rating. |

## 9. Drawing output

- **Reuse the engine:** the generator reuses the existing scripts (`expand.py`, `renumber.py`, `parts_list.py`, `terminals.py`, `layout.py`, `titleblock.py`). Don't rewrite what works; adapt it to read `project.yaml`.
- **Drawing style:** exactly the "Drawing style" section of the summary. That covers:
  - tags, cross-reference positions and folio arrows
  - wire colours
  - the `TS_EPLAN_strip` title block with the logo cell
  - the grid
- **Overwrites:**
  - Every generate keeps a timestamped backup of the previous `.qet`.
  - If the `.qet` has changed since the tool last wrote it, the tool warns me before writing, so I don't lose edits made in QET.

## 10. Screen technology

**Default:** a local web app.
- A Python backend reuses `src/`.
- The screens run in the browser and start from a double-click on `start.bat`.
- It works offline: no CDN, and any JavaScript libraries are kept inside the folder.
- Reason: you can check the screens by taking screenshots of the page, and the engine is already Python.

If you think PySide6 is clearly better, argue it in Phase 0 and I'll decide.

## 11. Phases: stop after each one and wait for my OK

**Phase 0: read and plan. No code.**
- Read the old project.
- Write `DESIGN.md` with:
  - the full `project.yaml` schema
  - the list of screens
  - the template list
  - which old scripts change and how
  - your questions
- Also report which data the library is missing for this build, such as part dimensions, channel and common ratings, and MPCB setting ranges.

**Phase 1: project file and generator.**
- Build the schema, load and save.
- Write `projects/weigher_v4/project.yaml` by hand from weigher_demo_v3 (read-only).
- Generate from it and compare page by page with the weigher_demo_v3 render.
- List every difference in drawing terms.
- Add the preview build (section 8): scratch folder, tagged SVG from `render.py`, and the measured build time.

**Phase 2: screens for project, PLC and devices.** Includes the templates and the Pages and Device preview views.

**Phase 3: connections screen and check list.** Includes the Connection and Problems preview views.

**Phase 4: mounting plate and door editor, and the layout pages.** Includes the Plate view, with highlighting linked to the schematic pages.

**Phase 5: finishing.**
- CSV import and export
- adding templates from the screen
- update `QET_Automation_Guide.pdf`

### Acceptance test for the whole build

I enter the weigher panel through the screens. The result must:
- have the same pages, tags, wire numbers and style as weigher_demo_v3
- include the layout pages
- show these known issues on the check list:
  - MPCB range
  - CB3 order number
  - unlinked trip contacts
  - unverified X1/Y1 addresses
  - sensor and valve terminals (now generated)

## 12. Working rules (carried over, all still apply)

- **Never estimate a value.** Every rating, size and order number needs a source. Anything looked up stays "unverified" until I check it. Report missing data; don't guess it.
- **Protected files:** don't touch these.
  - the old folder
  - weigher_demo_v3
  - `weigher_demo/project.qet`
  - any `Edited_*` file
- **QET:**
  - QET must be closed before any script writes a project (or use `--qet-closed`).
  - Never overwrite a file that's open in QET.
  - Make a backup before every write.
  - Don't drive or screenshot my QET window.
- **Checking work:**
  - Drawings: check by building and rendering with `render.py` before saying something works.
  - Screens: check with a screenshot of the page.
  - QET is the final check; I export the PDF.
- **Reporting:** report results in drawing terms (pages, tags, parts, wires), not code terms.
- **End of every phase:**
  - Update `PROJECT_SUMMARY_FOR_CLAUDE.md` and the "Start here" section of the progress file.
  - Commit to git.

## 13. Not in this build

- PLC program or HMI screen generation
- wire routing on the plate
- 3D
- PDF export (QET has no command-line export)
- the VFD and soft-starter templates
