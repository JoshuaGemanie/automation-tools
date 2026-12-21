# Tools index: Delta and QElectroTech

Where every guide for my automation tools lives. The files stay where they are, because scripts, CLAUDE.md and
other guides point to those paths. This page only links to them. Last updated 2026-12-09.

**New here? Read `bin\HOW_TO_USE_THE_GUIDES.md` first:** how to pick a guide and hand it to Claude.
**Prompting an agent:** `bin\AgentPrompts\README.md` has one card per area (PLC, HMI, servo, live view/sim, QET,
FreeCAD, OIP, atlantis) with the files to read first, prompts to copy, rules and the end-of-chat prompt.

Paths: `bin\` = old folder, now split into `code\tools`, `code\projects`, `code\libraries`, `code\` = `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code`.

---

## 0. Testing on this PC: simulator, HMI emulator, QElectroTech

| What | File | Read it when |
|---|---|---|
| Test guide for agents | `bin\SimTestKit\SIM_TEST_GUIDE.md` | Testing a PLC project on the AS200 simulator, its HMI on the DIAScreen emulator, or exporting/checking QET drawings. Rules (never the real PLC, work on copies: DIADesigner autosaves), sim build on a copy, automatic tests, emulator taps, QET PDF on A4, every click position and key |
| Mouse/keyboard/screenshot/simulator CLI | `bin\SimTestKit\simkit.py` (`-h`) | `front`, `click`, `keys`, `paste`, `shot`, `hmi-shot --tap`, `hmi-hold --read`, `read`, `dd-force`, `wait-file` |
| Point an HMI copy at another PLC project | `bin\SimTestKit\dpa_point_tags.py` | The HMI must read a different DIADesigner project (sim build, new version) without rebinding |
| One-table sim tag list | `code\projects\Template\Conveyor_Ishida_BagMaker\Sim_IO\make_gvl_all_sim.py` | Making the sim build of a one-table project (X inputs -> M400+) |
| Test results so far | `code\projects\HMI_dpa_work\README.md` §8-9 | What passed on V13 and what is still open |
| OIP next-agent guide | `code\tools\AgentPrompts\07_oip.md` | Paste-to-start prompt, current state, restart steps, traps, open items |
| Open Industry Project (OIP): guide and handover | `code\projects\godot\OIP_GUIDE.md` | **Read first for anything OIP.** The new OIP (web/desktop app, not Godot): where it lives, the `oip` MCP connection and its 64 tools, how to build a line, Modbus link modes and the FC4 question, status and next step |
| Open Industry Project (OIP) 3D simulation: plan in progress | `code\projects\godot\OIP_SIM_PLAN.md` | Simulating a PLC project in OIP against the AS200 simulator: goal, build options A/B/C, open questions |

## 1. Delta: PLC programming (DIADesigner, AS series)

| What | File | Read it when |
|---|---|---|
| Template, rules, project notes | `code\projects\Template\CLAUDE.md` | Starting or changing any PLC project. Covers CSV format, mode logic and FB masters. |
| delta MCP: how to use it | `code\projects\Template\DELTA_MCP_GUIDE.md` | Checking .st/.csv before import, comparing a saved project's tags with the CSVs, compile errors, reading the PLC or simulator |
| delta MCP: install and settings | `code\tools\delta-mcp\README.md` | Changing targets or allow-lists, the Modbus address map, development |
| Dump a DIADesigner project to files | `code\tools\delta-mcp\README_dia_extract.md` (`dia_extract.py`) | Getting a project's global tables (CSV per table), PROGRAM ST and compiled FBs out of a project copy. Needs one DIADesigner step (Programming > Export Programs to Text). FB ST source and local variables are not readable |
| Bag maker line: update notes | `code\projects\Template\Conveyor_Ishida_BagMaker\Update5..Update12_*.md` | The migration steps for each change, in order |
| Servo: 2 conveyors on ASDA-A3 (CANopen), project guide | `code\projects\Template\Servo_TwoConveyor\Servo_TwoConveyor_Guide.md` | Servo jobs: INITC/CASD/ASDON/DPLSVC quirks and SM/SR flags (tested on the machine 2026-12-08/09 or not), HWCONFIG/node/baud settings, D100 steps and D101/D102 states, tags and addresses, faults seen and fixes, open items, check_project result |
| Bag maker: simulator guides | `code\projects\Template\Conveyor_Ishida_BagMaker\Sim_Line_Guide.md`, `Sim_Ishida_Guide.md` | Testing on the AS200 simulator |
| Infeed index test project | `code\projects\Template\Test_InfeedIndex\Test_InfeedIndex_Guide.md` | The tested FB_IndexConveyor standalone project |
| Indexer 4-head FB | `bin\Indexer 4Head FB\README.md` | The 4-head indexer function block |
| 4-head direct drop (top → 2 middles → 4 stations) | `code\projects\4head\4HEAD_PROJECT.md` | Picking up the 4-head program, its sim, the side-balance finding or its HMI |
| 6-head, 3 machine modes | `bin\Delta 6head 3 machine mode\HMI_test_guide.md`, `Direct_Drop_sim_guide.md` | Older 6-head project tests |
| Direct drop test | `bin\Direct Drop Test\README.md` | Older direct-drop test |
| VFD rated currents | `bin\Delta VFD Current\Delta VFD rated current.md` | Sizing Delta drives |

**Live PLC:** the `delta` MCP has two targets, `sim` (127.0.0.1:10002) and `plc` (192.168.1.5, Malelane line,
read only). The real PLC was first read over Ethernet on 2026-12-05.

## 2. Delta: HMI (DIAScreen, DOP-100)

| What | File | Read it when |
|---|---|---|
| Stitch page -> SVG -> DIAScreen table | `bin\StitchtoDIA\README.md` | Turning a Stitch HTML design into DIAScreen pictures and tables |
| StitchtoDIA design notes | `bin\StitchtoDIA\docs\design*.md`, `docs\stitch-prompt-guide.md` | Address rules, element mapping, writing Stitch prompts |
| StitchtoDIA build history | `bin\StitchtoDIA\docs\plans\*.md` (`progress.md` = log) | Why something was built the way it is |
| HMI project guide | `bin\StitchHMIdesign\HMI-PROJECT-GUIDE.md` | Starting a new HMI project |
| HMI style | `bin\StitchHMIdesign\STYLE-GUIDE.md`, `DESIGN.md` | Colours, layout and component rules |
| Bag Maker HMI style | `bin\StitchHMIdesignagmaker_test_v1\STYLE-GUIDE_BAGMAKER.md` | Adding to or changing the Bag Maker HMI (`NewHMI2_Test.dpa`): its frame, colours, lamp colours, fonts, parts, DIAScreen element settings, and where the built screens break the general rules (2026-12-11) |
| Silo loading HMI Stitch prompts | `bin\StitchHMIdesign\silo_loading\STITCH_PROMPTS.md` | Redrawing the 5 silo loading screens (Home, Material, Fill Setpoint, Valve Position, Alarms) in Stitch in the Bag Maker style, DOP-3S10 (2026-12-11) |
| HMI screen editor | `bin\StitchHMIdesign\editor\README.md` (`Start Screen Editor.bat`) | Moving markers/elements, changing text and borders on a page in the browser, then Generate: new screen.png, background SVG and a .dpa copy with the moved elements |
| DIAScreen automation | `bin\DIAScreenAuto\` (no guide yet for the mouse tools; see `build_screen.py`, `import_pictures.py`, `set_pictures.py`) | Building screens with the mouse automation |
| DIAScreen file tool (no mouse) | `bin\DIAScreenAuto\DPA_TOOLS_GUIDE.md` (`dpa_cli.py`: list, check, replace, copy-screen, compare, set-addresses, bind-tags, pictures, set-picture, prune-pictures, set-level; `reset_layout.ps1`, `set_panes.ps1` for the window layout) | Checking HMI addresses against the PLC, binding a new screen's tags, swapping addresses, copying screens in a .dpa file (the no-mouse half of StitchtoDIA + DIAScreenAuto; workflow in `StitchHMIdesign\HMI-PROJECT-GUIDE.md` §6-7) |
| DIAScreen .dpa file format | `bin\DIAScreenAuto\dpa_file.py` (format notes in its docstring); test plan `bin\DIAScreenAuto\DPA_FILE_TESTS.md`, results `bin\DIAScreenAuto\DPA_FILE_TESTS_RESULTS.md` | Reading/editing a .dpa project directly, without DIAScreen (confirmed 2026-12-06: DIAScreen 1.9 opens and compiles edited files) |
| Add one display/entry to a screen | `bin\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` (`hmi_add_element.py`: background, ds-import, clone, ds-open, ds-save-close, check) | Adding a value box or entry for a new D register to an existing screen: gen.py edit → background → import → clone the element in the .dpa → reopen at 50 % (2026-12-08; replaces 25-35 hand steps) |
| Mock-up of a page with a new control | `bin\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` "Mock-up first" (`hmi_mockup.py`); mock-ups in `bin\StitchHMIdesign\bagmaker_test_v1\mockups\` | Before adding anything to a screen: a 1024×600 picture of the real page with the new button/lamp, nothing changed (2026-12-09; first one: Empty on Home, `mockups\home_empty.png`) |
| Index conveyor desk check | `code\projects\Template\Conveyor_Ishida_BagMaker\DeskCheck\README.md` (`desk_index_conveyor.py`, `watch_plc.py`) | Changing FB_IndexConveyor: run the Python copy of the FB + plant (36 cases, PASS/FAIL) before handing PLC files over; read-only watcher of the real PLC for machine timings |
| NewHMI2 .dpa work (2026-12-06) | `code\projects\HMI_dpa_work\README.md` | Round-trip test, address check, the 2 fixed bugs (`NewHMI2_fixed.dpa`), script-built screens 15-19 |

## 3. QElectroTech: electrical drawings

| What | File | Read it when |
|---|---|---|
| QET_Automation: summary | `C:\Users\DELL\QET_Automation\PROJECT_SUMMARY_FOR_CLAUDE.md` | First thing to give Claude in a drawing session. Its section "Joining with the PLC and HMI tools" (2026-12-07) is for the PLC and HMI agents: what the drawings hold about I/O, what is already joined, the gaps |
| QET_Automation: full guide | `C:\Users\DELL\QET_Automation\README.md` | Commands (`qet new/expand/build/number/...`), CSV columns |
| Design decisions | `C:\Users\DELL\QET_Automation\DECISIONS.md` | Why the drawings look the way they do |
| Library status | `C:\Users\DELL\QET_Automation\LIBRARY_PROGRESS.md` ("Start here") | Adding or checking parts |
| Open work | `C:\Users\DELL\QET_Automation\TODO.md` | Picking up the next job |
| Prompts for Claude | `C:\Users\DELL\QET_Automation\docs\ai_prompt.md`, `docs\part_prompt.md` | Describing a panel or a new part to Claude |
| Project reports | `C:\Users\DELL\QET_Automation\projects\*\REPORT.md` | Warnings and defaults from each build |
| Element library | `C:\Users\DELL\QET_Library\README.md`, `GUIDE.md` | Making or fixing QET elements |
| v2 plan (screens, not CSVs) | `bin\NEW_TOOL_BRIEF.md` | Starting QET_Automation v2 |
| Original CSV prompt | `bin\QElectroTech CSV Automation — Claude Code Prompt.md` | History only: the prompt QET_Automation started from |
| Library folders (EPLAN / example) | `bin\Electrical drawings\*\QElectroTech library\README.md` | Old library copies |

---

## 4. Combined tool: atlantis_hub (first version 2026-12-07)

| What | File | Read it when |
|---|---|---|
| Morning report of the first build | `code\tools\atlantis_hub\reports\2026-12-08_overnight.md` | What exists, how to open the signal-list page, test results, open decisions |
| Design and plan | `code\tools\atlantis_hub\docs\2026-12-07-combined-tool-design.md`, `2026-12-07-overnight-plan.md`, `2026-12-07-qet-malelane-design.md` | Why it is built this way; what comes next |

It joins the tools above around one signal list (DIADesigner DIA Tags + import CSVs + HMI .dpa + live simulator,
QET io.csv reader ready). MCP server `atlantis`; read-only page `python -m atlantis_hub.web`. Drawings come next.
The pieces and what they share:

| Piece | Tool today | Its I/O data |
|---|---|---|
| Electrical drawings | QET_Automation (`io.csv`, `circuits.csv`) | PLC I/O pages |
| PLC program | DIADesigner + delta MCP (one global table `GVL_ALL.csv` since 2026-12-07; older: `INPUTS.CSV`, `OUTPUTS.CSV`, `GVL_HMI.csv`) | X/Y/M/D tags |
| HMI | StitchtoDIA + DIAScreenAuto (build tables) | HMI addresses |
| Testing | delta MCP (`sim` / `plc`) | Reads and writes tags |

The common thread is the I/O list: one signal list should feed the drawings, the PLC tag CSVs and the HMI
addresses, so a wire number, a tag and a lamp always agree. Plan this with the brainstorming step before
building anything.

## 5. FreeCAD: 3D machine models (added 2026-12-08)

| What | File | Read it when |
|---|---|---|
| FreeCAD AI: status and next steps | `code\projects\freecad_ai\STATUS.md` | Read first when resuming FreeCAD work: what is done, open steps, resume prompt |
| FreeCAD AI folder: setup and use | `code\projects\freecad_ai\README.md` | Starting a FreeCAD session with Claude: MCP add-on, Start RPC Server, running a build script |
| Rules for Claude | `code\projects\freecad_ai\CLAUDE.md` | Building or changing a model: script first, naming (LC_/BO_/MC_/WD_), checks before reporting |
| New model starter | `code\projects\freecad_ai\templates\new_model.py` | Starting a new model |
| Laser-cut conveyor (concept) | `code\projects\freecad_ai\projects\conveyor\build_conveyor.py` | 2 m belt conveyor, 0.75 kW gearmotor; sizes are placeholders until product size/weight are known |
