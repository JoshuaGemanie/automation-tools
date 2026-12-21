# 4. Live view and testing (real PLC, simulator, HMI emulator)

Three ways to see a PLC program running:

| What | Target | Agent may |
|---|---|---|
| **Real machine** (Malelane line) | `plc`, 192.168.1.5 | **Read only** |
| **AS200 simulator** in DIADesigner, on this PC | `sim`, 127.0.0.1:10002 | Read; write M bits and D registers |
| **DIAScreen HMI emulator** against the simulator | via the simulator | Tap buttons and take screenshots, after you say yes |

## Check first

- `delta` MCP on (`/mcp`). First call is always `plc_status`. If SM400/SM401 don't check out, don't trust reads.
- For the simulator: DIADesigner open on a **copy** of the project, downloaded, in RUN.

## Read first: pick the job

| Job | Read |
|---|---|
| Watch the real machine | `code\projects\Template\DELTA_MCP_GUIDE.md` → "Watching the real machine" (which build is loaded, drive health inputs, X-ray, Line 1 start) |
| Follow machine events over time | `code\projects\Template\Conveyor_Ishida_BagMaker\DeskCheck\README.md` → "Watch the machine" (`watch_plc.py`, read only, logs to `watch_plc.log`) |
| Test a program on the simulator + HMI emulator | `bin\SimTestKit\SIM_TEST_GUIDE.md` (sim build on a copy, automatic tests, emulator taps, every click position) |
| See every tag live on one page | `code\tools\atlantis_hub\reports\2026-12-08_overnight.md` → "Open the page" (http://127.0.0.1:8765/, refreshes every second) |
| What has passed so far | `code\projects\HMI_dpa_work\README.md` §8–9 |

## Prompts to copy

**Live view of the real machine (safe while it runs):**
> Live view, read only. Read `code\projects\Template\DELTA_MCP_GUIDE.md` ("Watching the real machine").
> `plc_status("plc")`, then read <tags or addresses> from the real PLC. Tell me what they mean. No writes.

**Watch for an event:**
> Live view, read only. Read `code\projects\Template\Conveyor_Ishida_BagMaker\DeskCheck\README.md` ("Watch the
> machine"). Start `watch_plc.py` and follow it with Monitor. Tell me when <event, e.g. the drop sensor X1.6
> blinks> and the timings.

**Full test on the simulator:**
> Sim test. Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\SimTestKit\SIM_TEST_GUIDE.md`. Make the sim build from a copy of
> <PLC project folder>, run the automatic tests, then check <screens> on the HMI emulator. Ask me before using the
> mouse. Leave the simulator as you found it.

**Live signal page:**
> Open the atlantis live page for project <folder> and HMI <.dpa> (command in
> `code\tools\atlantis_hub\reports\2026-12-08_overnight.md`). Show me the rows with problems.

## Rules

- **Never `plc_write` to `plc`**, whatever the prompt says, unless you ask in that chat for that exact write.
- Inputs (X) can't be written over Modbus. Force them in DIADesigner, or use the sim build (inputs moved to M400+).
- **Copies only**: DIADesigner autosaves the open project every 5 minutes, even when nothing is "saved".
- Ask before mouse/keyboard (DIADesigner, DIAScreen emulator). Coordinates in the guide are for 1366×768 at 100 %.
- Afterwards: release forces, put D registers back, and say what was left changed.

## End of chat

> Add the results to `code\projects\HMI_dpa_work\README.md` (next section number) and section 8 of `SIM_TEST_GUIDE.md` if
> anything new passed or failed.
