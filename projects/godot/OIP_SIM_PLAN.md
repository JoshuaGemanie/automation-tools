# Simulating the PLC projects in Open Industry Project (OIP): plan in progress

Started 2026-12-08. **Status: brainstorm, nothing built yet.** The next step is the connection test in section 4.
**Read [OIP_GUIDE.md](OIP_GUIDE.md) first**: the new OIP, its MCP tools, and the current status.

## 1. Goal (user, 2026-12-08)

Prove the PLC program before going to site. The first project is the Malelane bag maker line (V13, AS228R-A).

`Sim_Line` plus `Sim_IO\sim_test.py` already prove the logic and the handshakes on the AS200 simulator (all tests
pass, see `code\projects\HMI_dpa_work\README.md` §9). OIP adds what those can't show: real product moving. That means:
- conveyors run from the real Y outputs;
- product breaks real sensor beams;
- the gaps between products;
- the flap/pocket index conveyor;
- the drop sensor (X1.6), which only blinks as product falls past it.

**Rule:** OIP writes values, so it must only ever point at the simulator (`127.0.0.1:10002`), never at the real
PLC (`192.168.1.5`).

## 2. What is on this PC

| What | Where |
|---|---|
| **New OIP (in use from 2026-12-08), source** | `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\OIP\Open-Industry-Project-main\Open-Industry-Project-main` (Node 24 web app; `npm ci` not run yet). Agent skills in `.claude\skills\` (build-a-line, make-a-part, verify, contributing); rules in `AGENTS.md` |
| **New OIP desktop app** (needed for any PLC link and for MCP) | `C:\Users\DELL\AppData\Local\Programs\open-industry-project\Open Industry Project.exe` |
| Old OIP versions and projects (4.7-beta1, 4.7-dev2, dev3, repo copies, the old `code\projects\godot\default_project`, Lotus sim, Atlantis zips, AppData Oip) | moved 2026-12-08 to `C:\Users\DELL\OneDrive - TechnoServe\OIP_old_versions` (`MOVED_FROM.txt` lists the original place of each) |
| Godot 4.6.1 mono + a digital twin course (CODESYS examples) | `C:\Users\DELL\Documents\godot digital twin course` |
| Delta AS200 Modbus map for OIP (corrected 2026-12-04) | `C:\Users\DELL\OneDrive - TechnoServe\OIP_old_versions\OIP_v4.7-beta1\Delta_AS200_Modbus_Tag_Reference.pdf` |
| OIP projects in Godot user data | `%APPDATA%\Godot\app_userdata\` (Digital Twin Course, others) |

### The new OIP is a different program (read 2026-12-08)

It is no longer Godot. It runs in a browser or as a desktop app (Electron), and has:
- **a built-in PLC** (IEC 61131-3 Structured Text and ladder), so a line can be tested with no external PLC;
- **project tests**: JSON tests run headless with `npm run test-project -- <folder>` (exit 1 = a check failed). The
  `build-a-line` skill says how to write tests that fail on a wrong program;
- **MCP tools for Claude** while the desktop app is open: `claude mcp add --transport http oip http://127.0.0.1:5189/mcp`;
- **PLC links** in the desktop app (Simulation > Controller Properties > Runs on: an external PLC).

Parts are wired by I/O address (`%IX0.0` input to the PLC, `%QX0.0` output from it) instead of the old
`co`/`di`/`hr` tag names. For Modbus TCP there are two ways round:

| Mode | Who polls | Mapping |
|---|---|---|
| serve (guide `guides/modbus`) | the PLC is the Modbus master and polls OIP on port 5020 | `%IXb.n` = discrete input 8b+n, `%QXb.n` = coil 8b+n, `%IWn` / `%QWn` = input / holding register n |
| poll (`src/core/io/externalIo.ts`) | OIP is the client and polls the PLC's Modbus server | OIP **writes holding registers** (FC16) for `%I` and **reads input registers** (FC4) for `%Q`. `%IXb.n` = holding register b>>1, bit (b&1)*8+n; `%IWn` = holding register n; `%QXb.n` / `%QWn` = input register b>>1 / n. A register base can offset each block |

For the AS200 simulator the **poll** mode is the one to try, since the simulator already serves Modbus on
127.0.0.1:10002. On Delta, holding register n is Dn, so OIP's inputs would land in D words. That is also why the
old plan's M400 input bits don't fit this mode: the sim build would read its inputs from D-word bits instead.
**Unknown:** whether the AS200 answers FC4 (read input registers), and which Delta area FC4 maps to. OIP reads every
PLC output that way, so this decides whether poll mode works at all.

## 3. The catch: inputs

The AS200 simulator refuses X inputs written over Modbus. So OIP sensors can't drive X directly. They must write
the **sim build's M bits** (X0.n -> M400+n, X1.n -> M416+n; the build steps are in
`C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\SimTestKit\SIM_TEST_GUIDE.md` §2). Expected OIP tag names, using the Modbus map in
`code\tools\delta-mcp\README.md`. **Not yet tested:** whether OIP counts from 0 like this.

| PLC | Modbus | OIP tag name |
|---|---|---|
| M400 (sim input for X0.0) | coil 400 | `co400` |
| Y0.4 (VFD2 run) | coil 0xA000 + 4 = 40964 | `co40964` |
| Yw.b | coil 40960 + 16w + b | `co<n>` |
| D800 | holding register 800 | `hr800` |
| X (read only) | discrete input 0x6000 + 16w + b = 24576 + 16w + b | `di<n>` |

## 4. Next step: connection test (user: "we need to test using OIP first")

Before choosing how to build it, prove OIP and the AS200 simulator can talk. **Ask before using the mouse.** Work on
a copy of an OIP project.

> **Steps 2-5 below were written for the old Godot OIP** (Comms panel, `co`/`hr` tags). With the new OIP, first
> check whether the AS200 simulator answers FC4 (read input registers) and what it returns. Then set up poll mode
> (section 2), using a D-word block for the inputs and whatever FC4 reaches for the outputs. If FC4 isn't usable,
> the fallbacks are serve mode, which needs the AS200 to act as a Modbus master (not checked on the simulator),
> or running a copy of the logic in OIP's built-in PLC.

1. On the simulator, run a build where the inputs sit on M bits (the V13 sim copy
   `C:\Users\DELL\Documents\DIATag_Test\BagMachineV13_Sim`). The simulator currently runs the real V13, so download
   the sim copy again (guide §2 step 7). Leave `Sim_Line` active for this test, or untick it if OIP should own the
   inputs.
2. In OIP: new scene, one Tag Group: `modbus_tcp`, gateway `127.0.0.1:10002` (check whether the port goes in the
   gateway field), path / unit id 1, polling 50-100 ms. Tick Enable Comms.
3. **Write test:** a Push Button with tag `co400`. Press it in OIP, then read M400 with
   `simkit.py read M400` or delta `plc_read`.
4. **Read test:** a Stack Light or Motor/Belt Conveyor on a Y coil, e.g. `co40964` (Y0.4). Jog it from the PLC side,
   e.g. write the CV jog M bit on `sim`, and watch the conveyor in OIP.
5. Write down what worked: the tag number base (0 or 1), the gateway/port format, how fast it reacts, and whether
   OIP and the DIAScreen emulator can use the simulator at the same time.

## 5. Ways to build it (to choose after the test)

| Way | What | Trade-off |
|---|---|---|
| A. Everything in OIP | OIP replaces Sim_Line: conveyors, sensors, and the Ishida and bag maker as scripted machines in Godot | All the machine behaviour in one place; but the tested Ishida/bag maker behaviour must be rewritten and re-tested. Biggest job |
| B. Whole line to scale | Like A, with all 11 conveyors, X-ray and checkweigher at real lengths and speeds | Most faithful; needs site measurements; most effort goes into simple run/stop conveyors |
| **C. Split (recommended)** | OIP owns the physical part: conveyors driven by Y outputs, product, the flap/pocket index conveyor, drop sensor, E-stop and buttons. Sim_Line keeps the Ishida and bag maker handshakes (already tested) | Reuses what is proven, puts new work where only a physical model finds faults. Needs an ownership list so OIP and Sim_Line never write the same M bit (Sim_Line gets a switch to leave OIP's inputs alone) |

In stages: the bag maker infeed first (index conveyor, Ishida dump, drop, bag maker), where the program's risk is;
then the line conveyors. Generate OIP tag names from `GVL_ALL_SIM.csv` so each OIP part carries its PLC tag name.
OIP has no flap/pocket conveyor part: plan a custom part, or approximate it with a belt conveyor and blade stops.

After the choice: write the design (brainstorming), then the plan (writing-plans).

## 6. Open questions

- Which of A/B/C? (C recommended; the user wanted the connection test first.)
- Do the conveyor lengths and speeds matter for the first version, or is a schematic layout enough?
- Should OIP runs be scripted and checked like `sim_test.py` (read the counters D30-D37), or watched by eye?
