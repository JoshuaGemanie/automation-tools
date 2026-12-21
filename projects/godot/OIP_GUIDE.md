# Open Industry Project (OIP): guide and handover

Written 2026-12-08 so the chat can be cleared. Read this first in any session that touches OIP. The simulation
plan (goal, build options A/B/C, open questions) is in [OIP_SIM_PLAN.md](OIP_SIM_PLAN.md).

## 1. Where things stand (2026-12-15)

The bridge link works, the "Malelane infeed" scene runs against the simulator, and the 4-station has gates,
light curtains and a sausage demo cycle. Current state, how to restart it, traps and open items are kept in one
place: **[07_oip.md](../../tools/AgentPrompts/07_oip.md)**. Read that first.

## 2. Rules

- OIP's PLC link points **only at the AS200 simulator** (`127.0.0.1:10002`), **never at the real PLC**
  (`192.168.1.5`).
- **Ask before any mouse or focus step**, including launching or restarting the OIP app. OIP edits through MCP are
  fine: each one is a single undo step the user sees live. **At night, don't ask: act and report.**
- Don't hand-edit OIP scene files. Place parts with `add_part` (`onto`) or `snap_part` (the build-a-line skill).
- Old OIP versions are archived and not used. Work only with the new OIP below.

## 3. What OIP is now

The new OIP is **not Godot**. It runs in a browser or as a desktop app (Electron), and has:
- its own PLC (IEC 61131-3 Structured Text and ladder), so a line can be tested with no external PLC;
- project tests: JSON specs saved with the project, run with `run_test` or headless with `npm run test-project`;
- PLC links (desktop app only): Modbus TCP, OPC UA, EtherNet/IP, S7, SLMP, ADS;
- MCP tools for Claude (desktop app only);
- custom parts through a part SDK, or imported from a model (.glb, STEP).

Parts are wired by I/O address (`%IX0.0` = a sensor going into the PLC, `%QX0.0` = a motor driven by the PLC) or
by a plain tag name used by OIP's own PLC. The old `co400` / `hr800` tag names belong to the old Godot version.

## 4. Where it lives

| What | Where |
|---|---|
| Desktop app (the one to run) | `C:\Users\DELL\AppData\Local\Programs\open-industry-project\Open Industry Project.exe` |
| Source checkout (docs, examples, CLIs) | `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\OIP\Open-Industry-Project-main\Open-Industry-Project-main` (Node 24.14 installed; `npm ci` **not run**, so the CLIs don't work yet) |
| Agent skills | the checkout's `.claude\skills\`: `build-a-line`, `make-a-part`, `verify` (OIP's own code), `contributing` (not needed). They only load in a Claude session started in the checkout. To use them elsewhere, copy the folder to `~/.claude/skills/` |
| Agent rules for the OIP code | the checkout's `AGENTS.md` |
| Docs worth reading | the checkout's `docs\agent-tools.md` (MCP tools), `docs\project-tests.md` (test format), `docs\part-authoring-guide.md` (custom parts), `src\plc\DEVICE-IO.md` (PLC links), `guides\modbus\index.html` |
| Example projects | the checkout's `examples\projects\` (`start-stop-motor`, `jam-detect`, `gantry-motion`) |
| Old versions (archive only) | `C:\Users\DELL\OneDrive - TechnoServe\OIP_old_versions` (`MOVED_FROM.txt` lists the original place of each). The Delta AS200 Modbus PDF is in its `OIP_v4.7-beta1\` |

## 5. The MCP connection

- URL: `http://127.0.0.1:5189/mcp` (Streamable HTTP, no token).
- It only answers while the OIP desktop app is open **and** Settings > Agent connections is on (or Help > Agent
  Connections...). The user turned it on 2026-12-08, and the app remembers the setting.
- Registered in Claude Code: `claude mcp add --transport http oip http://127.0.0.1:5189/mcp` (local scope, this
  `code` folder). Remove with `claude mcp remove oip -s local`.
- Port **5190** is OIP's Live link, not MCP, and needs a token (Settings > Live link).
- Tested 2026-12-08: server "open-industry-project" version 2026.12.5, 64 tools, 38 catalog parts. The open project
  was "Untitled Project" with only a Building.

If the `oip` tools aren't loaded in a session, call the server directly:

```sh
u=http://127.0.0.1:5189/mcp
H=(-H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" -H "MCP-Protocol-Version: 2025-11-25")
curl -s "$u" "${H[@]}" -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"claude-code","version":"0"}}}'
curl -s "$u" "${H[@]}" -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
curl -s "$u" "${H[@]}" -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_scene","arguments":{}}}'
```

No session id is needed. Each answer is JSON, and a tool's result is in `result.content[0].text`.

### The tools, by job

| Job | Tools |
|---|---|
| Start here | `get_guide` (units, conventions, the test format: read it first), `get_context` (what the user has selected, run state) |
| Projects | `list_projects`, `open_project`, `new_project`, `sync_folder` |
| Look at the scene | `get_scene`, `get_part`, `capture_view` (a picture: always look before calling something done) |
| Parts | `list_catalog`, `get_package`, `add_part`, `snap_part`, `update_part`, `delete_parts`, `duplicate_parts` |
| Custom parts | `get_part_sdk`, `get_part_source`, `check_part`, `create_part`, `edit_part_definition`, `import_model`, plus the library and shelf tools |
| Robots | `import_robot`, `solve_robot_pose`, `get_robot_pose` |
| PLC program | `get_program`, `set_program`, `list_pous`, `get_pou`, `set_pou`, `check_program`, `rename_tag`, `set_task` |
| I/O and controllers | `assign_io`, `get_io_list`, `list_controllers`, `assign_controller`, `set_controller`, `run_instance_on` |
| Run | `run`, `stop`, `pause`, `resume`, `step`, `get_tags`, `set_tag`, `force_tag`, `release_forces`, `trace_tags`, `get_cargo` |
| Prove | `get_problems`, `run_test`, `save_test`, `list_tests`, `delete_test` |
| Other | `undo`, `list_tutorials`, `save_tutorial`, `delete_tutorial` |

The 38 catalog parts include belt, roller, flex, curved, spur and turntable conveyors, a chain transfer, diverter,
blade stop, diffuse, laser and colour sensors, a light curtain, vision camera, barcode scanner, push button, stack
light, safety gate, box spawner and despawner, box, pallet, six-axis robot, gantry and AGV. **There is no flap/pocket
conveyor**: that needs a custom part (the make-a-part skill).

### How to build a line (from the build-a-line skill)

1. `get_guide`, then `list_catalog` / `get_package` for the params. A belt is sized by `segments`, not `length`. A
   param that doesn't exist changes nothing and reports nothing.
2. Place parts with `add_part` using `onto`, or `snap_part`. Never compute coordinates. A spawner over a belt that
   starts and stops needs `conveyorId` + `keepSpacing`.
3. Name each tag once, by function. Declare sensors `VAR_INPUT` and commands `VAR_OUTPUT` so `get_problems`
   catches a tag wired the wrong way round. Normally closed inputs (E-stop) read TRUE on scan 1.
4. Write a test that checks what happened physically (boxes passed, nothing on the floor), using time windows
   rather than exact counts. **Prove the test can fail**: withhold the stimulus or break a rung and confirm it
   fails. Keep it with `save_test`.
5. `capture_view` to check what a test can't see (a sensor on the wrong side, a floating model).

## 6. Linking OIP to the AS200 simulator (working, serve mode + bridge)

In the desktop app: Simulation > Controller Properties > Runs on: an external PLC. Modbus TCP works either way round:

| Mode | Who polls | Address mapping |
|---|---|---|
| **poll** (try this first) | OIP is the Modbus client of the simulator at 127.0.0.1:10002 | OIP **writes holding registers** (FC16) for `%I` and **reads input registers** (FC4) for `%Q`. `%IXb.n` = holding register b>>1, bit (b&1)*8+n. `%IWn` = holding register n. `%IDn` = holding registers 2n, 2n+1 (low word first). `%QX` / `%QW` / `%QD` = the same on input registers. A register base can offset each block |
| serve | the PLC is the Modbus master and polls OIP on port 5020 | `%IXb.n` = discrete input 8b+n, `%QXb.n` = coil 8b+n, `%IWn` = input register n, `%QWn` = holding register n |

Delta AS map (`code\tools\delta-mcp\README.md`): holding register n = **Dn**, M = coil 0x0000, X = discrete input
0x6000+16w+b, Y = coil 0xA000+16w+b. So in poll mode OIP's inputs land in **D words**, not the M400+ bits the old
plan used. The sim build would have to read its inputs from D-word bits.

**The open question:** does the AS200 simulator answer **FC4** (read input registers), and which Delta area does
it return? OIP reads every PLC output that way, so this decides whether poll mode works at all. The test is
read-only: one FC4 read of a few registers at 127.0.0.1:10002, compared against `plc_read` of D0 and Y0 on target
`sim`.
- If FC4 works and reaches something the program can write: use poll mode.
- If it doesn't: serve mode (needs the AS200 to act as a Modbus master; not checked on the simulator), or run a
  copy of the logic in OIP's own PLC.

**Result (2026-12-14, read-only):** the simulator answers FC4 **only at 0x8000** (the X input words). Every other
range scanned (0x0000 to 0xFF00, step 0x100) returns exception 2, while FC3 reads D and 0xA000. OIP's poll mode reads
`%Q` with FC4, so it cannot read the program's outputs: **poll mode does not work**. Not tried: serve mode, or a small
bridge script (OIP in serve mode; the script reads the sim's outputs and writes its M400+ input bits). The sim was not
in RUN during the test (SM400 read OFF).

**Bridge built (2026-12-14): [oip_bridge.py](oip_bridge.py)** (run command in its header). In OIP choose "The PLC
polls the simulator" style serve mode, port 5020, then start the bridge and press Play. Tags: `%IXa.b` = sim
M(400+8a+b), so `%IX0.0` = M400 E-stop and `%IX2.0` = M416; sim `Y0.0` = `%QX0.0`, `Y1.0` = `%QX2.0`, `Y2.0` =
`%QX4.0`. Bits with no OIP part read OFF: use `--inputs` to bridge only the ones the scene drives. Tested: self-check,
and one cycle writing the real sim's M bits with a stand-in for OIP. Not tested: against OIP itself, or with the sim
in RUN.

**Scene built (2026-12-14): OIP project "Malelane infeed"** (`Documents\Open Industry Project\Malelane infeed`).
Product belt and flap-marker track (both `%QX0.4` = Y0.4), Ishida portion spawner (`%QX4.3` = Y2.3), flap eye
`%IX2.5`, drop eye `%IX2.6`, and two `user.delayed-response` parts: Ishida ready `%IX2.0`, bag maker busy `%IX2.4`
(on `%QX4.4`). Saved test "plant parts respond" passes 11/11 using a small stand-in program inside OIP.
Simplifications: the pocket pitch (0.4 m, 2 s) and times are Sim_Line's, not site values; the portion lands on the
dump pulse, not when the line selector opens.

**To run it against the real program** (not done yet): in DIADesigner untick Sim_Line's Active tab on the sim-build
copy and download; put the sim in RUN; in OIP set the controller to an external PLC, serve mode, port 5020; start
`oip_bridge.py` (defaults fit this scene); press Play; then give Reset, Auto and Start (M200, D0 = 1, M203, or the
HMI).

**First end-to-end run (2026-12-14):** the dump / READY / index handshake worked for several cycles. Things that broke it:
- `Sim_Line` still in the program (empty its body in the sim copy);
- OIP set to poll instead of serve;
- **the OIP window covered or hidden**: it stops drawing, its sim freezes and short pulses are lost. Keep it visible;
- two bridges running at once (the bridge now refuses to start a second one);
- after a missed dump the program waits forever: Manual, then Auto and Start.
`oip_bridge.py --log` prints every change of the handshake signals.

The bridge also lost the short dump request pulse (`D40` = 0.2 s) because each cycle took ~150 ms. It now writes only changed inputs plus one refresh per cycle; after that: 4 minutes, 59 dumps, no stall, no alarm.

**CAD model that moves with Delta IO (2026-12-14):** FreeCAD model -> GLB with named nodes (`code\projects\freecad_ai\projects\conveyor\export_glb.py`, pivot of each turning node on its axle) -> `import_model` into a part link -> `spinNodes` for drums, a `conveys` box with `finish: 'belt'` for the belt, a BOOL `dir: 'in'` tag to run it. Part `user.conveyor-v1`, run tag `%QX0.4`, test "CAD conveyor runs on CV06 run".

**4-station distribution with 6 gates (2026-12-14):** `code\projects\freecad_ai\projects\4station\export_4station.py` turns the SharePoint STEP `114-Distribution assembly.STEP` (read only) into the whole part (`exports\manifest.json`, `behavior.js`, `assets\*.glb`); copy the three into the OIP project's `parts\user.four-station\` (OIP reloads it, which stops the run). Cylinder barrels and rods use RigLink `aim`, so they tilt as the flap swings. Each gate: open output opens, close output closes, neither holds. Assumed mapping (not confirmed): upper flaps 1/2 = top gate A/B, lower flaps 001/002 = stations 1/3 (the lower hopper under top gate A), 004/003 = stations 2/4, matching `Main_BagMaker.st` Update 25. CAD fixes: one doubled cylinder used once, the two missing cylinders copied from the opposite side. Test "4-station gates follow their open and close outputs". The PLC logic is Update 25, on the simulator since 2026-12-15 (from `Documents\DIATag_Test\conn_20261214_U25_TEST`): in Manual, hold M262/M263 (top A/B) or M264-M267 (stations 1-4) and the PLC moves the gates through the bridge. In DIADesigner, Communication Settings opens with a click on it then Enter.

**Product and curtains on the 4-station (2026-12-14):** the CAD mesh is not solid, so `export_4station.py` adds hidden box plates (`plates()`, from STEP cross sections) for the hoppers, flaps and chutes. The part drops 3 small pieces (`user.small-product`, 40 mm; `feed` param) into the top chute at Play and after each top gate closes. Light curtains where the CAD has its sensor bars write `st1Clear..st4Clear` = `%IX2.7`, `%IX3.0..3.2` -> `M423-M426` = X1.7-X1.10, TRUE = clear, held 0.5 s. The two top flaps share one chute, so whichever opens takes it all to its side (A: stations 1/3, B: 2/4). Test "4-station: product falls to each station and its curtain sees it". A standard Spawner's run tag does not gate on a `%QX` no OIP program drives, hence the feed inside the part.

**Sausages and demo cycle (2026-12-15):** `code\projects\freecad_ai\projects\sausage\make_sausage.py` writes the GLB; part `user.russian-sausage` is a cargo rig (top-level `cargo` in the manifest) with three hidden cylinder colliders and the GLB on a `skin` link. The 4-station's `demo` param (on) cycles stations 1, 3, 2, 4 (4 s each, from 5 s after Play) and feeds 3 sausages per top-gate close; the first gate-open command from the PLC or a test hands the gates back to their tags until Stop. In `export_4station.py` write `%` as `%%` inside `BEHAVIOR`: a single one leaves an empty `behavior.js` and FreeCADCmd still exits 0. Pausing OIP while the bridge is linked latches D800 on the sim (reset M200, then Auto + Start).

- `force_tag` says "The program is not running" with the external PLC link, and the bridge overwrites every `%QX` each cycle: prove outputs with `run_test`.

## 7. Ways to use OIP for the bag maker

1. **Logic inside OIP**: the infeed scene, with a copy of the bag-maker infeed logic in OIP's PLC. Tests the
   physical flow, the gaps and the drop sensor blink. Quickest, but it is a copy, not the real Delta program.
2. **Real program in the loop**: OIP linked to the AS200 simulator (section 6). Proves the real program.
3. **Repeatable tests**: the hand checks in `sim_test.py` become saved OIP tests, rerun after every program change.

Conveyor lengths and speeds from site are not known, so a first model is schematic unless the user supplies them.
