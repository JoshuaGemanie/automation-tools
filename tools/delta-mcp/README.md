# delta-mcp

MCP server for Delta AS-series PLCs programmed in DIADesigner. It gives Claude two sets of tools:

- **Programming checks.** It reads the `.st` bodies and `.csv` variable tables in a project folder, the same files you import by hand. It finds import and compile problems before DIADesigner does, and it explains compile errors.
- **Live PLC over Modbus TCP.** It reads and writes values using Delta names (`X1.6`, `M216`, `D800`, `D6:DINT`) or your tag names. It can only write addresses you have allowed.

DIADesigner stores its programs encrypted, so no tool can read or change the code in a project or compile it. These tools work on the files you import. The one part of a saved project that is plain text is its global tag list, and `compare_project_tags` reads it (see below).

## Tools

| Tool | What it does |
|---|---|
| `check_project(folder)` | Checks every `.st` and CSV in a folder (details below) |
| `check_file(path)` | The same check for one file |
| `explain_compile_error(message, st_file?, line?)` | Looks up the error, shows the code at the line, and shows nearby checker findings |
| `remember_compile_error(...)` | Saves a solved error to `src/delta_mcp/data/known_errors.json` |
| `import_order(folder)` | The order to import a folder's files: DUT → FBs → IO → GVL → locals → bodies |
| `find_tags(folder, query)` | Searches tags by name, address or comment |
| `free_addresses(folder, "M"/"D")` | Lists the next unused M or D addresses |
| `compare_fb_copies(root)` | Finds FB copies that differ between folders (the usual cause of 0500.0203) |
| `compare_project_tags(project_path, folder)` | Compares the global tags in a saved DIADesigner project with the folder's global CSVs (details below) |
| `plc_status()` | Shows the connection and allow-list, and runs a live check (SM400 should read ON, SM401 OFF) |
| `plc_read([...])` | Reads addresses: `X1.6 Y2.4 M216 SM402 D800 D800.3 D6:DINT D10:REAL T4 T4:WORD` |
| `plc_read_tags(folder, [names])` | Reads tags by name, using the address and type in the CSVs |
| `plc_write(address, value)` | Writes one M bit or D register, only if it is in the allow-list |

### What `check_project` checks

- **CSV format:** header, column count, unquoted commas in comments, non-ASCII characters, line endings
- **Addresses:** bad addresses, and types that don't fit the address
- **Clashes:** two tags on the same address, including the second register of a DINT
- **Undeclared names in ST:** reported with the closest declared name
- **Function block rules:** a TIMER or an FB instance inside an FB, and an FB that uses a T timer directly while having more than one instance
- **Timers:** T timers shared between programs or FBs
- **Off-block:** outputs missing from the all-outputs-off block
- **Your house rules:** `hmi_` tags in a local table, global CSVs not yet in the one global table `GVL_ALL.csv` (info, since 2026-12-07), naming-standard prefixes, and SM404–407 (clock pulses on the AS) used as a reset

### What `compare_project_tags` compares

A DIADesigner project folder (the one with the `.diade`) is almost all encrypted: the programs are in `Controller_1.prog`, an AES-encrypted zip, and `.diade`, `.mt`, `.diahwcfg`, `.diabak` and POU `*.EXPORT` files are encrypted too. The exception is `DiaTag\<id>.xml`, where DIADesigner writes the global tag tables (INPUTS, OUTPUTS, GVL_HMI, Default_Tag_Table) with each tag's address, type and comment.

`compare_project_tags` checks that list against the global CSVs (`INPUTS*`, `OUTPUTS*`, `IO_*`, `GVL_*`) of an import folder:

- **not_in_project:** CSV tags the project doesn't have, grouped by CSV file. A whole `_Added` file listed here was never imported.
- **not_in_csvs:** project tags with no CSV row
- **renamed:** same address, different name
- **address_differs / type_differs / comment_differs**

Tags with no fixed address show as `W5000`, `W5001.0`, … in the tag file. The AS has no W device, so the tool treats them as "no address". Local variables and program code can't be compared. The tag file isn't rewritten on every save; the result says so when it is older than the `.diade`.

## Modbus address map

From Delta AS Series Operation Manual Appendix B.1. Addresses start at 0. 32-bit values are stored low word first.

| Device | Modbus table | Start |
|---|---|---|
| M0–M8191 | coil | 0x0000 |
| SM0–SM4095 | coil | 0x4000 |
| S0–S2047 | coil | 0x5000 |
| X0.0–X63.15 | discrete input | 0x6000 + 16·word + bit |
| Y0.0–Y63.15 | coil | 0xA000 + 16·word + bit |
| T0–T511 bit / value | coil / holding | 0xE000 |
| C0–C511 bit / value | coil / holding | 0xF000 |
| D0–D29999 | holding | 0x0000 |

This map was checked on 2026-12-04 against DIADesigner's AS200 simulator running the Bag Maker program. SM400 read ON and SM401 OFF. The D registers held GVL_HMI's starting values. D800, D801, M260 and Y0.0 matched the alarm logic. With X1.6 forced ON in the simulator, the only X bit on was discrete input 0x6016 (0x6000 + 16×1 + 6).

The OIP sheet (`Delta_AS200_Modbus_Tag_Reference.pdf`) gives T0 as coil 256 and C0 as coil 384. On the simulator those coils are M256 and M384: M260 there is your fault icon. Use T4 and T4:WORD in this tool instead.

Run `plc_status` the first time you connect to a real PLC. If SM400 doesn't read ON and SM401 OFF while the PLC is in RUN, don't trust the other reads.

On 2026-12-05 the real PLC (`plc`, 192.168.1.5, Malelane bag maker line) was read over Ethernet for the first time: SM400 ON, SM401 OFF, and the X/Y bits matched the field (E-stop X0.0 healthy, VSD1-8 status ON, Tripped lamp Y0.0 ON).

## Settings

The server is registered in Claude Code at user level (`claude mcp get delta`). It runs from `%LOCALAPPDATA%\delta-mcp\venv`, outside OneDrive. These environment variables set it up:

| Variable | Now set to | Meaning |
|---|---|---|
| `DELTA_TARGETS` | `sim=127.0.0.1:10002,plc=192.168.1.5:502` | Named PLCs (`name=host:port[/unit]`). `sim` is DIADesigner's AS200 simulator. |
| `DELTA_DEFAULT_TARGET` | `sim` | Used when a tool gets no `target` |
| `DELTA_WRITE_ALLOW_SIM` | `M0-M8191,D0-D29999` | The simulator can be written freely |
| `DELTA_WRITE_ALLOW_PLC` | *(empty = read only)* | The real machine. Add ranges, e.g. `M200-M299`, only when wanted. |
| `DELTA_PLC_TIMEOUT` | 2 | Seconds |

Even if an allow-list says otherwise, X, Y, SM, S, T, C and D-bits are never written. Only M bits and whole D registers can be.

To change a setting, remove the server and add it again:

```
claude mcp remove delta -s user
claude mcp add delta --scope user -e "DELTA_TARGETS=sim=127.0.0.1:10002,plc=192.168.1.5:502" -e DELTA_DEFAULT_TARGET=sim -e "DELTA_WRITE_ALLOW_SIM=M0-M8191,D0-D29999" -e DELTA_WRITE_ALLOW_PLC= -- %LOCALAPPDATA%\delta-mcp\venv\Scripts\python.exe -m delta_mcp
```

## Development

```
%LOCALAPPDATA%\delta-mcp\venv\Scripts\python.exe -m pip install -e .[dev]
%LOCALAPPDATA%\delta-mcp\venv\Scripts\python.exe -m pytest -q
```

The tests include a Modbus TCP round-trip against a local test server and a run on the real `Template/Conveyor_Ishida_BagMaker` folder.
