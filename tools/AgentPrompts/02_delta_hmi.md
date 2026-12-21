# 2. Delta HMI screens (DIAScreen, DOP-100)

Screens are designed as HTML pages (Stitch style), turned into background pictures, and put into the DIAScreen
`.dpa` project. Most steps now run as scripts on the `.dpa` file, without the mouse.

## Check first

- Which `.dpa`: the real one is `Malelane\HMI\NewHMI2.dpa`. Test copies are in `C:\Users\DELL\Documents\DIATag_Test\`
  (e.g. `NewHMI2_Test.dpa`).
- DIAScreen must be **closed** before a script edits a `.dpa`, or it overwrites the edit on its next save.
- The `atlantis` MCP (`/mcp`) checks bindings: `check_signals`, `hmi_bind_preview`.

## Read first: pick the job

| Job | Read |
|---|---|
| Mock up a change (always first) | `bin\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` → "Mock-up first" (`hmi_mockup.py`) |
| Add a button / lamp / value to a screen | `bin\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` (`hmi_add_element.py`) |
| Check, swap, bind or copy in a `.dpa` (no mouse) | `bin\DIAScreenAuto\DPA_TOOLS_GUIDE.md` (`dpa_cli.py`) |
| New HMI project or a new page | `bin\StitchHMIdesign\HMI-PROJECT-GUIDE.md`, then `STYLE-GUIDE.md` |
| Anything on the Bag Maker HMI (new page, lamp, value, text) | `bin\StitchHMIdesignagmaker_test_v1\STYLE-GUIDE_BAGMAKER.md`: its colours, sizes, parts and the screens' known gaps |
| Stitch design → DIAScreen pictures and tables | `bin\StitchtoDIA\README.md` |
| Move things on a page in the browser | `bin\StitchHMIdesign\editor\README.md` |
| What was done on NewHMI2, test results | `code\projects\HMI_dpa_work\README.md` |

The page sources for the bag maker HMI: `bin\StitchHMIdesign\bagmaker_test_v1\` (`gen.py` for most pages; Home has
its own chain via `sample_home_v5\gen.py` → `home_v5_build.py` → `home_v5_dpa.py`). Mock-ups go in its
`mockups\` folder. Its look: `STYLE-GUIDE_BAGMAKER.md` in the same folder (2026-12-11).

## Prompts to copy

**Mock-up of a change:**
> HMI session. Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` ("Mock-up first").
> Make a mock-up of the <page> page with <the new control>, in the page's own style. Use `hmi_mockup.py` and
> show me the PNG. Don't change any project file.

**Build an approved mock-up:**
> HMI session. Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md`. Build
> `mockups\<name>.png` into a copy of `<.dpa>`. Bind to tag <hmi_...>. Ask me before steps that use the mouse.
> Done when `check` gives 0 problems and I've seen the screen at 50 %.

**Check an HMI against the PLC:**
> HMI session. Read `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\DPA_TOOLS_GUIDE.md`. Run `dpa_cli.py check` on
> `<.dpa>` against `<PLC project folder>` and `check_signals` (atlantis). List the problems. Don't fix yet.

## Rules

- **Mock-up first**, then build. Show the picture and wait for a yes.
- **No-mouse extras (2026-12-17):** `dpa_cli.py set-picture` (PNG into a state), `set-level` (element security
  level), `prune-pictures`; layout reset `reset_layout.ps1` with DIAScreen closed, run in a real terminal.
- **Script before mouse:** edit the `.dpa` with `dpa_cli.py` / `hmi_add_element.py`. Use the mouse only for picture
  import and screenshots, and ask first.
- **Picture banks:** at most 20 pictures per bank. Every new picture and bank needs a new name (used so far:
  BG1207, BG1208I, BG1208J, BG1208K, BG1208R, BG1209A, BG1209B, BG1209C).
- **Bind by DIA Tag name** from the one global table: `DIA_TAG@{link}1.Default_Tag_Table.<tag>`.
- You compile in DIAScreen (Compile All). The baseline is 0 errors, 363 warnings.
- After a compile, restart DIAScreen before opening another project (it can crash).

## End of chat

> Update `HMI_ADD_ELEMENT_GUIDE.md` (or the guide you used) and `code\projects\HMI_dpa_work\README.md` with what changed and
> which `.dpa` holds it; list used picture banks.
