# 1. Delta PLC programming (DIADesigner)

Structured Text bodies (`.st`) and CSV tag tables for AS200/AS300 PLCs. The agent writes and checks the files.
**You** import them into DIADesigner and compile: DIADesigner stores programs encrypted, so no agent can compile.

## Check first

- The `delta` MCP is on: in the chat, `/mcp` lists `delta`. Tools are called `mcp__delta__...`.
- Which project and which version (e.g. Malelane bag maker V13, in SharePoint `Malelane\plc`).

## Read first, in order

| # | File | Why |
|---|---|---|
| 1 | `code\projects\Template\CLAUDE.md` | Template rules: CSV format, Auto/Manual/Wash/E-stop logic, naming standard |
| 2 | `code\projects\Template\DELTA_MCP_GUIDE.md` | `check_project`, compile errors, comparing the project with the CSVs, address map |
| 3 | The project's latest update note, e.g. `code\projects\Template\Conveyor_Ishida_BagMaker\Update16_IshidaDumpDuringIndex.md` | What changed last and how it was migrated |
| 4 | When the index conveyor FB changes: `code\projects\Template\Conveyor_Ishida_BagMaker\DeskCheck\README.md` | Run the 36-case desk check before handing over |

Other projects: `code\projects\Template\Test_InfeedIndex\Test_InfeedIndex_Guide.md`, `code\projects\4head\4HEAD_PROJECT.md`,
`bin\Indexer 4Head FB\README.md`. Servo: card 3.

## Prompts to copy

**A change to the bag maker program:**
> PLC session. Read `code\projects\Template\CLAUDE.md`, `code\projects\Template\DELTA_MCP_GUIDE.md` and the latest
> `Update*.md` in `code\projects\Template\Conveyor_Ishida_BagMaker`.
> Task: <the change>. Write it as the next update note (UpdateNN_<name>.md) with the migration steps in import
> order. Run `check_project` and fix every error before handing over.

**A compile error:**
> PLC session. Read `code\projects\Template\DELTA_MCP_GUIDE.md`. DIADesigner gives this error in <file>.st line <n>:
> `<paste the error>`. Explain it with `explain_compile_error` and fix it. If the fix is new, save it with
> `remember_compile_error`.

**Before starting on a version / after importing:**
> Run `compare_project_tags` on <DIADesigner project folder> against <CSV folder>. List every difference and ask
> me which side is right. Don't change anything yet.

**New project from the template:**
> PLC session. Read `code\projects\Template\CLAUDE.md`. New machine: <describe it, the I/O list>. Make the ST and one
> `GVL_ALL.csv` (one global table) from the template. `check_project` clean.

## Rules

- **One global table:** all globals (I/O and `hmi_` tags) go in `Default_Tag_Table`, imported from one
  `GVL_ALL.csv` (since 2026-12-07; older projects had INPUTS / OUTPUTS / GVL_HMI).
- `check_project` before every hand-over. A clean check means "no known problems", not "it compiles".
- When the project and the CSVs disagree, ask which is right. You also edit in DIADesigner.
- Never open the original project for testing: copy it first (autosave). See card 4.

## End of chat

> Update the update note and `Template\CLAUDE.md` if a rule changed; add new files to TOOLS_INDEX.md.
