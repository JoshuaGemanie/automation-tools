# 3. Delta servo (ASDA-A3 over CANopen)

Servo drives run from the AS200's built-in CAN port with the Delta motion instructions (INITC, CASD, ASDON,
DPLSVC). There is **one worked project so far**: two conveyors, each on an ASDA-A3, each with an end sensor.
It runs on the real machine since 2026-12-08 (start-up, run, stop at the sensor tested 2026-12-09).

## Check first

- The `delta` MCP is on (`/mcp`). The servo program is a normal PLC project, so card 1's rules apply.
- Hardware settings are on the drives and in HWCONFIG, not in the ST. The agent can't check them. You do.

## Read first

| # | File | Why |
|---|---|---|
| 1 | `code\projects\Template\Servo_TwoConveyor\Servo_TwoConveyor_Guide.md` | The project guide: what the program does, import order, HWCONFIG/node/baud settings, the D100 step and D101/D102 state tables, tags and addresses, what we learned about each servo instruction and SM/SR flag (marked tested or not, with dates), faults seen and their fixes, what is still open, the check_project result |
| 2 | `code\projects\Template\CLAUDE.md`, `code\projects\Template\DELTA_MCP_GUIDE.md` | General PLC rules (card 1) |

Folder files: `GVL_ALL.CSV`, `Main_ServoConveyor.st`, `Servo_TwoConveyor_Sim.html` (a browser simulation of
the conveyor logic, older version), `ladder print.pdf` (the old ladder it replaced), `_backup_*` (earlier versions;
`_backup_merge_did_not_work/` failed on the machine, don't reuse it).

## Prompts to copy

**Change the servo logic:**
> Servo session. Read `code\projects\Template\Servo_TwoConveyor\Servo_TwoConveyor_Guide.md`, then
> `code\projects\Template\DELTA_MCP_GUIDE.md`. Task: <the change, e.g. a third conveyor on node 3>. Update
> `Main_ServoConveyor.st` and `GVL_ALL.CSV`, run `check_project`, and update the guide's step table.

**Fault finding:**
> Servo session. Read `code\projects\Template\Servo_TwoConveyor\Servo_TwoConveyor_Guide.md`. D100 stays at <value>,
> D101/D102 = <n>, SM1681 = <on/off>, SM1682 = <on/off>, SR658 = <n>, SR659 = <n>. What does it mean and what do I check on the drives?
> (If the PLC is connected: read them with `plc_read`, read only.)

**New servo project from this one:**
> Servo session. Read `code\projects\Template\Servo_TwoConveyor\Servo_TwoConveyor_Guide.md` and
> `code\projects\Template\CLAUDE.md`. Make a new project folder from Servo_TwoConveyor for <machine>. Keep the step
> structure (INITC → CASD → ASDON → run → 90 fault). Write its own guide with the same sections.

## Rules

- Speeds are in 0.1 rpm (8000 = 800.0 rpm, the tested value). A negative value reverses.
- The four quirks that cost time (details in the guide's "what we learned" table):
  - CASD switches SM1681 OFF while it works. Call it every scan until SM1681 is ON again. One call stuck the
    machine at the CASD step with SM1682 OFF (no error shown). Tested fix 2026-12-08/09.
  - After each CAN instruction set `SM158n := TRUE` and wait until the PLC clears it, or the next instruction
    on that node doesn't run. Tested 2026-12-08/09.
  - DPLSVC takes the speed from a D register (DINT) or a constant, runs every scan, and a new value works live:
    speed 0 stops, the servo stays ON. Tested 2026-12-09.
  - SM1682 OFF doesn't mean the start-up is fine. Read D100 and SM1681 too.
- When the user pastes a version that works on the machine, build on it. Don't merge your own untested logic back
  in: a sensor OFF filter merged into the user's tested main failed on the machine (2026-12-09).
- Node IDs, baud rate and the CAN port mode (Delta Special Driver) must match on the PLC and the drives. List them
  for the user to set. Never assume them.
- Never write to a real PLC that drives servos. Motion tests are done on the machine by you, not by the agent.

## Not covered yet

No servo work in the simulator, OIP or QET so far. The AS200 simulator has no CANopen servos, so servo logic can
only be tested on the machine. If a servo job needs those, say so in the prompt and add the
result to this card.

## End of chat

> Update `Servo_TwoConveyor_Guide.md` (or the new project's guide) and this card if a new servo project exists.

**Full example (copy and fill in the < >):**

> We're finishing this servo session. Do these three things, then stop:
>
> 1. **Update the servo guide with what you learned.** Open `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\AgentPrompts\03_delta_servo.md`
>    and the project guide (`code\projects\Template\Servo_TwoConveyor\Servo_TwoConveyor_Guide.md`, or the new project's
>    guide). Add what we learned about servos in this chat: instructions and their quirks (INITC, CASD, ASDON,
>    DPLSVC, …), SM/SR flags and what they mean, drive parameters, CAN settings, faults we saw and how we fixed them.
>    Mark each item **tested** (on the machine or simulator, with the date) or **not tested**. Don't repeat what
>    the guide already says; correct it where it was wrong.
> 2. **Write a project md for the PLC project you made.** In the project folder (<folder>), write
>    `<ProjectName>_Guide.md` with the same sections as `Servo_TwoConveyor_Guide.md`: what it does, files and
>    import order, settings before the first run (HWCONFIG, drive node IDs, baud rate), the step table (D register
>    → meaning → what to check), tags and addresses, what was tested and what is still open. Run `check_project`
>    on the folder first and give its result in the md.
> 3. **Link it.** Add a row for the new md to `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\TOOLS_INDEX.md` (section 1) and to the
>    "Read first" table of `03_delta_servo.md`.
>
> Then tell me in three lines what you changed, and end the conversation. I'll `/clear`.
