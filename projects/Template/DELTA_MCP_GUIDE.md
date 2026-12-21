# The `delta` MCP server: how to use it when writing PLC code

You write the Delta AS-series PLC code (DIADesigner Structured Text bodies and CSV variable tables) for this project. The `delta` MCP server checks those files before the user imports them, explains DIADesigner compile errors, and reads or writes the PLC or its simulator over Modbus TCP.

Its source is `../delta-mcp/` (README there). It is registered for every Claude Code project on this PC. The tools are named `mcp__delta__<tool>`. If you don't see them, the session started before the server was added: ask the user to run `/mcp` or restart Claude Code.

## The rules that matter

1. **Run `check_project` on the project folder before you hand over new or changed `.st`/`.csv` files.** Fix every `error`. Fix each `warning` or explain why it's intended. `info` is style, so fix it in new code but leave established tags alone.
2. **When the user pastes a DIADesigner compile error**, call `explain_compile_error` with the message. Give it the `.st` file and line too if the error names them. When you solve an error it didn't know, call `remember_compile_error` so the next session knows the fix.
3. **Never call `plc_write` on target `plc` (the real machine)** unless the user asked for that exact write in this conversation. It is read-only by default anyway.
4. The server can't compile the DIADesigner project or read its code: DIADesigner stores the programs encrypted (also the POU `.EXPORT` files). Importing and compiling are still the user's manual steps. Only the project's global tag list is readable, through `compare_project_tags`. A clean `check_project` means "no problems the checker knows about", not "it compiles".
5. **Run `compare_project_tags` before you start on a project version and after the user imports.** When the project and the CSVs disagree, ask the user which is right. Don't assume the CSVs are: the user also edits in DIADesigner (see "Checking a saved project against the CSVs" below).

## Programming tools

The paths are the project folder or file, e.g. `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\projects\Template\Conveyor_Ishida_BagMaker`.

| Tool | When to use it |
|---|---|
| `check_project(folder)` | Before every handover. It checks every body and table in the folder (list below). |
| `check_file(path)` | Quick check of one `.st` or `.csv`. Its folder supplies the other tables. |
| `import_order(folder)` | Writing the import steps for the user: DUT → FBs + `_Vars.csv` → INPUTS/OUTPUTS/IO_ → GVL_ → program locals → bodies |
| `explain_compile_error(message, st_file?, line?)` | Any DIADesigner error. It returns the known cause and fix, the code around the line, and checker findings within 3 lines. |
| `remember_compile_error(code, pattern, title, cause, fix)` | After solving a new error. `pattern` is a regex that matches the message text. |
| `find_tags(folder, query)` | "What's on M216?", "which tag is X1.6?", "anything about bag maker?" It searches names, addresses and comments. |
| `free_addresses(folder, "M" or "D", start?, end?, count?)` | Before you give a new tag an address. It counts CSV tags, the second word of a DINT/REAL, and devices used directly in bodies (D800.3, T0). |
| `compare_fb_copies(root)` | After changing a master FB, and on error 0500.0203. It lists FB_*.st / FB_*_Vars.csv / E_*.st copies whose content differs between folders, newest first. |
| `compare_project_tags(project_path, folder)` | Before starting on a project version, after the user imports, and when a compile error names an unknown tag. It compares the global tags in the saved DIADesigner project with the folder's global CSVs. See "Checking a saved project against the CSVs" below. |

### What `check_project` checks

- **CSV format:** header exactly `Class,Identifiers,Address,Type,Initial Value,Comment`, 6 columns (a comment with a comma must be in double quotes), ASCII only, no BOM, CRLF line endings.
- **Addresses:** valid AS ranges, and types that fit the address (BOOL on X/Y/M or a D-bit, INT/WORD/DINT/REAL on D, TIMER on T).
- **Clashes:** two tags on the same device, including the second register of a DINT/REAL. Also the same tag with different addresses in two files, usually a stale `_Added` file.
- **ST bodies:** every name must be declared in a table the program can see, be a DUT/enum, a Delta device (`X1.6`, `M216`, `D800.3`, `T0`, `SM402`), a keyword or a Delta instruction. Undeclared names come with the closest declared name ("did you mean …").
- **Blocks and comments:** an IF/CASE/FOR without its END, or a `(*` comment never closed.
- **FB rules:** a TIMER in an FB's table (0500.1001), an FB that contains itself (0500.1101), and an FB that uses a T device directly while having more than one instance.
- **Timers:** the same T device used in more than one place, and `TMR(...)` called on every scan (outside any IF/CASE).
- **All-outputs-off block** (`IF m_xAllOutputsOff THEN`): Y outputs written in the program but not switched off there, and outputs written after it. Lamps/lights/indicators and outputs only ever set `FALSE` are exempt.
- **House rules:** `hmi_` tags in a program's local table (warning `HMI-GVL`), global CSVs not yet in the one global table `GVL_ALL.csv` (info `GLOBAL-ONE`, since 2026-12-07), naming-standard type prefixes (info), and SM404–SM407 (clock pulses) used anywhere.
- **One global table (2026-12-07):** all global tags go in DIADesigner's `Default_Tag_Table`, imported from `GVL_ALL.csv`. `import_order` lists every global CSV under that table.

### How it reads a folder

It follows the conventions in `Template/CLAUDE.md`:

- `INPUTS*`, `OUTPUTS*`, `IO_*` and `GVL_*` CSVs are global.
- `FB_Name.st` pairs with `FB_Name_Vars*.csv`.
- `Name.st` pairs with `Name_*.csv`, e.g. `Main_BagMaker_Local.csv`. In a folder with only one program, any leftover CSV is that program's.
- A `.st` that starts with `TYPE` is a DUT.
- Files with `backup` or ` - Copy` in the name are skipped.
- `_Added*` / `_Renamed` change-set files count as declarations. Their scope warnings are lowered to info.

Name new files to these conventions, or the checker can't pair them.

## Checking a saved project against the CSVs

`check_project` only sees the import files. `compare_project_tags` also looks at what is actually in the DIADesigner project, so it catches files that were never imported and changes the user made directly in DIADesigner.

**Which project.** `project_path` is the DIADesigner project folder (the one holding the `.diade`), or the `.diade` file. The Malelane versions are in `C:\Users\DELL\TechnoServe\Technoserve EEE-Atlantis - Documents\Atlantis\Projects\Malelane\plc\`, one folder per version (`Ishida_To_Index_To_BagMachineV11`, …). Use the newest version unless the user names one, and say which one you compared. `folder` is the import folder, e.g. `Template\Conveyor_Ishida_BagMaker`.

**What it compares.** Only global tags: INPUTS, OUTPUTS, IO_, GVL_ (and the project's Default_Tag_Table). DIADesigner writes these in plain text to `DiaTag\<id>.xml`. Everything else in the project is encrypted, including program bodies, local variables and `.EXPORT` files. Don't try to read or edit those files: open, edit and import only through DIADesigner.

**Reading the result:**

| Field | Meaning | What to do |
|---|---|---|
| `not_in_project` | CSV tags the project doesn't have, grouped by CSV file | A whole `_Added` file listed = that change set was never imported. Tell the user which file to import. |
| `not_in_csvs` | Project tags with no CSV row | Added in DIADesigner by hand, or a CSV row was deleted. Ask before adding or removing anything. |
| `renamed` | Same address, different name | Usually a spare given a real name on one side only |
| `address_differs` | Same tag, different address | Ask the user which is right (see below) |
| `type_differs` | Same tag, different type | Same |
| `comment_differs` | Comment text only | Harmless. Mention it; re-importing the CSV fixes it in the project. |
| `not_compared` | CSV tags without an address | The tag file may leave them out |
| `note` | The tag file is older than the last save | DIADesigner doesn't rewrite it on every save. Recent changes may not show yet. Ask the user to save and run it again. |

An address like `W5000` or `W5001.0` is DIADesigner's internal slot for a tag with no fixed address. The AS has no W device, so the tool shows it as `none (internal W…)` and treats it as equal to an empty CSV address.

**When they disagree, the project may be the right one.** Example from 2026-12-07: V11 had `i_xXray_Signal1` on X0.13 and `i_xVSD10_Status`/`i_xVSD11_Status` with no address. The CSVs said X1.12, X0.13 and X0.14. The user confirmed that V11 was right: the X-ray input moved to X0.13, and VSD10/11 aren't wired yet. To bring the CSVs in line:

1. Fix the main table (`GVL_ALL.csv`; older projects: `INPUTS.CSV`, `OUTPUTS.CSV`, `GVL_HMI.csv`).
2. Also fix every `_Added`/`_Update` change-set file holding the same tag, so a re-import can't bring the old value back.
3. Update the sim copies' comments in `Sim_IO\`. Keep their M addresses unless the user asks.
4. Update the address notes in the `.st` header comment, `*_Explained.html` and the `Update*.md` docs.
5. Back up the old files in a `_backup_vN_before_<change>` folder first.
6. Run `check_project` and `compare_project_tags` again. `address_differs` should be empty.

## Live PLC tools

Targets:

| Target | What it is | Address | Writes |
|---|---|---|---|
| `sim` *(default)* | DIADesigner's AS200 simulator on this PC. The user must have it running with the program downloaded. | 127.0.0.1:10002 | Any M bit or whole D register |
| `plc` | The real machine (Malelane bag maker line), over Ethernet | 192.168.1.5:502 | None (read only). Connected 2026-12-05: SM400/SM401 check passed, X0.0-X1.15 and Y0.0-Y0.11 matched the field. |

| Tool | Use |
|---|---|
| `plc_status(target?)` | First call. It shows each target's connection and allow-list, and checks SM400 = ON / SM401 = OFF. If that check fails, don't trust any reads. |
| `plc_read(addresses, target?)` | Delta names: `X1.6`, `Y2.4`, `M216`, `SM402`, `D800`, `D800.3`, `D4:WORD`, `D6:DINT`, `D10:REAL`, `T4` (done bit), `T4:WORD` (value). D defaults to INT. |
| `plc_read_tags(folder, names, target?)` | Read by tag name. The address and type come from the folder's CSVs. Tags without an address (internal `m_` variables) can't be read over Modbus. |
| `plc_write(address, value, target?)` | One M bit (`TRUE`/`FALSE`/`ON`/`OFF`/`1`/`0`) or one D register (a number, e.g. `D6:DINT`). It reads the value back. X, Y, SM, S, T, C and D-bits are never writable. |

### Watching the real machine

No need to go online in DIADesigner: `plc_status("plc")`, then `plc_read([...], "plc")` or `plc_read_tags(folder, names, "plc")`. Reads only, so it is safe while the line runs. Useful checks:

- Which build is loaded: the sim build reads inputs from M400-M431 (`Sim_IO/INPUTS_SIM.CSV`), the live build from X. If the Tripped lamp Y0.0 is ON while X0.0 (E-stop) is healthy and M400 reads 0, the sim build is still in the PLC.
- VSD health: X0.3-X0.10 = VSD1-8, X0.12 = VSD9 (CV01 incline). OFF = drive faulted, off, or not wired. VSD10/11 status inputs aren't wired yet (no address).
- X-ray ready: X0.13 (TRUE = healthy).
- Line 1 start from the other panel: X0.14 (`i_xLine1Start`, Update 13; ON = run 10, 12, 15).
- Watch an input change: ask the user to press the button or block the sensor, then read again.

### Testing logic in the simulator

Use this when the user wants a sequence checked:

- Read the HMI/status tags with `plc_read_tags`.
- Press an HMI button by writing its M bit on `sim`, e.g. `hmi_xStart`, then read the result. The PLC program may overwrite a written value on its next scan, which is normal for outputs and latched bits.
- Inputs (X) can't be written over Modbus. Ask the user to force them in DIADesigner, or use the project's sim programs (e.g. `Sim_Line`, which replaces `Sim_Ishida`).
- To watch an internal `m_` variable live, it needs an M/D address. Propose that to the user; don't change the tables on your own.
- The full procedure (sim build on a copy of a one-table project, download, `Sim_IO\sim_test.py`, the HMI on the DIAScreen emulator, the mouse/keyboard helper `simkit.py`): `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\SimTestKit\SIM_TEST_GUIDE.md`. DIADesigner autosaves the open project every 5 minutes, so open copies, never the user's own project.

## Address map (verified)

From Delta AS Operation Manual Appendix B.1. Checked on 2026-12-04 on the AS200 simulator running the Bag Maker program: SM400/401, M, D, D-bits and Y0.0 all matched the program. X was confirmed by forcing X1.6 ON, which turned on exactly discrete input 0x6016.

| Device | Modbus | Address |
|---|---|---|
| M0–M8191 | coil | 0 + n |
| SM0–SM4095 | coil | 0x4000 + n |
| X0.0–X63.15 | discrete input | 0x6000 + 16·word + bit |
| Y0.0–Y63.15 | coil | 0xA000 + 16·word + bit |
| D0–D29999 | holding register | 0 + n |
| S, T, C, HC | coil / holding | 0x5000 / 0xE000 / 0xF000 / 0xFC00 (manual only, not tested yet) |

32-bit values (DINT/REAL) are read low word first (D6 low, D7 high), as Delta stores them. This hasn't been checked on the simulator yet.

The user's OIP sheet (`Documents\OIP_v4.7-beta1\Delta_AS200_Modbus_Tag_Reference.pdf`, original kept as `..._original.pdf`) has been corrected. Its old X, T and C rows were wrong.
