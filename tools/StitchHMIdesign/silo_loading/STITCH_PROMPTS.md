# Silo loading HMI: Stitch prompts

Five prompts that redraw the current silo loading screens (DOP-3S10, 1024 × 600) in the Bag Maker template's style.
The template is `..\bagmaker_test_v1\STYLE-GUIDE_BAGMAKER.md` (screens: `home_v5`, `bagmaker`, `recipes`, `alarms`).
The rules for ids and flat drawing come from `..\..\StitchtoDIA\docs\stitch-prompt-guide.md`.

**How to use:** make one screen per Stitch prompt. Paste **block A + block B + one screen block**.
If you want Stitch to follow the old layout, attach the old screenshot and add block R.

Things I guessed (fix them before you generate):
- The plant name in the header is "Baobab Junction", as in the template.
- The silo filling setpoints are tonnes (t) with 2 decimals.
- Each red ring on the valve screen is a position lamp: two per diverter valve, one per inlet.

---

## Block A: base and style (paste into every prompt)

```
Design one screen of an industrial HMI touch panel for a Silo loading system (a blower and two rotary
valves move plastic pellets from a bulk bag into four silos; three two-way diverter valves A, B and C
route each silo to the extruder). The screen is part of a set: Home, Material Allocation,
Silo Filling Setpoint, Valve Position, Alarms.

Canvas and layout
- Fixed canvas exactly 1024 x 600 px. The body is 1024 x 600 with overflow hidden. Nothing scrolls and
  nothing sits outside the canvas. No scroll areas, no cropped content.
- Flat design: solid hex colours only. No glows, blur, drop shadows, transparency, gradients, background
  images or photos. 1 px solid borders, corner radius 2-4 px.
- Fonts: Inter for words (card titles 18 px semibold, row text 14 px); JetBrains Mono for numbers,
  labels, buttons and hints. Labels over values are mono 11 px UPPERCASE #555F6D, letter-spacing .05em.
  Icons: Material Symbols Outlined, 18-20 px, same colour as their text.
- Touch screen: nothing depends on hover. No pop-ups, modals, dropdowns, tooltips or on-screen keyboards.

Colours
- Page background #F4F5F7. Cards #FFFFFF with a 1 px #C3C5D7 border, no shadow.
- Value boxes #F8F9FB with a 1 px #EDEEF0 border. Row dividers 1 px #EDEEF0.
- Text #191C1E; secondary #434654; labels #555F6D; hints #737686.
- Brand blue #003FB1 for page titles, values, filled buttons and badges.
- Lamps are the only status colours: running / OK / open #16A34A green; warning #F59E0B amber;
  fault #DC2626 red; off #C3C5D7 grey.

Controls (they're converted into real HMI objects, so follow these exactly)
- Every touch control is a real <button> with a unique kebab-case id, e.g. id="btn-reset", with a
  pressed look using Tailwind active: classes (darker fill).
- Normal button: white, 1 px #737686 border, 44 px high, mono 14 px bold UPPERCASE, icon 18 px.
  Main action on a screen: blue #003FB1 fill, white text.
- Buttons that change the screen have ids starting with "nav-".
- Status lamps are round dots 18-20 px with a solid fill and an id starting with "lamp-", with a text
  label next to the lamp saying what is true when it is ON.
- Status pills have only text inside, under 32 px tall, ids starting with "ind-".
- Read-only value box: mono 11 px label above, the bare number in mono 24 px bold blue, id "val-...".
- Entry box (operator types a value): white, 1 px #737686 border, 38 px high, the bare number in mono
  18 px bold blue right-aligned, the unit after it in 12 px, id "val-...". No keypad drawn: the panel
  brings up its own.
- Every value is a bare number in its own element with its unit as a separate label.
  Times HH:MM:SS, dates YYYY-MM-DD.
- No Emergency Stop button: the E-stop is hardwired. Show only a lamp.
```

## Block B: header and nav (paste unchanged into every prompt)

```
Header bar: full width, 48 px high, #F8F9FB, 1 px #C3C5D7 line under it. Left to right:
- the plant name "Baobab Junction" (Inter 20 px bold), a 1 x 24 px #C3C5D7 divider, then the page title
  (Inter 18 px semibold, blue #003FB1);
- a small grey pill id="ind-system-state" with a green dot and "LOADING" (mono 11 px);
- at the right: a clock icon and the time "14:32:05" (mono 14 px).

Nav column: on the right, 220 px wide, from under the header to the bottom, #EDEEF0, 1 px #C3C5D7 line
on its left. Top to bottom:
- a system box: a blue #003FB1 32 px square with the white "dns" icon, then "Silo Loading" (Inter 15 px
  semibold);
- nav items, 40 px high each, icon + mono 14 px text: nav-home "Home" (icon home),
  nav-material "Material" (icon inventory_2), nav-setpoint "Fill Setpoint" (icon tune),
  nav-valves "Valve Position" (icon alt_route), nav-alarms "Alarms" (icon notifications) with two 12 px
  lamps at its right: lamp-alarm-fault (red) and lamp-alarm-warning (grey).
  The item for the current screen is selected: #1A56DB fill, #D4DCFF text, a 4 px #003FB1 bar on its right.
- at the bottom, a white box with a 1 px #C3C5D7 border: the 20 px lamp id="lamp-estop" (green),
  "E-STOP" (mono 11 px label) and "OK · HARDWIRED" (mono 14 px bold).

Main area: everything between the header and the nav (804 x 552 px), 16 px padding, 10 px gap between rows.
```

## Block R (optional): with the old screen as reference

Attach the old screenshot in Stitch, then add:

```
Reference image: the attached image is a screenshot of our current HMI screen.
- Take from it only which items are on the screen and how they are arranged.
- Do not copy its text styles, fonts, colours, 3D pictures, scrollbars or window frame. Redraw
  everything flat, to the rules above.
```

---

## 1. Home (silo selection and loading)

```
Screen: HOME. Page title "Home". The nav item nav-home is selected.
Main area, two cards side by side, full height:
- Left card "Silo Selection" (about 380 px wide): a 2 x 2 grid of silo tiles in this order:
  Silo 4, Silo 1 (top row), Silo 3, Silo 2 (bottom row). Each tile is a <button> id="btn-silo-<n>"
  (e.g. btn-silo-1), about 170 x 200 px, with a simple flat silo outline (a rectangle with a cone
  below it, grey #C3C5D7 lines on #F8F9FB), the name "SILO <n>" (mono 14 px bold), the level as a bare
  number in mono 24 px bold blue (e.g. 12.4) with the unit "t", and a lamp id="lamp-silo-<n>-selected"
  labelled "SELECTED" (green when ON). The selected silo's tile has a 2 px #003FB1 border.
- Right card "Material Loading System" (flex 1):
  - top: a flat flow line drawn with simple shapes: a box "BULK BAG" at the left, a vertical pipe down
    through rotary valve 1, a horizontal pipe to the blower at the right; rotary valve 2 next to it.
    Pipes 6 px #C3C5D7. Each rotary valve is a 40 px circle with a cross inside; the blower is a 56 px
    circle. Next to each a lamp and a label: lamp-rv1 "Rotary valve 1 running", lamp-rv2 "Rotary valve
    2 running", lamp-blower "Blower running".
  - under it, two signal rows (38 px each, 18 px lamp, line under): lamp-valve-confirmed
    "Valve position confirmed", lamp-loading-fault "Loading fault - press Reset" (red).
  - at the bottom of the card (margin-top auto), side by side: btn-confirm-valve "CONFIRM VALVE OPEN"
    (blue filled, icon check_circle, 260 px wide) and btn-reset "RESET" (normal button, icon
    restart_alt, 160 px wide), both 48 px high.
```

## 2. Material Allocation (recipe)

Laid out like the template's Recipes screen.

```
Screen: MATERIAL ALLOCATION. Page title "Material Allocation". The nav item nav-material is selected.
Main area:
- Left card "Recipe" (220 px wide), top to bottom:
  - label "SELECT RECIPE" and an entry box id="val-recipe-select" showing 1;
  - label "LOADED RECIPE" and a read-only value box id="val-recipe-active" showing 1;
  - at the bottom (margin-top auto): btn-load-recipe "LOAD RECIPE" (blue filled, icon download,
    full width, 56 px high), and under it a note (icon info, 11.5 px #737686):
    "Writes the materials to the silos".
- Right card "Silo Materials" (flex 1): a table with a header row (mono 11 px UPPERCASE #555F6D, on
  #F8F9FB): SILO · MATERIAL IN RECIPE · MATERIAL IN SILO NOW. Four rows, 56 px each, line under each:
  - "Silo 1", entry box id="val-silo-1-material" with "CMR648 (SASOL)", read-only box
    id="val-silo-1-current" with "CMR648 (SASOL)";
  - "Silo 2", val-silo-2-material "PP C765 (SAFRIPOL)", val-silo-2-current "PP C765 (SAFRIPOL)";
  - "Silo 3", val-silo-3-material "PP SP179 STAVIAN", val-silo-3-current "PP SP179 STAVIAN";
  - "Silo 4", val-silo-4-material "rHDPE BLK PELL V20", val-silo-4-current "rHDPE BLK PELL V20".
  Material texts are mono 16 px bold blue, left-aligned, in boxes about 230 px wide.
  Under the table a hint line (mono 10.5 px #737686): "Amber text = the silo holds a different
  material than the recipe. LOAD RECIPE copies the recipe to the silos."
```

## 3. Silo Filling Setpoint

```
Screen: SILO FILLING SETPOINT. Page title "Silo Filling Setpoint". The nav item nav-setpoint is selected.
Main area:
- Top bar: a note on the right (icon info, 11.5 px): "Loading stops when a silo reaches its setpoint".
- One card "Fill Setpoints" (full width), with a header row (mono 11 px UPPERCASE #555F6D, on #F8F9FB):
  SILO · SETPOINT · LEVEL NOW · FILLED.
  Four setting rows, 72 px each, line under each:
  - left: the name "Silo <n>" (Inter 15 px semibold) and a hint under it (mono 10.5 px #737686)
    "stop filling at";
  - an entry box id="val-silo-<n>-setpoint" (140 px wide) showing 8.00 with the unit "t";
  - a read-only value box id="val-silo-<n>-level" showing 6.25 with the unit "t";
  - a lamp id="lamp-silo-<n>-full" labelled "At setpoint" (green when ON).
  Use realistic numbers that differ per silo.
- No sliders.
```

## 4. Valve Position

```
Screen: VALVE POSITION. Page title "Valve Position". The nav item nav-valves is selected.
Main area:
- One card "Diverter Valves" (flex 1) holding a flat line drawing, simple shapes only, grey #C3C5D7
  pipes 6 px wide on white:
  - four silos drawn as 90 px circles with "SILO <n>" inside (mono 14 px bold): Silo 4 top left,
    Silo 1 top middle, Silo 3 bottom left, Silo 2 bottom middle;
  - the extruder at the right edge, drawn as a 120 x 100 px rectangle labelled "EXTRUDER";
  - diverter valve C (left) joins Silo 4 and Silo 3; a pipe runs right from C to valve B;
    valve B joins Silo 1 and the pipe from C; a pipe runs from B down to valve A;
    valve A joins Silo 2 and the pipe from B and feeds the extruder.
  - each valve is a 36 px blue #003FB1 square badge with its white letter A, B or C.
  - each valve inlet has a 16 px lamp on the pipe just before the valve, green when that inlet is open:
    lamp-valve-c-silo4, lamp-valve-c-silo3, lamp-valve-b-silo1, lamp-valve-b-from-c,
    lamp-valve-a-from-b, lamp-valve-a-silo2.
- Right card "Positions" (260 px wide): three groups, one per valve, each with the valve badge and
  two signal rows (38 px, 18 px lamp): "Valve A: from Silo 2" / "Valve A: from valve B",
  "Valve B: from Silo 1" / "Valve B: from valve C", "Valve C: from Silo 4" / "Valve C: from Silo 3".
  Ids lamp-pos-a-silo2, lamp-pos-a-b, lamp-pos-b-silo1, lamp-pos-b-c, lamp-pos-c-silo4, lamp-pos-c-silo3.
  At the bottom a lamp row lamp-valve-fault "Valve not in position" (red).
```

## 5. Alarms

Laid out like the template's Alarms screen.

```
Screen: ALARMS. Page title "Active Alarms". The nav item nav-alarms is selected.
Main area:
- One card "Alarm List" (full width, about 85 % of the main height), with a mono 11 px note at its
  top right: "LIVE ALARMS". A column header row on #F8F9FB (mono 11 px UPPERCASE #555F6D):
  TIME (90 px) · DATE (100 px) · MESSAGE · STATE (110 px). No alarm rows inside: the panel fills this
  area itself.
- Under it, left to right: btn-alarm-ack "ACKNOWLEDGE" (blue filled, icon done_all, 200 x 48 px),
  btn-alarm-reset "RESET" (normal button, icon restart_alt, 200 x 48 px), btn-alarm-history
  "HISTORY" (normal button, icon history, 200 x 48 px), and a note at the right (icon info, 11.5 px):
  "Reset clears a fault once its cause is gone".
```

> Put DIAScreen's own alarm element over the empty frame by hand, as on the Bag Maker alarms screen.

---

## After Stitch

Follow "After Stitch" in `..\..\StitchtoDIA\docs\stitch-prompt-guide.md` (stitch2svg, stitch2table,
import_pictures, build_screen with `--dry-run` first). On this HMI, change these Types in the build table
before building: the material boxes on Material Allocation to **ASCII/Character Entry**, the setpoint and
recipe-select boxes to **Numeric Entry**, and the silo tiles on Home to the button type your PLC expects.
