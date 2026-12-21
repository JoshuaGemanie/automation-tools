# Testing a Delta PLC + HMI + QElectroTech job on this PC (guide for agents)

How to test a DIADesigner PLC project, its DIAScreen HMI and its QElectroTech drawings without the real machine:
the PLC on DIADesigner's AS200 simulator, the HMI on DIAScreen's emulator, the drawings in QET. Everything here was
done and checked on 2026-12-07/08 with the Malelane bag maker (V13, one global table). Results:
`code\projects\HMI_dpa_work\README.md` sections 8-9.

Paths: `bin\` = old folder, now split into `code\tools`, `code\projects`, `code\libraries`, `code\` = `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code`,
`py` = `%LOCALAPPDATA%\delta-mcp\venv\Scripts\python.exe` (has pymodbus, Pillow, delta_mcp).

## 0. Rules (read first)

- **Never the real PLC.** Only the simulator (`sim`, 127.0.0.1:10002). No `plc_write` to target `plc`.
- **Ask before using the mouse and keyboard.** Say which programs you will drive and wait for a yes (the user may be
  working on the PC). One yes covers the task it was given for.
- **Work on copies.** Never edit the user's own project files. **DIADesigner autosaves the open project every 5
  minutes into its own folder** (.diade, `Controller_1\*`, a rotating `*_YYYY-M-D-HH-MM-SS.diabak`, 5 kept). "Open it
  but don't save" does not protect it: any edit (even a monitor-table row) lands on disk. Copy the folder to
  `C:\Users\DELL\Documents\DIATag_Test\<name>` first (robocopy `/XF *.diabak`) and open the copy.
- Leave the simulator, forces and HMI values as you found them, or say what you changed.
- Screen coordinates below are for this PC: 1366 x 768, 100 % scaling, windows maximised. If a click misses, take a
  screenshot and look before trying again.

## 1. Tools

| Tool | What it does |
|---|---|
| `bin\SimTestKit\simkit.py` (run with `py`) | `windows`, `front PROC`, `click X Y`, `keys ctrl+s f11 down*9`, `paste TEXT`, `shot OUT`, `hmi-origin`, `hmi-shot OUT --tap X Y`, `hmi-hold X Y --read M220,Y0.11`, `read M400 D800 Y0.11 X0.0`, `dd-force ROW_Y on/off/release`, `wait-file PDF --min-bytes N`. Run it with `-h` for details. |
| `bin\SimTestKit\dpa_point_tags.py` | Copy of an HMI .dpa whose DIA Tag source is another PLC project (e.g. the sim build). Never overwrites. |
| delta MCP (`plc_status`, `plc_read`, `plc_write` target `sim`, `check_file`, `compare_project_tags`) | Read/write M and D on the simulator, check CSVs, compare a saved project's tags with its CSV |
| `bin\DIAScreenAuto\dpa_cli.py` | `list` screens/elements of a .dpa, `check` HMI addresses against a PLC folder (guide: `DPA_TOOLS_GUIDE.md`) |
| `code\projects\Template\Conveyor_Ishida_BagMaker\Sim_IO\make_gvl_all_sim.py` | One-table sim tag list: `GVL_ALL.csv` with every X input moved to M400+ |
| `...\Sim_IO\sim_test.py`, `sim_test_u12_fitted.py`, `sim_test_u12_notfitted.py` | Automatic tests of the bag maker program over Modbus (sim only) |

`atlantis_hub.sweep.SimIO` (code\tools\atlantis_hub) does the same reads/writes as `simkit read` for scripts.

**Can't be done over Modbus:** writing X inputs (the simulator refuses). Either force them in DIADesigner
(`simkit dd-force`, §7) or use a sim build where the inputs sit on M bits (§2).

## 2. PLC: sim build on a copy

The bag maker template has a plant simulation program, `Sim_Line` (`Template\...\Sim_Line_Guide.md`). It writes
the inputs by name, so the sim build moves every X input to an M bit (X0.n -> M400+n, X1.n -> M416+n; the exact list
is `Sim_IO\INPUTS_SIM.CSV` + `Inputs_SIM_Update*_Added.csv`).

1. Copy the project folder to Documents (above).
2. Make the import file:
   `python Sim_IO\make_gvl_all_sim.py ..\GVL_ALL.csv <copy>\GVL_ALL_SIM.csv [--extra "VAR,name,,WORD,1,comment"]`.
   Add `--extra` rows for tags the project has beyond GVL_ALL.csv (`compare_project_tags` lists them). Check it:
   `check_file` must give 0 errors.
3. Open the copy: `Start-Process "C:\Program Files (x86)\Delta Industrial Automation\DIAStudio\DIADesigner 1.15\DIADesigner.exe" '"<copy>\<name>.diade"'`.
   The title shows only the project name; the open dialogs start in the last-used folder, so check later that the
   copy's .diade time changed and the original's did not.
4. Project Explorer > Programming > Global Variables > double-click **Default_Tag_Table**. Click a row, `ctrl+a`,
   then the toolbar's delete-row button (circled X, 537,131): the table empties. Right-click in the empty table >
   **Import CSV File** (973,522) > paste the full path of the CSV > Enter. The inputs now show M400 ...
5. Programs > right-click **Sim_Line (Disable)** > **Properties** (Alt+P) > tab **Active** > tick **Active** > OK.
   (Sim_Line runs in the task given on the Common tab, "Freewheeling (0)".) Take Sim_Ishida out if the project has it.
6. Select **Controller_1** (135,210), **F11** (compile). Error List tab (33,675): expect "0 Error, 0 Warning". With
   Sim_Line in, V13 went from 6,214 to 7,414 steps. `ctrl+s` saves the copy.
7. Download: Controller_1 selected, **ctrl+l** > Download Manager. If Description says "Device disconnected": Close,
   double-click **Communication Settings** (155,230) > **Connect** (414,367) > "Successful connected" > Close, ctrl+l
   again. Tick Controller_1 (156,245), tick "Set PLC controller status from RUN to STOP while downloading" (112,440),
   **Start transmission** (1110,527). About 30 s.
   - Expected on the simulator: **Warning, partial items failure**: error **0200.0093** (EtherNet/IP data exchange
     table) and "Synchronize PLC Password: no software password". Programs, initial values, object code: Success.
     The program runs.
8. Check it runs: `simkit read M400 D20 D26 SM400`: M400 TRUE (Sim_Line released the E-stop), D20-D24 = 10/20/5/20/15,
   D26 (infeed position) changes. Faults latched from before the download need a Reset (the tests press it).

Back to the machine build on the simulator: make a fresh copy of the original (robocopy `/E /XF *.diabak`), open it,
F11 (V13: 0/0, 6,214 steps), connect, download as in step 7, close with **No** to "save the changes?". V13 real build
on the simulator: Manual, D800 = 2045, trip lamp Y0.0 on (every X input is OFF).

## 3. PLC: automatic tests

From `code\projects\Template\Conveyor_Ishida_BagMaker`:

```
py Sim_IO\sim_test.py --log <copy>\sim_test.log                 tests 1-4, about 105 s
py Sim_IO\sim_test_u12_notfitted.py > <copy>\u12_notfitted.log   vacuum sealer branch not fitted
py Sim_IO\sim_test_u12_fitted.py > <copy>\u12_fitted.log         needs MAIN's local m_xVacLineFitted = TRUE online
```

`sim_test.py` sets the plant healthy, presses Reset, selects Auto + Bag maker, Start, then: 1 normal run to 3 good
bags, 2/3/4 bag maker faults at different moments. It ends "ALL PASSED" and counters (V13, 2026-12-08: dumps 13,
drops 10, bags 10, empty 1 (expected in test 4), doubles 0). The fitted test stops at its first step unless
`m_xVacLineFitted` (a MAIN local, not reachable over Modbus) is set TRUE in DIADesigner online first:

1. Open the **sim copy**, connect and go online (§7). Programs > double-click **MAIN**.
2. Click in the code, `simkit keys down*127` (the cursor goes from line 5 to 132; Ctrl+G does nothing). Online the
   code shows each value in a box after the name.
3. Right-click the name `m_xVacLineFitted` in the code > **Add to Monitor Table** > Source selection (only that
   variable ticked, target MT_Table_0) > **OK**. MT_Table_0 opens; `ctrl+end` shows the new row at the bottom.
4. Scroll the table right (click the scrollbar's right arrow, 1316,651, about 15 times) to the **Set Value** column.
   **Double-click the row's Set Value cell** (1225,631): a BOOL toggles and is written at once. Actual Value turns
   True (blue). It is a write, not a force.
5. Run the test (V13 2026-12-08: ALL PASS, 24 checks). Double-click Set Value again to write FALSE, and run the
   not-fitted test to confirm. A download also resets it (Initial Value FALSE).

## 4. HMI: emulator against the simulator

1. Make an HMI copy that reads the PLC project under test:
   `python bin\SimTestKit\dpa_point_tags.py <bound HMI>.dpa <new>.dpa <PLC copy folder>`, then
   `python bin\DIAScreenAuto\dpa_cli.py check <new>.dpa <PLC copy folder>`: expect "0 problems".
   For the sim build, point it at the sim copy, or the HMI's input lamps read X while the sim writes M.
2. Open it: `Start-Process "C:\Program Files (x86)\Delta Industrial Automation\DIAStudio\DIAScreen 1.9\DIAScreen.exe" '"<new>.dpa"'`.
   Close DIAScreen between projects (it can crash when one project is compiled and another opened).
3. Project tab (147,43) > **Compile All** (216,90), about 40 s. Read the last lines of the Output pane (click
   120,350, End): "Find 0 error(s)! 363 warning(s)" for NewHMI2. **Off-line Simulation** (609,103) also compiles.
4. The emulator window ("Delta DOP-3S10S3E2 Emulator ... Offline Mode", process HMIApp) talks to the simulator. Its
   0,0 is at screen 171,60 (`simkit hmi-origin`); HMI coordinates are 1024 x 600.
   - `simkit hmi-shot out.png --tap X Y` taps and screenshots. Element positions: `dpa_cli.py list <dpa> --screen N`.
   - Screens change only through Goto buttons: on NewHMI2 the Home station numbers (e.g. tap 150,212 -> screen 2,
     183,280 -> 3, 89,138 -> 6) and OVERVIEW (90,86) back. Writing D1000 does not change the screen; "Recipes" in
     the side menu is a picture.
   - Numeric entry: tap it, a keypad opens (CLR 661,392; digits 311/411/511 x 254/323/392 rows; "." 511,460;
     ENT 661,460). Read the D register back with `simkit read`.
   - Momentary buttons: `simkit hmi-hold X Y --read M220,Y0.11` (held / released values).
5. Close: `CloseMainWindow` on HMIApp, then DIAScreen; at "save the changes?" click **No** (687,411).

The .dpa stores the **real** PLC address (`PLCIP0`, 192.168.1.5): only **Off-line Simulation** uses the sim
(`EmulatorName0=AS200Sim`), never On-line. Over Remote Control, computer-use can't be granted the emulator
(HMIApp). Without its screen, PLC -> HMI can still be checked: raise an alarm bit (e.g. M205) and read
`C:\ProgramData\Delta Industrial Automation\DIAStudio\DIAScreen 1.9\ScrEditApp\Emulator\HMI-000\Alarm\Alarm.db`
(SQLite, copy it first; table `AdvAlarm_Overview_Table`).

## 5. QElectroTech: check and PDF

- Open: `Start-Process "C:\Program Files\QElectroTech\bin\qelectrotech.exe" '"<project.qet>"'` works when QET is not
  running. If QET is already running it may only switch to an open copy: **if the project was open before a rebuild,
  QET shows the old version**. Close the project (red X right of the project title, 1345,99; no save) and open it
  with ctrl+o > `simkit paste "<full path>" --enter`.
- Cross-references: QET computes the arrow texts ("19-A5", "15-E10") from the links on load (the text is not in the
  file), so seeing them means the links resolve. Double-click jump between linked arrows: check by hand (scripted
  clicks at full-page zoom miss the small arrow).
- PDF (QET 0.90 has no command line export): **ctrl+p** opens the Windows print dialog, set to the office printer
  **"Reception"**: never press Print there. Printer dropdown (415,121) > **Microsoft Print to PDF** (370,86).
  **More settings** (325,268) > orientation combo: Landscape > **Advanced...** (740,425; click twice if it does not
  open) > Paper Size: Home key > **A4** > OK (622,516) > OK (682,464). Without this the PDF comes out US Letter.
  Then **Print** (787,673) > QET's preview (all folios ticked, Fit folio to page) > **Print** (1238,698) > Save
  dialog: `simkit paste "<...\output\project.pdf>" --enter` (Yes to replace) > `simkit wait-file <pdf> --min-bytes 1000000`.
  Check: `python -c "import fitz; d=fitz.open(r'<pdf>'); print(len(d), d[0].rect)"` -> 842 x 595 pt = A4 landscape.
  The PDF has no text layer; render a page (`d[i].get_pixmap(dpi=200)`) to look.

## 6. Finish

- Restore what you changed on the simulator (`plc_write` sim, or the M/D values you read at the start); release
  forces (§7). Close the tools you opened; answer No to save prompts on copies you did not mean to change.
- Check the user's original project folder: its .diade time unchanged, no new `.diabak` files.
- Write the results where the job's notes are (e.g. `code\projects\HMI_dpa_work\README.md`) and the open points.

## 7. GUI reference (this PC)

**DIADesigner 1.15** (maximised)
- Project Explorer auto-hides; pin it (pin icon ~339,99) if it slides away. The Error List pane can slide over the
  tree: close it (X at 1327,527) and reopen with the Error List tab (33,675).
- Online: after opening a project, first double-click **Communication Settings** (155,230; if nothing opens, click it
  once and press Enter) > **Connect** (414,367)
  > "Successful connected" > Close (968,584); until then Operation > Online is greyed out. Then select Controller_1,
  **alt+f8** (status bar: Online, Run; a green dot on Controller_1 = project matches the PLC); offline **ctrl+f8**.
  Download **ctrl+l**. Compile **f11**.
- A program's local variables: open the program online, its code shows the values. Right-click a name > Add to
  Monitor Table to watch it or write it (§3).
- Monitor table: Commissioning > Monitor Table > MT_Table_0. Add rows: select tags in Default_Tag_Table, **alt+w**,
  Source selection dialog > OK. Existing tables may still point at old tables (INPUTS / GVL_HMI) and show N/A:
  rebuild them from Default_Tag_Table.
- Force (online): `simkit dd-force <row y> on|off|release` (clicks the Name cell at x 690, Shift+F10, Down x9, Right,
  then Enter = On, Down Enter = Off, Down Down Enter = Release). **An X input keeps its forced value after Release:
  Force Off, then Release.** A lock icon in the row = forced.
- Closing: `CloseMainWindow`; it may close without asking (autosave) and leave a windowless DIADesigner.exe behind.
  If that process is still there minutes later, check the project files' times and end it.

**DIAScreen 1.9**: Project tab 147,43; Compile All 216,90; Off-line Simulation 609,103; save prompt No 687,411.

**Windows file dialogs**: click the File name box, `simkit paste "<full path>" --enter`. They open in the last-used
folder, which may be the user's original project: always paste a full path.

## 8. Known results and gaps (2026-12-08)

- V13 sim build: compile 0/0, download OK except 0200.0093 + password sync (simulator only), `sim_test.py` ALL PASSED,
  u12 not-fitted ALL PASS, u12 fitted ALL PASS (24 checks, with `m_xVacLineFitted` written TRUE online).
- Afterwards the real V13 was downloaded again (05:05), so the simulator holds the machine build.
- Next (not started): 3D simulation in Open Industry Project against this simulator, `code\projects\godot\OIP_SIM_PLAN.md`.
- HMI (sim copy): line runs in Auto with the conveyor lamps lit, index steps and pocket count move on screen 2, bag
  maker cycle step on screen 3, jog hold works, E-stop lamp follows X0.0 / M400.
- QET: cross-references resolve and the jump works (checked by the user); A4 PDF printed.

## 4b. Emulator: switching screens by PLC register (Atlantis Silo, 2026-12-15)

- DIAScreen > Project tab > **Off-line Simulation** (608,95) opens the emulator without closing the project. Close it
  afterwards with `CloseMainWindow` on HMIApp (PowerShell `(Get-Process HMIApp).CloseMainWindow()`). `simkit front hmiapp`
  restores the window if the pane hides it.
- If the project has a Control Block (Configuration > Control Status Block > Control Block, Atlantis: Screen No. =
  D700), writing a screen number to that register switches the emulator's screen (`plc_write D700 <n>`, target sim).
  The write must differ from the current value. This reaches screens that no Goto button leads to.
- Alarm pop-ups: every alarm of the old Atlantis project has `AlarmScreenID=5`, so with bits set the emulator sits on
  screen 5. The alarm bits are read from D800.. which the sim's running program rewrites at once (D800 = 2045 on the
  bag maker build), so they cannot be cleared; use D700 instead.
- Set a text register: Character Display = 2 chars per word, first char in the LOW byte (`'MA'` = 77 + 65*256).
- Maintained buttons: `simkit hmi-shot out.png --tap X Y`, then `simkit read M411`; the second tap switches it off.
- The simulator may be running a different program (here the bag maker). Write only the registers the test needs,
  note the originals first and put them back.

### 4c. Table scrolling and recipe load on the emulator (Atlantis Silo, 2026-12-15)
- Alarm History Table scroll: the table's "Scroll Control Address" (`$1100`) is the top row; Increment / Decrement buttons on the same word
  page it. Make enough rows first: rewrite D801 (alarm bits) 0 -> 2047 a few times (the bag-maker program overwrites some bits). Show the
  screen fresh by writing D700 = 9 then 12 (an alarm pop-up covers the page when a new alarm arrives; re-writing D700 clears it).
  Decrement ignores a press that would go below its limit (no clamp to 0).
- Recipe: on the Material screen tap SELECT RECIPE (126,149), keypad digits at row y=256 (1,2,3 at x=311,411,511), ENT at (661,461),
  LOAD RECIPE at (126,507). It fills the silo text registers D710 / D730 / D750 / D770 (12 words each): zero them again afterwards
  (`simkit.py read` the 4 blocks, `plc_write` 0 to the non-zero words).
- ACK All Alarm (internal bit `$1000.1`) cannot be seen from outside the emulator: the list does not change.
- Table scroll test method that works: ~60 rows (11 x D801 0 -> 2047), `simkit.py front hmiapp`, then tap PREV (282,560) / NEXT (442,560)
  with 4 s waits and read the scroll-bar thumb top at x=762 from each hmi-shot (thumb 151 = top, 382 = end for 60 rows). Do NOT take a
  computer-use screenshot between taps: it hides hmiapp and the next hmi-shot comes out black or the tap misses.

### 4d. Security login on the emulator (Atlantis Silo, 2026-12-17)
- Off-line Simulation runs without the AS200 sim: answer **Yes** to "offline analog communication channel is not
  started ... Continue?". Login needs no PLC.
- The emulator (HMIApp) must be granted to computer-use separately ("HMIApp.exe"); its HMI 0,0 is at screen 171,60.
- Tap an element locked to a level while logged out: a Login box opens. Tap Account / Password: an on-screen
  keyboard opens (digit 1 at screen 238,307, ENT 1092,525); then OK (868,473). Use only the project's default test
  accounts (`nn` / `nnnnnnnn`), never real passwords. "Logout when time out" (1 min on Silo) logs out after ~1 min idle.
