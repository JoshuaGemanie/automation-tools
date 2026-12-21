# 5. Electrical drawings (QElectroTech)

`QET_Automation` builds QET projects (`project.qet`) from CSV files: `circuits.csv` (one row per circuit) and
`io.csv` (one row per PLC signal). There is no MCP: the agent runs the `qet` commands and Python scripts.

## Check first

- Is the project open in QET? If yes, it must be **closed** before a script writes it.
- Which project folder: `C:\Users\DELL\QET_Automation\projects\<name>\` (Malelane: `malelane_bagmaker`).

## Read first, in order

| # | File | Why |
|---|---|---|
| 1 | `C:\Users\DELL\QET_Automation\PROJECT_SUMMARY_FOR_CLAUDE.md` | **Give this first in every drawing chat.** How a project is made, working rules, drawing style, QET file facts, the joins with PLC/HMI |
| 2 | `C:\Users\DELL\QET_Automation\README.md` | The `qet` commands and CSV columns |
| 3 | `C:\Users\DELL\QET_Automation\TODO.md` | The next job |
| 4 | For a part or library job: `LIBRARY_PROGRESS.md` ("Start here"), `C:\Users\DELL\QET_Library\GUIDE.md` | Adding or checking parts |
| 5 | The project's `README.md` / `REPORT.md` | That project's state and warnings |

Why it looks the way it does: `DECISIONS.md`.

## Prompts to copy

**A new panel from a description:**
> Drawing session. Read `C:\Users\DELL\QET_Automation\PROJECT_SUMMARY_FOR_CLAUDE.md`, then
> `docs\ai_prompt.md`. New panel: <motors, drives, PLC, door devices, I/O>. Ask me for anything missing.
> Never estimate a rating. Make the project as `projects\<name>`, build it, render it, show me the pages.

**A new part:**
> Library session. Read `PROJECT_SUMMARY_FOR_CLAUDE.md` and `docs\part_prompt.md`. New part: <make, model, the
> datasheet link>. Add it to the library and check it renders.

**A change to a project I edited by hand:**
> Drawing session. Read `PROJECT_SUMMARY_FOR_CLAUDE.md` ("Hand-edited projects"). Project <name> has been
> edited in QET. Make <the change> in place with a small script; no rebuild. Back up first. I'll close QET.

**Malelane drawings:**
> Drawing session. Read `PROJECT_SUMMARY_FOR_CLAUDE.md` and `projects\malelane_bagmaker\README.md`. Task: <…>.

## Rules

- **Never estimate a value.** Every rating and order number needs a source. Looked-up values stay "unverified"
  until you check them.
- Don't drive or screenshot your QET window. Never overwrite your own files (`Edited_*`, `weigher_demo/project.qet`).
- Test builds go in `projects\zz_*`, then get deleted. `qet sheet new` switches `current_project.txt`: save it and
  put it back.
- Check by building and rendering (`render.py`). The final check is the PDF that you export from QET (A4, landscape).
- Keep each file's line endings (most `.py` are CRLF).
- Explain results in drawing terms (pages, tags, wires), not code terms.

## End of chat

> Update `TODO.md`, the project's README/REPORT, and `PROJECT_SUMMARY_FOR_CLAUDE.md` if a rule changed. Commit on a
> branch if I ask; don't push.
