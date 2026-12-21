# Stitch prompt guide for Delta DOP-300 HMIs

How to ask Google Stitch for screens that StitchtoDIA can turn into DIAScreen screens without fixing them up by hand.
It covers the 7" and the 10" DOP-300, light and dark themes, with or without a reference image, and with or without a logo.

## How to use this guide

Build each prompt from blocks, in this order:

| # | Block | Pick one |
|---|---|---|
| 1 | Base | always the same |
| 2 | Panel | [7"](#2a-panel-7-dop-3s07) or [10"](#2b-panel-10-dop-3s10) |
| 3 | Theme | [dark](#3a-theme-dark) or [light](#3b-theme-light) |
| 4 | Reference | [with an image](#4a-with-a-reference-image) or [without](#4b-without-a-reference-image) |
| 5 | Logo | [with a logo](#5a-with-a-logo) or [without](#5b-without-a-logo) |
| 6 | Header and nav | always the same, on every screen |
| 7 | Screen | one of the [screens](#screens-block-7) |

Copy the blocks into one Stitch prompt, in that order. Replace every `[PLACEHOLDER]` with your machine's words
(for example `[MACHINE]` becomes `Six-head funnel filler`). Make **one screen per prompt**. When a screen is
nearly right, use Stitch's edit to fix it rather than generating it again, so the layout stays put.

There's a [full worked example](#example-a-complete-prompt) at the end.

## Panel facts

Both DOP-300 sizes are **1024×600 pixels**, so every Stitch screen is the same size. The 10" has bigger pixels:

| | 7" DOP-3S07 | 10" DOP-3S10 |
|---|---|---|
| Display width | 154 mm | 223 mm |
| Pixels per mm | 6.6 | 4.6 |
| Smallest touch target (about 10 mm) | 64 × 64 px | 48 × 48 px |
| Main action buttons | 80 px tall | 64 px tall |
| Smallest label text | 16 px | 14 px |
| Smallest value text | 24 px | 20 px |
| Header / nav bar height | 64 / 80 px | 56 / 64 px |

A 7" screen fits less than a 10" screen. The same finger and the same reading distance need more pixels.

## The blocks

### 1. Base (always)

```
Design one screen of an industrial HMI touch panel for a [MACHINE] ([ONE-LINE DESCRIPTION OF WHAT IT DOES]).
The screen is part of a set: [SCREEN LIST, e.g. Main, Manual, Settings, Alarms, IO, Production, Trends].

Canvas and layout
- Fixed canvas exactly 1024 x 600 px. The body is 1024 x 600 with overflow hidden. Nothing scrolls, and
  nothing sits outside the canvas. No scroll areas, no cropped content, no content hidden inside boxes.
- Flat design: solid hex colours only. No glows, blur, drop shadows, transparency, opacity, gradients,
  background images or photos. Thin solid borders (1-2 px) and small corner radii (4-8 px) are fine.
- A plain sans-serif font (Inter or Roboto) with tabular figures for numbers. No decorative fonts.
- Touch screen: nothing depends on hover. No pop-ups, modals, dropdowns, tooltips or on-screen keyboards.

Controls (they're converted into real HMI objects, so follow these exactly)
- Every touch control is a real <button> with a unique, descriptive id in kebab-case, e.g. id="btn-start",
  id="btn-conveyor-fwd". Each button has a pressed look using Tailwind active: classes (darker fill,
  inset border).
- Buttons that change the screen have ids starting with "nav-", e.g. id="nav-alarms".
- Buttons that step a value up or down have ids ending in "-plus" / "-minus", e.g. id="btn-speed-plus".
- Status lamps are round dots 16-24 px across, with a solid fill colour and an id starting with "lamp-",
  e.g. id="lamp-motor1". Put a text label next to each lamp, not inside it.
- Status pills (RUNNING, STOPPED, FAULT) are rounded boxes under 48 px tall with only text inside, with an
  id starting with "ind-".
- Every live value is a bare number in its own element (e.g. 52.4), with its unit as a separate label
  next to it (e.g. Hz). Use realistic placeholder numbers with a fixed number of decimals.
- Times are written as HH:MM:SS and dates as YYYY-MM-DD.
- An analogue setpoint control is an <input type="range"> with an id.
- There is no Emergency Stop button: the E-stop is hardwired. Show only an E-stop status lamp
  (id="lamp-estop") labelled "E-STOP".

Colour meaning (use colour only to show state; everything normal is grey)
- Running / on / healthy: green #2E9E44
- Fault / stopped by fault / alarm: red #D32F2F
- Warning / attention: amber #F2A900
- Manual mode / operator action: blue #1E73BE
- Off / idle / not active: grey #7A828C
- Text and labels are never coloured just for decoration.
```

### 2a. Panel: 7" (DOP-3S07)

```
Panel: 7-inch 1024 x 600 touch screen, read at arm's length, often with gloves.
- Touch targets at least 64 x 64 px with at least 12 px between them; main action buttons 80 px tall.
- Label text at least 16 px; values at least 24 px; the screen title 22 px.
- Header bar 64 px tall; bottom nav bar 80 px tall; content area 1024 x 456 px between them.
- Keep it sparse: at most about 12 controls and 12 values in the content area. Leave space rather than
  shrinking things.
```

### 2b. Panel: 10" (DOP-3S10)

```
Panel: 10.1-inch 1024 x 600 touch screen, read at arm's length, often with gloves.
- Touch targets at least 48 x 48 px with at least 8 px between them; main action buttons 64 px tall.
- Label text at least 14 px; values at least 20 px; the screen title 20 px.
- Header bar 56 px tall; bottom nav bar 64 px tall; content area 1024 x 480 px between them.
- Up to about 20 controls and 20 values in the content area; group them in clearly framed cards.
```

### 3a. Theme: dark

```
Theme: dark, low glare for a dim plant floor.
- Screen background #1E2228; cards and panels #2A2F36; card borders #3A414A.
- Buttons at rest #3A414A with text #E6E8EB; pressed #2A2F36.
- Main text #E6E8EB; secondary labels #9AA3AD; units #9AA3AD.
- State colours as listed above, used as solid fills for lamps and pills, with white text on pills.
```

### 3b. Theme: light

```
Theme: light grey, in the high-performance HMI style for a bright plant floor.
- Screen background #D9DCE0; cards and panels #EEF0F2; card borders #B8BEC5.
- Buttons at rest #C9CED4 with text #1F2328; pressed #B8BEC5.
- Main text #1F2328; secondary labels #5A636D; units #5A636D.
- Never pure white backgrounds. State colours as listed above, with white text on pills.
```

### 4a. With a reference image

Upload the image in Stitch, then add:

```
Reference image: the attached image is [a photo of the machine / a hand sketch of the layout / a screenshot
of our current HMI / the P&ID].
- Take from it only: [the arrangement of the stations / the machine outline for the mimic / which values
  sit together].
- Do not copy its text, fonts, colours, photos, window frames or scrollbars. Redraw everything flat, to
  the rules above, at 1024 x 600.
- Draw any machine outline as simple flat shapes (rectangles, lines, circles), not as a picture.
```

### 4b. Without a reference image

```
No reference image. Lay out the content area exactly as described in the screen section below.
```

### 5a. With a logo

Upload the logo in Stitch (a PNG with a transparent background works best), then add:

```
Logo: the attached image is our logo. Put it in the header's logo box at the left (160 x 40 px), scaled to
fit with its proportions kept, not recoloured, as a plain <img>. Nothing else in the logo box.
```

> The logo ends up drawn into the background picture. For the sharpest result, use the "without" block
> instead, then put the real logo file in DIAScreen as a Picture over the logo box.

### 5b. Without a logo

```
No logo. In the header's logo box at the left (160 x 40 px), write "[MACHINE]" in bold, 18 px.
```

### 6. Header and nav bar (always, the same on every screen)

Paste this unchanged into every screen's prompt, so all the screens line up.

```
Header bar (full width, top), left to right:
- the logo box (160 x 40 px);
- the screen title, e.g. "MAIN";
- a machine state pill id="ind-machine-state" showing "RUNNING";
- a mode pill id="ind-mode" showing "AUTO";
- the E-stop lamp id="lamp-estop" with the label "E-STOP";
- an alarm count pill id="ind-alarm-count" showing "2 ALARMS" in red;
- the time "12:00:00" and the date "2026-01-01" at the right, as separate elements.

Bottom nav bar (full width, bottom): seven equal buttons, in this order, with these ids and labels:
nav-main "MAIN", nav-manual "MANUAL", nav-settings "SETTINGS", nav-alarms "ALARMS", nav-io "I/O",
nav-production "PRODUCTION", nav-trends "TRENDS". The button for the current screen is highlighted
(blue #1E73BE fill, white text); the others are at-rest buttons.
```

If you leave a screen out (e.g. Trends), remove its nav button here and in every prompt.

## Screens (block 7)

| Name | Purpose |
|---|---|
| **01_Main** | Machine overview: what it's doing now, the key numbers, and the main controls |
| **02_Manual** | Jog each actuator on its own, with its interlocks in view |
| **03_Settings** | Setpoints, timers and presets |
| **04_Alarms** | Live alarms and alarm history, with Acknowledge and Reset |
| **05_IO** | A lamp for every PLC input and output, for fault finding |
| **06_Production** | Counters, rates and shift totals |
| **07_Trends** | Key values over time |

Use the name as the DIAScreen screen name, and as the Stitch screen title.

### 01_Main

```
Screen: MAIN (machine overview). The nav button nav-main is highlighted.
Content area:
- Left two thirds: a flat mimic of the machine: [STATIONS / UNITS, e.g. infeed conveyor, six filling heads,
  capper, outfeed conveyor], drawn as simple shapes in a row, each with its name and a status lamp
  (id="lamp-<station>") beside it.
- Right third, top: mode buttons btn-mode-auto "AUTO" and btn-mode-manual "MANUAL" side by side.
- Right third, middle: btn-start "START" (green), btn-stop "STOP" (red), btn-reset "RESET" (grey).
- Right third, bottom: a card of key values: [VALUE LIST, e.g. speed 52.4 bpm, good count 12 480,
  reject count 37, OEE 86.2 %], each a label, a bare number and a unit.
```

### 02_Manual

```
Screen: MANUAL (jog actuators). The nav button nav-manual is highlighted.
Content area:
- A banner at the top of the content: "MANUAL MODE - interlocks active", blue.
- A grid of cards, one per actuator: [ACTUATOR LIST, e.g. infeed conveyor, head lift, valve 1-6, capper].
  Each card has the actuator name, a status lamp (id="lamp-<actuator>"), its jog buttons
  (e.g. btn-<actuator>-fwd "FWD", btn-<actuator>-rev "REV", or btn-<actuator>-open "OPEN" /
  btn-<actuator>-close "CLOSE"), and one or two interlock lamps with short labels
  (e.g. lamp-<actuator>-guard "GUARD CLOSED").
```

### 03_Settings

```
Screen: SETTINGS (setpoints and timers). The nav button nav-settings is highlighted.
Content area:
- Two or three framed cards grouping the settings: [GROUPS, e.g. Speeds, Timers, Fill volumes].
- Each setting is one row: a label, a value box with a bare number (e.g. 2.50), the unit, and step
  buttons btn-<setting>-minus "-" and btn-<setting>-plus "+".
- At most one <input type="range"> slider, for [THE MAIN SETPOINT, e.g. line speed].
- No keypad: the panel brings up its own keypad when a value box is touched.
```

> In the build table, change each setting's Type from Numeric Display to **Numeric Entry** before
> building, so it can be typed in (check the result with `--dry-run`).

### 04_Alarms

```
Screen: ALARMS. The nav button nav-alarms is highlighted.
Content area:
- A large empty framed area (about 85 % of the content area) titled "ACTIVE ALARMS", with only column
  headings across its top: TIME, DATE, MESSAGE, STATE. No alarm rows inside: the panel fills this area
  itself.
- Below it, buttons btn-alarm-ack "ACKNOWLEDGE", btn-alarm-reset "RESET", and btn-alarm-history
  "HISTORY".
```

> Put DIAScreen's own alarm element over the empty frame by hand. An alarm list drawn by Stitch would be
> a dead picture.

### 05_IO

```
Screen: I/O (inputs and outputs). The nav button nav-io is highlighted.
Content area:
- Two framed columns: "INPUTS" on the left and "OUTPUTS" on the right.
- In each, one row per signal: a status lamp (id="lamp-<address>", e.g. lamp-x0-0), the address
  (e.g. X0.0) and a short name (e.g. "Infeed photo-eye"). [I/O LIST, or "use 16 inputs and 16 outputs
  with realistic names"].
- Group the rows by I/O card with a small heading per card. Everything fits without scrolling: if it
  doesn't fit, use fewer rows per screen and add btn-io-page-1 / btn-io-page-2 buttons.
```

### 06_Production

```
Screen: PRODUCTION. The nav button nav-production is highlighted.
Content area:
- A row of large value cards: [COUNTERS, e.g. good count 12 480, reject count 37, rate 52.4 bpm,
  run time 06:42:10], each a label, a bare number and a unit.
- A card "CURRENT SHIFT" with the shift start time and the shift totals.
- A card "PREVIOUS SHIFT" with the same values.
- A button btn-counter-reset "RESET COUNTERS" at the bottom right, away from the other controls.
```

### 07_Trends

```
Screen: TRENDS. The nav button nav-trends is highlighted.
Content area:
- A large empty framed chart area (about 85 % of the content area) with only a title, an empty grid,
  axis labels and a small legend naming the pens: [PENS, e.g. speed (bpm), fill pressure (bar)]. No
  plotted lines: the panel draws them.
- Below it, time-range buttons btn-range-1h "1 H", btn-range-8h "8 H", btn-range-24h "24 H".
```

> Put DIAScreen's **Trend Graph** over the empty frame by hand.

## Example: a complete prompt

7", dark, no reference image, no logo, the Main screen, for a generic filling machine. These are blocks 1,
2a, 3a, 4b, 5b, 6 and 01_Main pasted together, with the placeholders filled in:

```
Design one screen of an industrial HMI touch panel for a Bottle filling machine (fills and caps bottles
on a conveyor line).
The screen is part of a set: Main, Manual, Settings, Alarms, IO, Production, Trends.

Canvas and layout
- Fixed canvas exactly 1024 x 600 px. ... [the rest of block 1, unchanged]

Panel: 7-inch 1024 x 600 touch screen, read at arm's length, often with gloves.
... [the rest of block 2a]

Theme: dark, low glare for a dim plant floor.
... [the rest of block 3a]

No reference image. Lay out the content area exactly as described in the screen section below.

No logo. In the header's logo box at the left (160 x 40 px), write "Bottle filling machine" in bold, 18 px.

Header bar (full width, top), left to right:
... [the rest of block 6]

Screen: MAIN (machine overview). The nav button nav-main is highlighted.
Content area:
- Left two thirds: a flat mimic of the machine: infeed conveyor, six filling heads, capper, outfeed
  conveyor, drawn as simple shapes in a row, each with its name and a status lamp (id="lamp-<station>")
  beside it.
- Right third, top: mode buttons btn-mode-auto "AUTO" and btn-mode-manual "MANUAL" side by side.
- Right third, middle: btn-start "START" (green), btn-stop "STOP" (red), btn-reset "RESET" (grey).
- Right third, bottom: a card of key values: speed 52.4 bpm, good count 12480, reject count 37,
  OEE 86.2 %, each a label, a bare number and a unit.
```

Paste the full text of each block. The `...` lines above only shorten this example.

## After Stitch

1. Export the screen from Stitch as a **.zip**.
2. Follow [Build the screen in DIAScreen](../README.md#build-the-screen-in-diascreen) in the README:
   stitch2svg, stitch2table, import_pictures, build_screen (run `--dry-run` first).
3. Check these before building:
   - `svg_out/check/<screen>_compare.png`: a high mismatch % or a warning means something DIAScreen can't
     draw. The usual causes are glows, transparency or cropped boxes, which the base block forbids. Ask
     Stitch to remove them.
   - `svg_out/<screen>/check/elements_map.png`: every button, lamp and pill should have a box. A
     control without a box isn't a real `<button>`, or a lamp is bigger than 24 px.
   - A "content needs … but the canvas is 1024x600" warning means the page scrolls. Ask Stitch to fit it
     into 1024 x 600 without scrolling.
4. Lamps are drawn in one state only. The table's "Missing pictures" sheet lists the other state, and you
   draw it (see "Missing pictures" in the README).
5. By hand in DIAScreen: the Goto Screen targets, the alarm and trend elements over their frames, and the
   real logo if you used one.
6. PLC addresses: see [Addresses](../README.md#addresses) in the README. The ids you gave the controls
   appear in the addresses CSV's Source column (e.g. `E09 btn-start`), so matching each one to a
   DIADesigner variable is quick.
