# 7. 3D line simulation (Open Industry Project, OIP): guide for the next agent

Updated 2026-12-15 (second update: 4-station Auto runs in OIP). OIP simulates the line in 3D and links to the **AS200 simulator** through a bridge script.
Use the new OIP desktop app only (old Godot versions are archived in `OneDrive - TechnoServe\OIP_old_versions`).

## Paste this to start the next chat

> OIP session. Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\AgentPrompts\07_oip.md`, then
> `code\projects\godot\OIP_GUIDE.md` sections 1, 2 and 6.
> Task: <what you want>.
> Done when: <a saved OIP test passes, a screenshot, 0 compile errors>.

## Where it stands

| Thing | State on 2026-12-15 |
|---|---|
| OIP project | `Documents\Open Industry Project\Malelane infeed`: infeed, CAD conveyor, 4-station with 6 gates and 4 light curtains. 5 saved tests, all pass |
| Demo | On Play, the 4-station cycles stations 1, 3, 2, 4 with Russian sausages. No PLC needed. The first gate-open command from the PLC or a test takes over until Stop |
| Simulator | Holds the **Update 26 SIM build** (sides take turns, fast-picker rule), project copy `Documents\DIATag_Test\conn_20261215_U26_SIM` (body `Claude projects\Conveyor_Ishida_BagMaker\Sim_IO\Main_BagMaker_SIM.st`, made by `make_main_sim.py`; sim only: Start allowed on the Vacuum sealer line, drop beam faked by T33). In Manual, M262-M267 still move the gates |
| 4-station in Auto | Runs in OIP since 2026-12-15 07:42: D8 = 1, D0 = 1, pulse M203. Products alternate stations 1, 2, 3, 4 every ~2.4 s (curtain log). Not run on the machine; the real Main has the turn rule but Start is still blocked |
| Bridge | Started 2026-12-15 07:41 as a background job of the chat; stops when that chat closes, then the simulated line sits in E-stop until restarted |
| Real PLC and original projects | Not touched. The original DIADesigner project has none of the Update 25 tags |

## Start it again

1. OIP app open on "Malelane infeed", AS200 simulator running (check with `plc_status`, target `sim`: SM400 ON).
2. Bridge, in a Terminal tab:

   ```powershell
   & "$env:LOCALAPPDATA\delta-mcp\venv\Scripts\python.exe" "C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\projects\godot\oip_bridge.py" --log
   ```

3. Press Play in OIP and keep its window uncovered.
4. Restart the line (simulator only): wait 8 s, pulse M200, wait 8 s, pulse M200, set D0 = 1, pulse M203.
   Check D800-D802 = 0.

## Traps already hit

- **OIP covered or hidden**: its sim freezes and short PLC pulses are lost.
- **Pausing OIP with the bridge running** latches D800 = 32768: D0 = 0, pulse M200, then D0 = 1 and M203.
- `force_tag` does not work with an external PLC, and the bridge overwrites every `%QX`: prove outputs with `run_test`.
- A new Modbus master takes about 5 s before OIP applies its outputs.
- Two bridges at once are refused. DIADesigner opens Communication Settings with a click on it, then Enter.
- `export_4station.py`: write `%` as `%%` inside `BEHAVIOR`, or `behavior.js` comes out empty with exit code 0.
  The export takes more than 5 minutes: run it in the background.
- `run_test` cannot set part params, only tags.

## Where the files are

| File | What |
|---|---|
| `code\projects\godot\OIP_GUIDE.md` | How OIP works here: MCP tools, building a line, Modbus link, every part built |
| `code\projects\godot\oip_bridge.py` | OIP <-> simulator. `--selftest`, `--log` |
| `code\projects\freecad_ai\projects\4station\export_4station.py` | Builds the whole 4-station part from the CAD STEP (read only) |
| `code\projects\freecad_ai\projects\sausage\make_sausage.py` | Builds the sausage model |
| `code\projects\Claude projects\Conveyor_Ishida_BagMaker\Update25_4StationGates.md` | The gate logic |
| `code\tools\atlantis_hub\reports\2026-12-14_connections\REPORT.md` | Connection tests, with screenshots |

## Still open

- **Auto for the 4 stations runs only in the SIM build.** On the real Main: CV04 has no program, no product drop sensor
  input (M268 stands in), Ishida dumps for that line not programmed, Start blocked on the vacuum sealer line.
- Sides take turns waits for the slow side: if both stations of one side stop being picked, the other side waits too.
- OIP stations clear at once, so the fast-picker case is proven by `DeskCheck/desk_4station.py` (Update 26), not in OIP.
- DIADesigner needs Communication Settings -> Connect before Online/Download; Download needs "RUN to STOP while downloading" ticked.
- The manual gate buttons (M262-M267) are on no HMI screen.
- Assumed, check on the machine: which chute is station 1-4, which top gate feeds which side, curtains TRUE = clear.
- The connection test could not make screen taps work in the HMI emulator (see REPORT.md).
- Sausage size (130 x 28 mm) and the chute walls are approximations.

## Rules

- OIP's PLC link and every test write go **only to the simulator** (127.0.0.1:10002), **never the real PLC**.
- Ask before mouse or focus steps. **At night, don't ask: act and report** (the real PLC, original projects,
  sending messages and deleting stay off limits).
- Don't hand-edit OIP scene files: place parts through the MCP (each edit is one undo step).
- Never edit an original DIADesigner project: work on a copy.

## End of chat

> Update "Where it stands" and "Still open" in `code\tools\AgentPrompts\07_oip.md`, and section 1 of
> `code\projects\godot\OIP_GUIDE.md`.
