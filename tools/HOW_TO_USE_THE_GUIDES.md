# How to use the guide files (.md)

Written 2026-12-09 for you: how to find the right guide and give it to Claude, so a new chat starts where the
last one stopped.

**For ready-made prompts per software (PLC, HMI, servo, live view, QET, FreeCAD, OIP), see
`C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\AgentPrompts\README.md`.**

## Why the .md files matter

A Claude chat forgets everything when it ends. The .md files are the memory between chats: each one says what a
tool does, the exact commands, what has been tested and what is still open. A new chat that reads the right guide
can carry on without redoing the work. A chat that reads none starts from zero and may guess.

## The three files to know

| File | What it is |
|---|---|
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\TOOLS_INDEX.md` | **The map.** Every guide for Delta PLC, Delta HMI, QElectroTech, atlantis_hub and FreeCAD, with "read it when". Start here when you're not sure. |
| The guide for the job | Found through the index. For example `DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` for adding a button, lamp or value to an HMI screen. |
| The project's status or README | What was done last and what is next. For example `code\projects\HMI_dpa_work\README.md` for the NewHMI2 work, `code\projects\freecad_ai\STATUS.md` for FreeCAD. |

## Starting a new chat

1. Open `TOOLS_INDEX.md` and find the row for the job (PLC, HMI, drawings, simulator, FreeCAD).
2. Start the chat by naming that file. Give the full path. For example:

   > Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md`, then add the Empty button and lamp
   > to the Home page as in `mockups\home_empty.png`.

3. If you don't know which guide, say: *"Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\TOOLS_INDEX.md` and pick the guide for
   this job."*

Naming the file works better than "the md" or "the HMI one": there are many .md files, and a new chat can't
tell which one you mean.

## Ending a chat

Before you close a chat or type `/clear`, ask:

> Update the guide with what we did today, and add a row to TOOLS_INDEX if there is a new file.

The chat writes down what was done, what was tested and what is still open. The next chat then starts from
there. One chat cannot pass its memory to the next any other way: if it's not in a .md file, it's lost.

## Good habits

- **One job, one guide.** If a guide gets long, ask for the old part to move to a "history" section.
- **Mock-up first** for any HMI change: ask for a picture of the page (`hmi_mockup.py`) before anything is built.
- **Ask for a short answer** if you only need to know where something is: *"Which guide covers X? Just the path."*
- **Dates are in the guides.** "Tested 2026-12-08" means it worked that day; if the software changed since, ask for
  a re-test.
- **Guides don't give permission.** Steps that use the mouse, write to the real PLC, or change an original
  project still need your yes in the chat, even if a guide lists them.

## Where the main guides are

| Job | Guide |
|---|---|
| PLC programming (DIADesigner) | `code\projects\Template\CLAUDE.md`, `code\projects\Template\DELTA_MCP_GUIDE.md` |
| Testing on the simulator and the HMI emulator | `bin\SimTestKit\SIM_TEST_GUIDE.md` |
| New HMI project or page design | `bin\StitchHMIdesign\HMI-PROJECT-GUIDE.md`, `STYLE-GUIDE.md` |
| Bag Maker HMI page or element | `bin\StitchHMIdesign\bagmaker_test_v1\STYLE-GUIDE_BAGMAKER.md` |
| Add a button/lamp/value to an HMI screen | `bin\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` |
| Edit a .dpa file without the mouse | `bin\DIAScreenAuto\DPA_TOOLS_GUIDE.md` |
| Electrical drawings (QElectroTech) | `C:\Users\DELL\QET_Automation\PROJECT_SUMMARY_FOR_CLAUDE.md` |
| Combined signal list | `code\tools\atlantis_hub\reports\2026-12-08_overnight.md` |
| OIP 3D simulation | `code\projects\godot\OIP_GUIDE.md` |
| FreeCAD models | `code\projects\freecad_ai\STATUS.md` |

(`bin\` = old folder, now split into `code\tools`, `code\projects`, `code\libraries`, `code\` = `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code`.)
