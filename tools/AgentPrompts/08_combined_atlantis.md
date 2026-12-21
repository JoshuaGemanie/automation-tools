# 8. All tools joined: atlantis_hub (first version)

The start of the "all software at once" method. `atlantis_hub` builds **one signal list** for a machine from:
the DIADesigner project's tags, the import CSVs, the DIAScreen `.dpa`, live simulator values, and (ready, not yet
joined) the QET drawing I/O list. Then a wire number, a PLC tag and an HMI lamp can be checked against each
other.

## Check first

- `atlantis` MCP on (`/mcp`): tools `check_signals`, `signal_list`, `hmi_bind_preview`.
- It reads live values only from the simulator. For the real PLC, use `delta`'s `plc_read` (card 4).

## Read first, in order

| # | File | Why |
|---|---|---|
| 1 | `code\tools\atlantis_hub\reports\2026-12-08_overnight.md` | What exists, how to open the live page, test results, open decisions |
| 2 | `code\tools\atlantis_hub\docs\2026-12-07-combined-tool-design.md` | Why it is built this way |
| 3 | `code\tools\atlantis_hub\docs\2026-12-07-qet-malelane-design.md` | The drawings side |
| 4 | `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\TOOLS_INDEX.md` section 4 | Which tool owns which data |

## Prompts to copy

**Check a machine end to end:**
> Combined check. Read `code\tools\atlantis_hub\reports\2026-12-08_overnight.md`. Run `check_signals` for PLC project
> <folder>, CSVs <folder> and HMI <.dpa>. List the problems grouped by kind, and which tool fixes each (card 1, 2
> or 5).

**A new signal across all tools** (e.g. a new lamp):
> Combined job. Read the cards in `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\AgentPrompts\` for PLC (01), HMI (02) and drawings
> (05). New signal: <name, input/output, what it does>. Plan the change in each tool and show me the plan first.
> Then do the PLC, then the HMI mock-up, then the drawing, one at a time.

## Where this goes next

The method for driving all the software together (one prompt, several MCPs) is not built yet. When it is,
this card and the README become its start page. Until then: **one area per chat**, and use this card only to
check that the areas agree.

## End of chat

> Add what was checked or changed to a new report in `code\tools\atlantis_hub\reports\` and update TOOLS_INDEX.md
> section 4.
