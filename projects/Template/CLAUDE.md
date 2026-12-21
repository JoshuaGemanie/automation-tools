# Mode Template – Auto / Manual / Wash / E-Stop (Delta DIADesigner ST)

Reusable machine-mode skeleton for Delta AS-series PLCs programmed in DIADesigner Structured Text.
Copy this folder into a new project, then fill in the `>>> ... <<<` blocks.

**Checking tool:** the `delta` MCP server checks .st/.csv files, explains compile errors and reads the PLC/simulator.
Read `DELTA_MCP_GUIDE.md` (this folder) and run `check_project` on the folder before handing over files.
All Delta (PLC + HMI) and QElectroTech guides are listed in `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\TOOLS_INDEX.md`.

**Knowledge graph (2026-12-08):** `../graphify-out/` (`graph.html`, `GRAPH_REPORT.md`, `graph.json`) maps the
code folder: Python tools (delta-mcp, atlantis_hub, HMI_dpa_work, DeskCheck) and the docs (these guides, the
Update docs, 4head, OIP plan). For a question across files, run `graphify query "<question>"` from `code\`
first. Not in the graph: `.st` files (graphify can't read Structured Text), images, `_backup_*` copies and the
`HMI_dpa_work` cur/pre dumps. After changing docs, refresh it with `/graphify . --update`.

## Files

| File | Purpose |
|---|---|
| `E_machinemode.st` | DUT (enum): `MODE_ESTOP=0, MODE_MANUAL=1, MODE_AUTO=2, MODE_WASH=3`. Create it first. |
| `Template_Modes.st` | Program **body** (no `PROGRAM`/`VAR` header – DIADesigner declares variables separately). Paste into the POU. |
| `Template_IO.csv` | Physical IO variables (X/Y addresses). |
| `Template_Local.csv` | Internal + HMI variables used by the mode logic. |
| `FB_ModeManager/` | The same mode logic as a reusable Function Block (E-stop latch, mode select, run flags; no outputs/steps). `FB_ModeManager.st` body, `FB_ModeManager_Vars.csv` (VAR_INPUT/VAR_OUTPUT/VAR). `Main_Example.st` + `Main_Example_IO.csv` + `Main_Example_Local.csv` = a one-conveyor + wash-valve Main that calls it (`FB_ModeManager_Instance_1`). |
| `Conveyor_Ishida_BagMaker/` | Malelane packer line (HMI `StitchHMIdesign/sample_home_v3`). `Main_BagMaker.st` + `Main_BagMaker_Local.csv`; Global tags: ONE file `GVL_ALL.csv` (IO + HMI, 164 rows; since 2026-12-07, replaces the user's `INPUTS.CSV`/`OUTPUTS.CSV`/`GVL_HMI.csv`, kept in `_backup_v9_before_one_table/`). Stations numbered as on the HMI (CV01 incline … CV12 end curve, 14 X-ray, CV15 X-ray outfeed), FB_Conveyor_Instance_N = VFDn, VSDn Run Y0.(n+2) / Status X0.(n+2) (X0.12 for VSD9). VFD map (2026-12-04): VFD1 CV15 X-ray outfeed, VFD2 CV06 infeed, VFD3 CV10, VFD4 CV09, VFD5 CV08, VFD6 CV12, VFD7 CV02, VFD8 CV04, VFD9 CV01 incline. Bag maker (Update 5, 2026-12-04, from the tested Test_InfeedIndex): X1.3 = healthy (OFF = M241, no line stop, infeed holds at step 27 only), X1.4 `i_xBM_Sensor` = busy (ON while making a bag), flap sensor X1.5, run pulse Y2.4 `q_xBM_RUN` via `FB_Pulse3_BM` (T0, D10) on `q_xDelivered`; Ishida pulse Y2.3 via `FB_Pulse2_Instance_1` (T10). Update 6 (compiles, user 2026-12-04): index end sensor = NOT X1.6 `i_xBM_FrontSensor` (OFF = beam broken = product; fills until product at the front, then each drop waits for request = rising edge of "X1.4 OFF for D11"; Y2.4 only on real drops); M209 = one drop by hand. Empty conveyor M216 -> FB input `i_xSkipDump` (step 10 -> 25 -> 27, no Ishida dump), PLC switches M216 off after D12 (5 min) without a drop. X1.2, Y2.5 unused. Timers pinned T1 index, T2 BM delay, T3 LS, T4 Sim, T5 empty. `Update6_FrontSensor_Empty.md` = migration steps. Update 7: FB step 0 assumes the conveyor EMPTY (on a flap -> 10 dump, user choice; master FB changed too); bag maker cycle in Main `m_iBM_Step` (D13): at step 27 with product at front -> Y2.4 pulse -> X1.4 ON -> OFF -> D11 -> one request -> drop (Y2.4 is now BEFORE the drop, not after). `Update7_BagMakerCycle.md`. Update 8: X1.6 only BLINKS (product falling past it), so the FB was reworked (master): end sensor rising edge latched in `m_xDropSeen` (q_xDelivered pulse), steps 10 arrived -> 15 (DropSeen? -> 12 wait request, else Ishida ready -> 20) -> 20-25 dump -> 30/40 move; step 27 and `m_xDelivering` removed; request only taken in step 12. Bag maker cycle BEFORE the Ishida dump at the flap after a drop; D11 = 2 s. M244 `hmi_xCV06_Full` display lamp. `Update8_DropSensor.md`. Main_Index_Example comments still describe the old end-sensor meaning. Update 9: X1.3 OFF pauses the index FB at once (`m_xCV06_IndexRunOK ... AND m_xBM_Healthy`), auto-resumes, no line stop. `Alarms.st` = separate program POU (in the task after Main), style of the user's `../ALARMS/ALARM EXAMPLE.txt`: direct bits D800.x (faults), D801.x (bag maker faults), D802.x (warnings), icons M260/M261 in GVL_HMI; reads only global tags. `Update9_Alarms.md` has the bit table for the HMI alarm list. Update 10 (user OK'd D14 = 5 s, infeed-only stop): X1.3 OFF latches M241; Reset only when X1.3 healthy >= D14 (T6) AND X1.4 OFF (M245 / D802.2); X1.4 ON while latched = bag maker's own bag took the dropped product -> `m_xBM_SkipNext` (next BM cycle hands the request on without Y2.4); BM cycle -> 0 on fault; `m_xCV06_MoveHold` pauses the FB at step 25/0 while X1.4 ON. `Update10_BagMakerFaultReset.md`. Update 11 (2026-12-05, user asked, for a DIAScreen recipe): the 8 timer settings moved to D40-D47 (D40 MW pulse, D41 settle, D42 index timeout, D43 empty time, D44 BM run pulse, D45 BM ready delay, D46 BM recover, D47 LS move); D1-D3, D9-D12, D14 free. `Update11_TimerRecipeBlock.md`. Update 12 (2026-12-05): vacuum sealer branch (11 sealer, 13 singulator, 16 checkweigher feed VSD10 Y1.0, 17 checkweigher X1.13/Y2.9, 18 Line 3 S-curve VSD11 Y1.1); spare channels TO CONFIRM with the electrician; all held off while local `m_xVacLineFitted` = FALSE (initial); Auto + vacuum sealer line still blocked. `Update12_VacuumSealerBranch.md`. Update 13 (2026-12-07): Line 1 (CV10, CV12, CV15) runs from the other panel X0.14 `i_xLine1Start` or HMI START/STOP LINE1 (M250/M252), in every mode, also while this machine is stopped; E-stop stops it. `Update13_Line1Start.md`. **Updates 14-16 (2026-12-08) replace the end-sensor scheme of Updates 6-8:** Update 14: index FB counts pockets (D48 = 11) instead of waiting for X1.6; conveyor assumed EMPTY on Auto start/re-home; loading -> first bag -> running; per flap X1.4 OFF -> Y2.4 (D44) -> X1.4 ON -> index (product drops while the jaws close); X1.6 only a check (warning M253 / D802.3). `Update14_InitialLoad.md`. Update 15: the line selector's bag maker flap (Y1.3/Y1.4) holds each dump, opens D50 `hmi_wLS_DropTime` (new step 24), then settle D41 and index. `Update15_LineSelectorDrop.md`. Update 16 (+16b): the Ishida dump is its own sequence (step D51) that runs while the conveyor indexes; the selector drops the held dump into the empty pocket on arrival; running 5.64 s per bag (was 6.0). `Update16_IshidaDumpDuringIndex.md`. Update 17 (2026-12-09): Wash running opens both line selector flaps (Y1.3 + Y1.5 ON, Y1.4 + Y1.6 OFF), M215 OFF in Wash; MAIN body only. `Update17_WashFlapsOpen.md` (user reported "it didn't open both" - not yet diagnosed, needs a live read in Wash + START). Update 18 (2026-12-09): D49 `hmi_iCV06_FullPockets` editable - typed while the infeed isn't running = full pockets for the next start (N in a row from the selector pocket if it was full at the stop, else just past it); Main detects a write as D49 <> last scan's value; FB inputs `i_xSetPockets`/`i_iSetPockets`; desk check 68/68; HMI entry on D49 still to do (user will say when). `Update18_EditFullPockets.md`. Update 19 (2026-12-09): X-ray fault M240 is its own fault, out of `m_xAnyFault` (no line stop): while latched, 8, 9, 10, 12, 15 run requests FALSE (Auto branch + Line 1), infeed 6 holds via `m_xCV06_XRHold` except in FB steps 24 and 27+ (finishes that index); tripped lamp ON; Reset when X-ray ready restarts them without START. Desk check 80/80. HMI for it still to do. `Update19_XrayFaultOwnStop.md`. Update 20 (2026-12-09, user: "the Ishida might wait an hour"): FB dump steps 22/23 have NO timeout (fault codes 1/2 and D800.12/.13 never occur); D42 only times faults 3-5; a missed request is cleared by going to Manual (selector opens -> dump forgotten). Desk check 83/83 (FB faults now count as failures). `Update20_NoIshidaTimeout.md`. Update 21 (2026-12-09, user chose "keep running with no dumps"): Empty done (D49 = 0 or D43) no longer switches M216 off; new M254 `hmi_xCV06_EmptyDone` latches, no dumps, infeed held at a safe point (`m_xCV06_EmptyHold`), line keeps running until the operator switches Empty off; `m_xCV06_SkipDump` (FB i_xSkipDump) stays TRUE while done even when stopped, so Stop+Start doesn't redo Empty (10 empty bags without it). Desk check 87/87. HMI lamp M254 + hint texts still to do. `Update21_EmptyStaysOn.md`. Update 22 NOT APPLIED (user 2026-12-09: "I will just count correctly"): stop before the selector drop + D49 11 typed -> FULLx9|EMPTY|FULL because 11 marks the empty selector pocket full. Operator rule instead: D49 = products in conveyor pockets only, not the one held in the closed selector. The fix (cap at D48-1 when the selector pocket was empty, desk check 93/93) is kept in `_not_applied_update22\`; the folder is back at Update 21 (87/87). Update 23 (2026-12-09, machine "not emptying, only on stop/start": stuck at dump step 23, Ishida out of product so READY never came back): while i_xSkipDump a started dump counts as held 2.0 s after READY OFF (constant 20 in FB dump step 23); normal Auto still waits for READY ON. Desk check 90/90 (`ish_stuck_at`). `Update23_EmptyIshidaOutOfProduct.md`. Update 24 (2026-12-10, machine: Empty in running Auto did nothing, Stop/Start = 1 pocket, Manual->Auto = all): the Ishida, finished, ignored the last request (READY stayed ON) so dump step 22 waited forever (a Stop keeps step 22); now while i_xSkipDump step 22 also counts as held after 2.0 s. FB only. Desk check 93/93 (`ish_deaf_at`, `empty_if`). `Update24_EmptyIshidaIgnoresRequest.md`. BM Infeed HMI (2026-12-09): D49 Numeric Entry #39 (0-11, no decimals) added in `NewHMI2_Test.dpa`, bank BG1209B, not compiled. The master `Template\FB_IndexConveyor\` is stale (Update 14); the bag maker copy is the newest FB. **Before changing `FB_IndexConveyor`, run the desk check:** `DeskCheck/` = Python copy of the FB (Updates 16 + 16b) and a plant model with machine timings from the 2026-12-08 log; `python desk_index_conveyor.py -q` -> `36/36 as expected`; `watch_plc.py` reads the real PLC only (never writes). See `DeskCheck/README.md`. Test_InfeedIndex keeps the FB without `i_xSkipDump` (end sensor TRUE). All `hmi_` tags in `GVL_ALL.csv` (were in `GVL_HMI.csv`); `Update5_BagMakerBusy.md` = migration steps. `Main_BagMaker_Explained.html` + artifact still describe the old request/Y2.5 scheme. X-ray: ready in X1.12 (not ready while Auto runs = latched fault M240), "line running" out Y2.8. Line select 0 = Bag maker, 1 = Vacuum sealer line (was "Line 3"; 4-station: provision only, Start blocked). Tags use `VacuumSealer` (e.g. `m_xVacuumSealerLineRun`, `q_xVacuumSealerSelectFlap_Open` Y1.5). All wiring polarity/meaning in the IO MAPPING block. **The user edits the IO lists themselves - in this folder or in `Malelane/plc/BagMachineV4 Files/` (SharePoint); the newest copy wins, keep both in sync** (IO 2026-12-03: Ishida dump complete/ready X1.0 `i_xMW_DumpComplete`, product call X1.1 `i_xMW_ProductCall`; dump request Y2.3, bag maker dropped Y2.5, selector pistons Y1.3-Y1.6, tripped lamp Y0.0, singulator Y0.2; 4-station gates `q_xGateStation1-4`/`q_xTopGateA/B` on Y1.7-Y1.15/Y2.0-Y2.2 since 2026-12-04, still held OFF). `Sim_Ishida.*` = separate Ishida sim PRG (ready OFF for D20 on each dump request edge, product call = M303); MAIN is never edited for it - the user moves MAIN's 3 Ishida IO tags to M300-M302 (`Sim_Ishida_Guide.md`). |
| `FB_IndexConveyor/` | Flap (pocket) conveyor under an Ishida: stop on flap → wait DumpComplete (Ishida READY) → dump pulse → READY OFF (22) → READY back ON (23) = full ON-OFF-ON → settle → (end sensor has product? wait for a request) → move off flap → move to next flap. Fills every pocket until the first product reaches the end sensor, then one index per request. TIMER can't be declared in a DIADesigner FB, so Main owns the timer (`q_xTimerRun`/`q_wTimerPreset` out, `i_xTimerDone` in). Unknown pocket = assumed full (never double-dumps). `Main_Index_Example.*` combines it with `FB_ModeManager` and the user's `FB_Conveyor` (VFD fault latch). |
| `Servo_TwoConveyor/` | AS200 + 2x ASDA-A3 on CANopen (node 1 = CV1 right, sensor X0.8; node 2 = CV2 left, X0.7). Runs on the real PLC 192.168.1.5 since 2026-12-08 (stuck at step 11 first: CASD must be called until SM1681 is ON again). Start-up INITC 2, CASD 400/1000, ASDON, DPLSVC 8000 (user's tested values 2026-12-09). Each conveyor: 1 s stop at its sensor (state 10), then 0.5 s run with the sensor ignored (CV1 15 T4 = the user's tested double-stop fix; CV2 17 T5 = copy, not tested yet), then run until the sensor is OFF (20). No OFF filter: my D20000 filter version failed on the machine (`_backup_merge_did_not_work/`); work from the user's own tested main. CV2 waits in 15 until CV1 idle. Steps D100, fault 90, reset M100. The user's old ladder (System_On M1, Y0.0-Y0.4, alarms M10-M18) is at the top of the ST. Servo1_Run M500 = System_On AND NOT A2 (ConvR); Servo2_Run M501 = System_On AND NOT A1 (ConvL). E-stop and healthy inputs are ON = fault. All tags in ONE complete `GVL_ALL.CSV`, no local table and no _Added files. `Servo_TwoConveyor_Guide.md`, sim `Servo_TwoConveyor_Sim.html` (older logic). |

Import order in DIADesigner: DUT → `Template_IO.csv` → `Template_Local.csv` → paste the ST body.

**One folder per project.** Each project folder holds every file it imports, including copies of
the shared FBs (`E_machinemode.st`, `FB_ModeManager.*`, `FB_IndexConveyor.*`, `FB_Conveyor.*`).
The masters are `E_machinemode.st`, `FB_ModeManager/`, `FB_IndexConveyor/` and `Conveyor/`
(`FB_Conveyor_ST.txt`, `Local_IO_Conveyor_ST.CSV`). Change an FB in its master, then copy it into
every project folder that has it: Conveyor_Ishida_BagMaker, FB_IndexConveyor, FB_ModeManager, Test_InfeedIndex.
`Test_InfeedIndex/` = standalone test project: bag maker infeed + Ishida + bag maker (FB_IndexConveyor + FB_Conveyor
VFD2 + FB_Pulse2 on Y2.3 (user changed it to T10) + FB_Pulse3 `FB_Pulse3_BM` bag maker run Y2.4 (T0)). The user
tested it working on 2026-12-04. Bag maker busy sensor X1.4 `i_xBM_Sensor` (ON while making a bag); flap sensor moved
to X1.5. End sensor = TRUE, so every index waits at step 27 for a request = rising edge of "X1.4 OFF for D11 (1 s)";
`q_xDelivered` triggers the Y2.4 pulse (D10). Timers T0 Pulse3, T1 index, T2 BM delay, T10 Pulse2.
The Bag Maker project uses the same scheme since Update 5. FB_Pulse2 (T10) / FB_Pulse3 (T0) masters = the copies in
`Test_InfeedIndex/` (the user's tested versions; `../Main_Program_6Station/FB_Pulse2.st` is the old T0 one).

## CSV format (DIADesigner variable import)

```
Class,Identifiers,Address,Type,Initial Value,Comment
VAR,i_xStart,X0.1,BOOL,,Start PB
```
- ASCII, CRLF line endings, header row exactly as above.
- `Address` blank = internal variable; `X`/`Y` = physical IO; `M`/`D` = HMI-accessible.
- Quote any comment that contains a comma or newline.

## How the logic works (scan order matters)

1. **Mode request** – HMI `hmi_iModeSelect` (0 Manual, 1 Auto, 2 Wash) → `m_xManualRequest/m_xAutoRequest/m_xWashRequest`.
2. **E-stop latch** – `NOT i_xEStop` (NC contact) sets `m_xEStopLatched`; it clears only when the E-stop is healthy **and** `hmi_xReset` or `i_xReset` is pressed. Initial value TRUE → powers up in E-stop.
3. **Mode select** – E-stop latch wins; otherwise the requested mode.
4. **Mode change** – when `m_etMachineMode <> m_etPrevMachineMode`, step counters and start flags reset → Start must be pressed again in the new mode.
5. **`CASE m_etMachineMode`** – the mode state machine:
   - `MODE_ESTOP`: `m_xAllOutputsOff := TRUE`, steps to 0.
   - `MODE_MANUAL`: HMI bits drive outputs directly (`q_xDRV1_Run := hmi_xDRV1_Run`).
   - `MODE_AUTO`: `m_iAutoStep` 0 = idle/wait `i_xStart`, 10 = running; `i_xStop` → step 0.
   - `MODE_WASH`: `m_iWashStep` same pattern.
6. **All-outputs-off block** – last in the scan so it overrides everything. **Every output of the project must be listed here.**

## Rules when editing / extending

- Keep E-stop highest priority and the off-block last. Never write outputs after it.
- Add new outputs in three places: Manual mapping, the off-block, and the CSV.
- Auto sequences: add steps in 10s (20, 30 …) or a nested `CASE m_iState OF`; reset any nested state counter in the mode-change block and in E-stop.
- Timers: Delta `TMR(Tn, preset)` uses T devices directly (not declared in CSV); clear with `Tn := FALSE` before reuse. Presets are WORD in D registers.
- Function blocks: a `TIMER` variable can't be declared inside an FB ("Unsupported Data type: TIMER", 0500.1001). Either the calling program owns the timer (see `FB_IndexConveyor`) or the FB uses a T device directly (one instance only, e.g. `FB_Pulse2` uses T0). Never call `TMR` unconditionally – it times every scan.
- "Unknown error" 0500.0203 at the closing `)` of an FB call: the FB in the project is the wrong version (wrong body/variable table imported), not the call. Re-import the FB's `.st` + `_Vars.csv` from the project folder. To narrow it down, comment out the calls and compile.
- Never declare an FB's own instance inside that FB (0500.1101 "Object recursion"): FB instances go in the calling program's variable table.
- Don't use `SM4xx` as a reset – SM404–SM407 are clock pulses on the AS series.
- Delta CAN servo instructions (INITC, CASD, ASDON, DPLSVC, DDRVIC…) in ST: the PLC keeps a node's control right
  because ST has no "contact OFF". After each instruction finishes, set `SM158n := TRUE` (n = node 1-8;
  SM1601-1608 for inverters 21-28) and wait until the PLC switches it back OFF before the next instruction on that node
  (AS manual ch. 2 "Auto-reset flags for Delta CAN communication"). CASD clears SM1681 while it works: call it
  every scan until SM1681 is ON again (one call left it OFF, live 2026-12-08). DPLSVC's speed must be a D register or a constant.
  Example: `Servo_TwoConveyor/`.
- No function block calls in the template; project FBs go after the mode section.

## Naming standard (authoritative)

Follow `Atlantis/Project templates/PLC/Tag Naming/PLC_Hungarian_Notation_Combined_Standard.pdf`
(TechnoServe EEE-Atlantis SharePoint). Pattern: `[Scope]_[Type][Equipment]_[Function]_[Location]`.

- Scope: `i_` input, `q_` output, `m_` internal, `hmi_` HMI, `G_` global, `c_` constant.
- Type: `x` BOOL (never `b`), `i` INT, `di` DINT, `w` WORD, `r` REAL, `tim` TIME, `et` ENUM, `st` STRUCT, `a` ARRAY.
  The prefix must match the real datatype - a WORD timer preset is `w`, not `tim`.
- Equipment codes: `DRV` drive, `CV` conveyor, `M` motor, `ST` station, `P` cylinder, `V` valve. Location suffix (`_PNL1`, `_ST01`) only when known.
- PascalCase inside fields, no generic names (`Timer1`, `Flag1`), no PLC addresses in names.
- Examples: `i_xEStop`, `q_xDRV1_Run_PNL1`, `m_xDRV1_FaultLatch`, `hmi_xDRV1_Auto`, `m_etMachineMode`.
- Existing projects: don't rename established tags without asking (HMI/DIAScreen addresses depend on them).
- **One global table** (user rule, 2026-12-07; replaces the separate `GVL_HMI` list of 2026-12-04). All global
  tags, IO (`i_`/`q_`) and HMI (`hmi_`), go in ONE DIADesigner global table, `Default_Tag_Table`, imported
  from `GVL_ALL.csv` (same CSV format). For a change, deliver the complete new `GVL_ALL.csv`, never `_Added` change-set files (user, 2026-12-09). Never put `hmi_` tags in a
  program's local table: local CSVs hold only FB instances and internal `m_` tags. Why: DIAScreen binds HMI
  elements by DIA Tag name (`DIA_TAG@{link}1.Default_Tag_Table.<tag>`, `dpa_cli.py bind-tags`), so every tag
  the HMI uses must be in that one table. Import order: DUT -> FBs -> GVL_ALL -> local -> body.
  `check_project` notes (info `GLOBAL-ONE`) global CSVs not yet in `GVL_ALL.csv`.

## Reference implementation

(Renamed to the naming standard.)

`../Main_Program_6Station/Main_Program.st` – the six-station funnel/Ishida machine built on this
template (variables in `IO_Import.csv`, `Main_Local_Variables.csv`; its pulse FB `FB_Pulse2.st` +
`FB_Pulse2_Vars.csv` in the same folder).
