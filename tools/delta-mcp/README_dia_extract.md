# dia_extract.py: dump a DIADesigner project to readable files

Gets the global variable tables, the PROGRAM ST and the compiled function blocks out of a DIADesigner 1.15
(AS series) project in under a second. Work on a **copy** of the project: DIADesigner autosaves the open
project every 5 minutes.

## Run

One manual step in DIADesigner, on the copy: in Project Explorer, right-click **Programming** >
**Export Programs to Text**. If it asks to compile, answer Yes. Save the `.txt` to an ordinary folder
(e.g. `Documents\DIA_Export`). Compiling also writes the global tag file `DiaTag\<id>.xml`.

```powershell
& "$env:LOCALAPPDATA\delta-mcp\venv\Scripts\python.exe" "C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\delta-mcp\dia_extract.py" "<project copy folder>" --text "C:\Users\DELL\Documents\DIA_Export\<project>.txt" --out "C:\Users\DELL\Documents\DIA_Export\out"
```

Without `--text`, you get the globals only, and DIADesigner isn't needed (if the project has been compiled once).
`--selftest` checks the text-export parser.

## Output: `<out>\<project>\`

| File | Contents | Source |
|---|---|---|
| `globals\<table>.csv` | One per global table (Default_Tag_Table, GVL_*, Inputs, Outputs, ...), empty tables too. Import format: `Class,Identifiers,Address,Type,Initial Value,Comment` | `DiaTag\<id>.xml` |
| `programs.st` | All PROGRAM bodies (MAIN, Alarm, ...) in ST, run together in compile order | text export |
| `fb_compiled\P0.il` ... | Each function block as **compiled instruction list** (LD/AND/OUT on V registers), numbered P0, P1, ... | text export |
| `summary.md` | Table counts, block list, every global tag | both |

## What DIADesigner doesn't give out

Checked on 2026-12-17 (copy of `Mpact\Silo\Atlantis\PLC\Upload15122026_two`):

- **Missing everywhere:** POU names, POU local variables (VAR / VAR_INPUT / VAR_OUTPUT / VAR_IN_OUT), initial values, data types (`E_MachineMode`) and the FB ST source.
  - They are stored only in encrypted files: `.diade`, `.diail` and `.diabak` (AES zips), plus `.mt`. `.prog` is the compiled program.
  - POU right-click > Export gives an encrypted `.EXPORT`.
  - `DELTA_MCP_GUIDE.md` says not to decrypt these files.
- **Globals:** the `DiaTag` XML has name, type, address and comment, but no initial value.
  - Tags without a fixed address get an internal W address, which the CSV leaves blank.
  - The XML is written on compile, so it can lag the last save. `summary.md` prints both times.
  - Tags of non-elementary type (enum, FB instance) may not be listed.
- **Which FB is which P block:** this isn't recorded anywhere readable. Match a block by the inputs and outputs it uses.
- **What's still manual:** each FB's ST and local variables come only from DIADesigner itself.
  - Open the POU and copy its body.
  - For the variables, use the variable table's **Export CSV** (seen in the DIADesigner code, not tried).
