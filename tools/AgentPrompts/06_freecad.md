# 6. 3D models (FreeCAD)

Claude builds models in FreeCAD through the `freecad` MCP server (community add-on neka-nat/freecad-mcp; FreeCAD
has no official one). Every model is a Python build script: change the numbers, run it again.

## Check first

- FreeCAD open, **MCP Addon workbench → Start RPC Server** (127.0.0.1:9875). Most "it doesn't work" cases are
  this server not running.
- `freecad` MCP on (`/mcp`). It runs through `uvx`, which is not on PATH; the full path is in the README.
- Opening FreeCAD for you counts as using the PC: the agent asks first.

## Read first, in order

| # | File | Why |
|---|---|---|
| 1 | `code\projects\freecad_ai\STATUS.md` | What is done, the open steps, and a ready resume prompt |
| 2 | `code\projects\freecad_ai\CLAUDE.md` | Rules: script first, part naming (LC_ / BO_ / MC_ / WD_), checks before reporting |
| 3 | `code\projects\freecad_ai\README.md` | Setup, how the connection works, folder layout |
| 4 | For a new model: `code\projects\freecad_ai\templates\new_model.py` | Starter build script |

## Prompts to copy

**Carry on with the conveyor:**
> FreeCAD session: read `code\projects\freecad_ai\STATUS.md`. RPC server is started. Next: <step from its "Open" list>.

**A new model:**
> FreeCAD session. Read `code\projects\freecad_ai\CLAUDE.md` and `README.md`. New model: <what it is, the main sizes,
> material, sheet thickness>. Start from `templates\new_model.py` in `projects\<name>\`. Ask me for any size you
> don't have; mark placeholders. Show me a view when it's built.

**Exports:**
> FreeCAD session. Read `code\projects\freecad_ai\STATUS.md`. Export <part(s)> as <DXF flat pattern / STEP / PDF> to
> `projects\<name>\exports\`.

## Rules

- **Script first:** change the build script and rerun it. Don't hand-edit the model in FreeCAD.
- Sizes for the conveyor are placeholders until you give product size, weight and speed.
- Engineering checks (shaft, bearings, sheet thickness) are for an engineer: the agent flags them, it doesn't sign
  them off.
- When updating the add-on, update the add-on and the `freecad-mcp` package together (versions must match).

## End of chat

> Update `code\projects\freecad_ai\STATUS.md`: done, open steps, and the resume prompt.
