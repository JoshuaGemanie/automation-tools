# atlantis_hub

MCP server for the joined signal list: every PLC tag with its address, type, where it appears in the HMI, what the drawings call it, and its live value.

## Tools

| Tool | What it does |
|---|---|
| `signal_list(...)` | Every signal from all sources joined into one row. Returns address, type, comment, which CSV file has it, whether it's in the DIADesigner project, every HMI element that uses it, the QET I/O reference, and live value if requested. |
| `check_signals(...)` | Problem counts (csv_only, project_only, address differs, type differs, HMI unknown address, etc.) and rows that have them. |
| `hmi_bind_preview(dpa, tags)` | What `dpa_cli.py bind-tags` would do to an HMI file without writing it. |

## Sources (give at least one)

- **project:** DIADesigner project folder (holding the `.diade`), the `.diade` file itself, or its `DiaTag\<id>.xml` tag file.
- **folder:** Import CSV folder (the one with `INPUTS*.csv`, `OUTPUTS*.csv`, `GVL_*.csv`).
- **hmi:** DIAScreen `.dpa` file path, or a list of HMI references (for internal use).
- **qet:** QElectroTech I/O list CSV (address, device/tag, function columns), or a list of QET rows (for internal use).

## Example

```
signal_list(
  project="C:/Users/.../Malelane/plc/Ishida_To_Index_To_BagMachineV13",
  folder="C:/Users/.../code/projects/Template/Conveyor_Ishida_BagMaker",
  hmi="C:/Users/.../Malelane/HMI/NewHMI2.dpa",
  qet="C:/Users/.../QET_Automation/projects/malelane_bagmaker/output/io_list.csv",
  problems_only=False,
  live=True
)
```

Returns: a dict with `rows` (each with tag, address, type, comment, table, csv_file, in_project, hmi elements, qet, live_value, problems), `hmi_orphans` (HMI elements with no matching PLC tag), `sources` (metadata), and `notes` (e.g., "Simulator not reachable").

## Notes

- **Live values come from the simulator only** (127.0.0.1:10002, the DIADesigner AS200 simulator). To read the real PLC, use the delta-mcp server's `plc_read` tool.
- **Read only:** nothing here writes a file or a PLC address.
- **Tag case:** input tags are matched case-insensitively; output uses the declared case.
