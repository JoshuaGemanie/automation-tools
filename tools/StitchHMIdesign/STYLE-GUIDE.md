# Industrial Precision — HMI style guide

Taken from the Stitch screen in `stitch_modern_industrial_automation_interface(1)/`
(code.html + screen.png). Use it to prompt Stitch (or any AI) for more screens that look the same.

**Where the values come from:** code.html, not DESIGN.md. DESIGN.md asks for bigger sizes
(nav 240 px, 24 px gutters, 16 px body text) than the screen actually uses. The screen in
screen.png is built from the smaller code.html values below, so those are the ones to copy.

---

## 1. The look in one paragraph

A light, flat, engineering-style panel. A pale grey canvas with white cards outlined in 1 px light grey.
No shadows, no gradients, square-ish corners (2–4 px). Inter for words, JetBrains Mono for numbers,
labels and the nav. Deep blue (#003FB1) means "interactive / selected"; green, amber and red are
reserved for machine state only. A thin header on top, a fixed grey nav column on the right, content
in a 12-column grid on the left.

## 2. Layout skeleton (1024 × 600)

```
┌──────────────────────────────────────────────────────────────┬───────────────┐
│ HEADER 48px: Title │ Page name ● RUNNING  [AUTO|MANUAL|WASH] ⏱ 14:32:05      │
├──────────────────────────────────────────────┬─────────────────────────────┤
│ CONTENT  (1024 − 220 = 804 px wide)          │ NAV 220px (grey #EDEEF0)    │
│ padding 16, gap 16, 12-col grid              │  system tile (icon+status)  │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐       │  ▌Home / Overview (active)  │
│ │ card     │ │ card     │ │ card     │       │   Recipes                   │
│ └──────────┘ └──────────┘ └──────────┘       │   Alarms            (3)     │
│ ┌──────────────────────┐ ┌──────────┐        │                             │
│ │ wide card (8 cols)   │ │ 4 cols   │        │  [ status tile at bottom ]  │
│ └──────────────────────┘ └──────────┘        │                             │
└──────────────────────────────────────────────┴─────────────────────────────┘
```

| Part | Value |
|---|---|
| Canvas | 1024 × 600, background #F4F5F7, overflow hidden |
| Header | 48 px tall, full width, background #F8F9FB, 1 px bottom border #C3C5D7, padding 0 16 px |
| Nav column | 220 px wide, right side, full height under the header, background #EDEEF0, 1 px left border #C3C5D7 |
| Content | left of nav, padding 16 px, 12-column grid, 16 px gaps |
| Spacing unit | 8 px (use 4 / 8 / 16 / 24) |
| Touch targets | min 48 px tall for main controls (40 px for nav rows) |

## 3. Colour tokens

| Role | Hex | Used for |
|---|---|---|
| Canvas | #F4F5F7 | screen background |
| Surface | #F8F9FB | header |
| Card | #FFFFFF | data cards |
| Nav / inset | #EDEEF0 | nav column, inset areas, progress track |
| Raised grey | #E1E2E4 | "stopped" chip fill, neutral pills |
| Border | #C3C5D7 | card and divider lines (1 px) |
| Strong border | #737686 | outline buttons, mechanism drawings |
| Text | #191C1E | titles, values |
| Text muted | #434654 | secondary text |
| Label grey | #555F6D | small caps labels (SPEED, STATUS) |
| Primary | #003FB1 | selected mode button, live values, progress fill, active nav edge |
| Primary container | #1A56DB | active nav row fill, icon tiles |
| On primary container | #D4DCFF | text/icons on #1A56DB |
| Error | #BA1A1A | E-stop / critical tile |
| **State: running** | green-600 #16A34A (chip: #DCFCE7 fill, #166534 text) | running, healthy |
| **State: warning** | amber-500 #F59E0B (chip: #FEF3C7 fill, #92400E text) | warning, transition |
| **State: fault** | red-600 #DC2626 (chip: #FEE2E2 fill, #991B1B text) | fault, stop actions |
| **State: off** | #E1E2E4 fill, #555F6D text | stopped, idle |

Rule: green, amber and red mean machine state and nothing else. Blue means "you can press this" or "selected".

## 4. Typography

| Token | Font | Size / line | Weight | Used for |
|---|---|---|---|---|
| headline-md | Inter | 20 / 28 | 600–700 | app title in header |
| headline-sm | Inter | 18 / 24 | 600 | page name, card titles |
| body-md | Inter | 14 / 20 | 400 / 700 | button text (bold, uppercase) |
| data-display | JetBrains Mono | 24 / 32 | 700 | big live values (50.0 Hz), unit at 14 px |
| label-md | JetBrains Mono | 12 / 16, +0.05em | 500 | nav items, mode toggle, clock, card subtitles |
| label-sm | JetBrains Mono | 11 / 14 | 500 | UPPERCASE field labels, chips |

Icons: Material Symbols Outlined, 18–20 px, grey #555F6D, blue when active.

## 5. Components

- **Data card:** white, 1 px #C3C5D7 border, no radius or 2 px, padding 16 px. Title (headline-sm) top-left,
  optional icon top-right. Sections inside split by 1 px #EDEEF0 lines.
- **Value block:** label-sm UPPERCASE grey label above, data-display value in primary blue below, unit
  smaller beside it. A stopped/zero value goes grey #737686.
- **Status chip:** small rectangle, 2 px radius, label-sm bold UPPERCASE, pale state fill + dark state text
  (see colour table). Never pill-shaped except the header state pill.
- **Primary action (START):** 2 px green border, green text, white fill, bold uppercase, 40–48 px tall.
- **Stop action (STOP):** solid red fill, white bold text. Disabled = 50 % pale.
- **Secondary action:** 1 px #737686 border, dark text, optional 18 px icon left of the text.
- **Mode selector (AUTO | MANUAL | WASH):** in the header, as large as the header allows: each segment
  38 px tall, at least 92 px wide, mono 14 px bold, with an 18 px icon (autorenew / pan_tool / water_drop).
  Grey inset #EDEEF0 with 1 px border, 2 px gaps; selected segment solid #003FB1 with white text.
- **Nav row:** 40 px tall, icon + label-md text. Active: fill #1A56DB, text #D4DCFF, 4 px #003FB1 bar on
  the right edge. Badge: red rounded count.
- **Progress bar:** 10 px track #EDEEF0, fill #003FB1 (or state colour against thresholds), value under it,
  right-aligned in mono.
- **Mechanism drawing:** flat grey rectangles (#E1E2E4 body, #C3C5D7 rod, #1A56DB target) in an inset
  #EDEEF0 box with a 1 px border. No 3D.

## 6. Don'ts

- No shadows, glows, gradients, blur or transparency (the original E-stop button has a shadow — drop it).
- No pill shapes except the header status pill and nav badge.
- No colour for decoration: if it's green/amber/red it must be a state.
- No scrolling: everything fits 1024 × 600.

---

## 7. Making it work with StitchtoDIA / DIAScreen

The original screen breaks a few converter and safety rules. Prompts below fix them:

| In the original | Change to | Why |
|---|---|---|
| Buttons have no ids | every button gets a kebab-case id (`btn-motor1-start`, `nav-alarms`, `btn-speed-plus`) | ids become the element names and the CSV Source column |
| Nav items are `<a href="#">` | `<button id="nav-…">` | `nav-` makes them Goto Screen buttons |
| Status chips have no ids | `id="ind-…"` on each chip | identified as indicators |
| Pulsing green dot | static dot, 16–24 px, `id="lamp-…"` | lamps must be ≤24 px; animation is pointless in DIAScreen |
| **EMERGENCY STOP touch button** | **E-stop status tile with `lamp-estop`, no button** | the E-stop must be hardwired, never a touch control |
| `shadow-lg`, `animate-pulse`, hover/transition effects | remove | flat SVG only |
| Header icons settings / help / account | remove all three | only real functions |
| Manual Control / Trends / Settings in the nav | nav is only Home / Overview, Recipes, Alarms; each device's manual screen opens by tapping it on the Overview | one manual screen per device |

**Panel size:** these sizes suit the **10" DOP-3S10** (4.6 px/mm: 11 px labels ≈ 2.4 mm). On the **7" DOP-3S07**
(6.6 px/mm) 11 px text is only 1.7 mm tall — add the 7" line in the style block (labels 14 px, body 16 px,
values 32 px, buttons 64 px).

---

## 8. Copy-paste prompts

Paste **Style block + one Screen block** into Stitch, one screen per prompt. Attach `screen.png` as a
reference image if Stitch allows it and add: "Match the attached screen's style exactly."

### Style block (always)

```
Design one HMI screen in the "Industrial Precision" style.

CANVAS: fixed 1024 x 600 px, body overflow hidden, nothing scrolls, background #F4F5F7.
LAYOUT: header 48 px tall across the top (background #F8F9FB, 1 px bottom border #C3C5D7).
Right nav column 220 px wide under the header (background #EDEEF0, 1 px left border #C3C5D7).
Content area to the left of the nav, 16 px padding, 12-column grid, 16 px gaps.

LOOK: flat. No shadows, glows, gradients, blur, transparency, animation or hover effects.
Corners 2-4 px. Cards are white #FFFFFF with a 1 px #C3C5D7 border and 16 px padding; card title
top-left in Inter 18 px semibold. Dividers 1 px #EDEEF0.

FONTS: Inter for titles and buttons; JetBrains Mono for numbers, labels, nav, clock.
Field labels: JetBrains Mono 11 px UPPERCASE, #555F6D. Live values: JetBrains Mono 24 px bold
#003FB1 with a 14 px unit; stopped values grey #737686.

COLOUR MEANING: blue #003FB1 = selected/interactive. Green = running, amber = warning,
red = fault/stop, grey #E1E2E4 = stopped/off. Never use these state colours for decoration.
Status chips: small rectangles, 2 px radius, 11 px mono bold uppercase, pale fill with dark text
(running #DCFCE7/#166534, warning #FEF3C7/#92400E, fault #FEE2E2/#991B1B, off #E1E2E4/#555F6D).

BUTTONS: real <button> elements, min 44 px tall, bold uppercase 14 px.
Start = white fill, 2 px green border, green text. Stop = solid red fill, white text.
Secondary = 1 px #737686 border, dark text, optional 18 px Material Symbols icon.
Each button has a unique kebab-case id: "btn-..." for actions, "nav-..." for screen changes,
"...-plus"/"...-minus" for step buttons.
Status chips get ids "ind-...". Status lamps are static round dots 16-24 px, id "lamp-...",
with the label beside the dot.

HEADER, left to right: app title "[MACHINE NAME] HMI" (Inter 20 px bold), a 1 px divider,
the page name (Inter 18 px, #003FB1), a state pill with a 16 px green lamp id="lamp-machine" and
text "RUNNING" (id="ind-machine-state"). Right side: a large three-way mode selector
AUTO | MANUAL | WASH (ids btn-mode-auto, btn-mode-manual, btn-mode-wash), each segment 38 px tall,
at least 92 px wide, JetBrains Mono 14 px bold with an 18 px icon (autorenew, pan_tool, water_drop),
on a grey #EDEEF0 inset with a 1 px #C3C5D7 border; the current mode is solid #003FB1 with white text.
Then a clock icon + "14:32:05" in mono 12 px bold. No settings, help or account icons.

NAV COLUMN: top tile with a 32 px blue #1A56DB icon square and "System Active" / "V2.4.1".
Then nav buttons, 40 px tall, icon + mono 12 px label, full width:
nav-overview "Home / Overview" (icon home), nav-recipes "Recipes" (icon menu_book),
nav-alarms "Alarms" (icon notifications_active, red count badge "3"). Only these three.
There is no Manual Control item: manual control is reached by tapping a device on the Overview.
The current screen's nav button is filled #1A56DB with text #D4DCFF and a 4 px #003FB1 bar on
its right edge.
At the bottom of the nav: an E-STOP status tile (NOT a button): a 20 px lamp id="lamp-estop"
and the text "E-STOP OK" on a white card with a 1 px border. The emergency stop is hardwired;
never draw an emergency stop button.
```

For the **7" panel** add: `Panel is a 7-inch screen: labels 14 px, body 16 px, values 32 px, buttons 64 px tall.`

### Screen blocks

**Overview / Home** (attach the line layout image, e.g. `sample_overview/line_layout.png`)
```
SCREEN: Overview (nav-overview is active). Page name "Line Overview". Mode shows AUTO.
One card filling the content area, titled "Packing Line Layout", with "FLOW: INFEED → 4-HEAD →
BAGGER → OUTFEED" in mono 12 px grey at the top right of the card.
Inside, the attached line layout drawing, about 740 x 410 px, with a 1 px #EDEEF0 border.
On the drawing, a square numbered button (30 x 30 px, no rounding, #003FB1, white mono 13 px bold
number, 2 px white outline) on each device: 1 incline elevator, 2 infeed belt, 3 feed hopper,
4 cleated incline, 5 4-head station, 6 bagger feed conveyor, 7 bagger (VFFS), 8 bagger outfeed,
9 S-curve transfer, 10 main transfer, 11 upper merge line, 12 end curve / discharge, 13 return curve.
The two main machines (5 and 7) are red #BA1A1A instead of blue.
Button ids: nav-dev-<device>, e.g. nav-dev-4head, nav-dev-bagger, nav-dev-main.
In the empty white area at the top right of the drawing, a white key box (1 px #C3C5D7 border) titled
"STATIONS & CONVEYORS" in two columns: each row is a button (id nav-dev-<device>-row) with the
small number square, the device name, and a 12 px status lamp (id lamp-<device>) at the right.
Under the drawing: a touch_app icon and "TAP A NUMBER TO OPEN THAT DEVICE'S MANUAL CONTROL"
in mono 12 px grey.
```

**Device manual control** (one screen per device; repeat with each device's name)
```
SCREEN: [DEVICE NAME] manual control (nav-overview stays active). Page name "[DEVICE NAME]".
Mode shows MANUAL.
Top-left of the content: a secondary button nav-back-overview "← OVERVIEW".
Left 8 columns: a card "[DEVICE NAME]" with a 20 px status lamp id lamp-[device], a state chip
id ind-[device]-state, and 2-3 live values (e.g. SPEED 0.42 m/s, MOTOR CURRENT 3.1 A, RUN TIME 12:40).
Below it, large jog buttons, 64 px tall: btn-[device]-fwd "FWD" and btn-[device]-rev "REV"
(or UP/DOWN, OPEN/CLOSE, ON/OFF to suit the device), and btn-[device]-reset "RESET FAULT".
Right 4 columns: a card "Interlocks" listing 3-4 conditions, each with a 16 px lamp (lamp-[device]-ilk-1 ...)
and its text (e.g. "Guard closed", "Downstream ready", "Drive healthy").
```

**Recipes**
```
SCREEN: Recipes (nav-recipes is active). Page name "Recipes".
Left 4 columns: a card "Recipe List" with 6 rows, each a full-width button (id btn-recipe-1 ... btn-recipe-6)
showing a recipe name and pack weight (e.g. "Maize 1 kg", "Maize 2.5 kg", "Rice 5 kg");
the selected one is filled #1A56DB with #D4DCFF text.
Right 8 columns: a card "Recipe Parameters" with 5 rows: label left, a value box right
(white, 1 px #737686 border, mono 18 px bold value + unit) with "-" and "+" square buttons
(ids btn-<param>-minus / btn-<param>-plus) either side. Parameters: Target weight (g),
4-head feed time (ms), Bag length (mm), Bagger speed (bags/min), Conveyor speed (m/s).
Under it: btn-recipe-load "LOAD TO LINE" (solid #003FB1), btn-recipe-save "SAVE" (secondary).
```

**Alarms**
```
SCREEN: Alarms (nav-alarms is active). Page name "Active Alarms".
One card filling the content area titled "Alarm List". Inside, only a header row TIME | DATE | MESSAGE |
STATE in mono 11 px uppercase and an empty white area below (the panel's own alarm table goes there).
Under the card: btn-alarm-ack "ACKNOWLEDGE" (primary blue fill), btn-alarm-reset "RESET" (secondary).
```
