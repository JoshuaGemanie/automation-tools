---
name: automation-tools
description: Use for any Delta DIADesigner (AS PLC), DIAScreen (DOP HMI), QElectroTech drawing, Stitch-to-DIAScreen or Open Industry Project (OIP) job. Says where this plugin's guides, scripts and prompt cards are and how to run them on this PC.
---

# Automation tools (shared plugin)

This plugin is a copy of one engineer's tool folders. The guides were written on their PC, so they name paths
that do not exist here. Map them like this. The plugin root is two folders above this SKILL.md.

| Guide says | On this PC |
|---|---|
| `bin\X`, `code\tools\X`, `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\X` | `<plugin root>\tools\X` |
| `code\projects\Template\...`, `code\projects\godot\OIP_*.md` | `<plugin root>\projects\...` (only the guides and DeskCheck were shared, not the client projects) |
| `C:\Users\DELL\QET_Library` | `<plugin root>\QET_Library` |
| `C:\Users\DELL\QET_Automation` | `%USERPROFILE%\QET_Automation`, cloned from GitHub (see the plugin README) |
| `%LOCALAPPDATA%\delta-mcp\venv\Scripts\python.exe` | `%LOCALAPPDATA%\automation-tools\venv\Scripts\python.exe` |

Any guide line about project status, the "Malelane" PLC at 192.168.1.5, or a client project folder is about the
other engineer's work, not this user's. Ask the user for their own PLC address and projects.

## Start here
1. `tools\AgentPrompts\README.md`: one card per area (PLC, HMI, servo, live view/sim, QET, OIP, atlantis) with
   the files to read first and the rules. Pick the card for the job and follow it.
2. `tools\TOOLS_INDEX.md`: every guide, by software.
3. PLC code rules: `projects\Template\CLAUDE.md` and `projects\Template\DELTA_MCP_GUIDE.md`.

## MCP servers in this plugin
- `delta`: check .st/.csv, compile errors, read/write the AS200 simulator, read a real PLC. Writes to a real PLC
  are always refused. Its targets come from the plugin's `plc_targets` setting.
- `atlantis`: one signal list across PLC tags, CSVs, DIAScreen .dpa bindings, sim values and drawing I/O.
- `qet`: QElectroTech projects. Uses the qet_mcp.py installed with QElectroTech (same build needed).
- `oip`: only answers while the Open Industry Project app is running (127.0.0.1:5189). The OIP program itself is
  not in this plugin.

If `delta` or `atlantis` fails to start, the user has not run `setup.ps1` in the plugin folder yet.

## Running the scripts
Run tool scripts with `%LOCALAPPDATA%\automation-tools\venv\Scripts\python.exe` (setup.ps1 installs their
packages there). Some scripts still hold a `C:\Users\DELL\...` path near the top (DIAScreenAuto, StitchtoDIA,
editor and SimTestKit paths). When one fails on that, change the path to the matching folder above, or pass it as
an environment variable where the script reads one (for example `DIASCREEN_AUTO`). Never edit the user's
DIADesigner or DIAScreen originals: work on copies (DIADesigner autosaves the open project).
