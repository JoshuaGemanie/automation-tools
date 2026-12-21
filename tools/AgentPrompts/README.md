# Prompting agents with the guide files

Written 2026-12-09. How to start a Claude chat (or another agent) on each of my automation tools, using the .md
guides that already exist. This folder only organizes what is already built. It does not hold the guides
themselves: it points to them.

Later this becomes one method for using all the software together. For now there is one card per area.

## How it fits together

Every job has three layers. A good prompt names all three.

| Layer | What it is | Example |
|---|---|---|
| **1. MCP server** | Gives the agent hands: read the PLC, edit FreeCAD, place OIP parts | `delta`, `atlantis`, `freecad`, `oip` |
| **2. Tool guide** | How the tool works, the rules, the exact commands | `Template\DELTA_MCP_GUIDE.md` |
| **3. Project status** | What was done last time and what is next | `HMI_dpa_work\README.md`, `freecad_ai\STATUS.md`, the latest `UpdateNN_*.md` |

The agent forgets everything when a chat ends. Layers 2 and 3 are its memory, so: **read at the start, write
at the end.**

## The cards

| # | Area | Software | MCP | Card |
|---|---|---|---|---|
| 1 | PLC programming | DIADesigner (AS200/AS300) | `delta` | [01_delta_plc.md](01_delta_plc.md) |
| 2 | HMI screens | DIAScreen (DOP-100), Stitch | none (scripts); `atlantis` to check bindings | [02_delta_hmi.md](02_delta_hmi.md) |
| 3 | Servo | ASDA-A3 on CANopen, from the AS200 | `delta` | [03_delta_servo.md](03_delta_servo.md) |
| 4 | Live view and testing | Real PLC (read only), AS200 simulator, HMI emulator | `delta`, `atlantis` | [04_live_view_and_sim.md](04_live_view_and_sim.md) |
| 5 | Electrical drawings | QElectroTech | none (`qet` CLI) | [05_qelectrotech.md](05_qelectrotech.md) |
| 6 | 3D models | FreeCAD | `freecad` | [06_freecad.md](06_freecad.md) |
| 7 | 3D line simulation | Open Industry Project (OIP) | `oip` | [07_oip.md](07_oip.md) |
| 8 | All of them joined (first version) | atlantis_hub signal list | `atlantis` | [08_combined_atlantis.md](08_combined_atlantis.md) |

Each card has the same parts: **check first**, **read first** (in order), **prompts to copy**, **rules**, and the
**end-of-chat prompt**.

## The prompt pattern

```
<Area> session. Read <tool guide> and <project status>.
Task: <what you want, one or two sentences>.
Work on: <project folder or file>.
Done when: <how you will know it worked: a test passes, a picture, 0 compile errors>.
```

Example:

> HMI session. Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` and
> `code\projects\HMI_dpa_work\README.md`.
> Task: add the Empty button and lamp to Home, as in `mockups\home_empty.png`.
> Work on: a copy of `C:\Users\DELL\Documents\DIATag_Test\NewHMI2_Test.dpa`.
> Done when: `check` reports 0 problems and I've seen the screenshot at 50 %.

Tips:
- **Give full paths.** "The HMI md" could be any of 20 files.
- **Say what "done" looks like.** Otherwise the agent decides for you.
- **One area per chat** for now. Name the second area's card if a job crosses over (e.g. a new PLC tag that the HMI
  needs).
- Not sure which guide? *"Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\TOOLS_INDEX.md` and pick the guide for this job."*

## The end-of-chat prompt (every area)

> Before we stop: update the guide and the project status with what we did, what was tested, and what is still
> open. Add a row to TOOLS_INDEX.md for any new file. Then tell me the next step in one line.

Then `/clear` and start the next job in a new chat (long chats get slow).

## Rules that apply everywhere

These are in the guides too. Agents must follow them even when a prompt doesn't repeat them.

1. **Never write to the real PLC** (`plc`, 192.168.1.5). Reading it is fine. Testing uses the simulator (`sim`,
   127.0.0.1:10002).
2. **Ask before the mouse/keyboard**: before launching, clicking or typing in DIADesigner, DIAScreen, QET,
   FreeCAD or OIP. One yes covers the task it was given for.
3. **Work on copies.** DIADesigner autosaves the open project every 5 minutes. Never edit an original
   project, `.dpa` or `.qet`.
4. **Check before handing over.** Run `check_project` for PLC files, `check` for HMI addresses, a render for
   drawings and models.
5. **Never guess a rating, size or address.** Missing data gets reported as missing.

## Where the full list lives

`C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\TOOLS_INDEX.md` lists every guide. `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\HOW_TO_USE_THE_GUIDES.md`
is the short version of this page.
