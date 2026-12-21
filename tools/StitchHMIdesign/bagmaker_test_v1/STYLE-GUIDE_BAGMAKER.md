# Bag Maker HMI: style guide

The look of the Bag Maker line HMI, as it is built. Use it to add a screen, a lamp, a value or a button
that matches the screens already on the panel.

- **DIAScreen project:** `C:\Users\DELL\Documents\DIATag_Test\NewHMI2_Test.dpa`
- **Design source:** `bagmaker_test_v1\gen.py`. It writes `<screen>\code.html` for every screen, plus
  `tags.csv` (element id to PLC tag) and `alarm_texts.csv`. The base CSS comes from `..\sample_home_v4\code.html`;
  `gen.py` adds the `EXTRA` block on top.
- **General look:** `..\STYLE-GUIDE.md` ("Industrial Precision"). This guide only covers what the Bag Maker screens add
  to it or do differently. Where the two differ, this guide wins for the Bag Maker HMI.
- Every value below is copied from `gen.py` or the base CSS. Don't take sizes from `DESIGN.md`: it asks for bigger ones.

---

## 1. Screen frame

The panel is 1024 × 600 px. Every screen fits with no scrolling.

```
+------------------------------------------------------------------+----------------+
| HEADER 48 px: Baobab Junction | page title  (mode pill)  [AUTO|MANUAL|WASH] clock |
+------------------------------------------------------------------+----------------+
| MAIN (padding 16, gap 10)                                         | NAV 220 px     |
|  top bar: [<- OVERVIEW]  [6] DEVICE 6 · INDEX CONVEYOR    (i) note| Line 2 & 3     |
|  +------------------------------+  +------------------+           | Home/Overview  |
|  | left card (flex 1)           |  | Settings 300 px  |           | Alarms   o o   |
|  |                              |  |                  |           | LINE  o RUNNING|
|  |                              |  |                  |           | START STOP RESET|
|  +------------------------------+  +------------------+           | ...            |
|                                                                   | E-STOP lamp    |
+-------------------------------------------------------------------+----------------+
```

| Part | Size and rule |
|---|---|
| Header | 48 px high, `#F8F9FB`, 1 px `#C3C5D7` line under it. Left: plant name **Baobab Junction** (20 px bold), a 1 × 24 px divider, then the page title (18 px semibold, blue `#003FB1`). Right: the mode switch and the clock. |
| Mode switch | Three buttons AUTO / MANUAL / WASH, 38 px high, at least 92 px wide, JetBrains Mono 14 px bold. The active mode is filled blue `#003FB1` with white text. Icons: `autorenew`, `pan_tool`, `water_drop`. |
| Nav (right) | 220 px, `#EDEEF0`, 1 px line on its left. Top: the system box ("Line 2 & 3", blue 32 px square with the `dns` icon). Then **Home / Overview** and **Alarms** only. Alarms carries two 12 px lamps: fault (red) and warning (amber). |
| Line control (nav) | White box under the nav items: LINE label with a RUNNING lamp, then START, STOP, RESET (each full width, 44 px high), then a "Reset needed" lamp. |
| E-stop (nav) | At the bottom of the nav: a 20 px lamp, "E-STOP" label, "OK · HARDWIRED". It's a lamp, never a touch button. |
| Main | Everything between the header and the nav. 16 px padding, 10 px gap between rows. |

The header, nav and line control are the same on every screen. `page()` and `nav()` in `gen.py` build them.

## 2. Screen layouts

**Device screen** (BM Infeed, Bag Maker, every conveyor and machine):

1. **Top bar:** a back button (`OVERVIEW`, 150 px, `arrow_back` icon), the device number badge, a mono sub-line
   `DEVICE <n> · <CODE> · <WHAT>`, and on the right a note with an `info` icon (for example "Settings apply at once").
2. **Left card** (flex 1): card title with the device's main lamp (20 px) on the right, a row of value boxes, a mono
   legend that explains the step numbers, then signal lamp rows. A toggle panel or a button sits at the bottom
   (`margin-top:auto`).
3. **Right card** (300 px wide): "Settings" (a list of entry rows), or "Manual jog" on the conveyor screens.
   A note line and one action button sit at the bottom.

**Conveyor screen:** the left card shows Drive / Run output / Healthy input value boxes, three lamps (running,
VFD healthy, fault latched), and an In Auto / In Wash / In Manual table at the bottom. The right card has one
**HOLD TO JOG** button, 170 px high.

**Alarms:** a full-width card with a column header (Time 90 px · Date 100 px · Message · State 110 px), then
ACKNOWLEDGE (filled blue) and RESET, both 200 × 48 px.

**Home:** the line drawing with numbered station markers, the station legend with a lamp per station, and the
line selector bar (BAG MAKER / VACUUM SEALER, 60 px high, at least 200 px wide).

## 3. Colours

| Use | Colour |
|---|---|
| Page background | `#F4F5F7` |
| Card | `#FFFFFF`, 1 px `#C3C5D7` border, no shadow |
| Value box / toggle panel fill | `#F8F9FB` (value box border `#EDEEF0`, toggle border `#C3C5D7`) |
| Row divider | 1 px `#EDEEF0` |
| Text | `#191C1E`; secondary `#434654`; labels `#555F6D`; hints `#737686` |
| Brand blue (titles, values, filled buttons, badges) | `#003FB1` |
| Nav selected | `#1A56DB` with `#D4DCFF` text and a 4 px `#003FB1` bar on the right |

**Lamps** (the only status colours):

| Lamp state | Colour | Meaning |
|---|---|---|
| Running / OK / ready | `#16A34A` green | normal |
| Warning / waiting / "press Reset" | `#F59E0B` amber | needs attention, line still runs |
| Fault | `#DC2626` red | stopped until Reset |
| Off | `#C3C5D7` grey | signal OFF |

Each lamp has one ON colour from this table and goes grey when OFF. `tags.csv` lists the ON colour for every lamp
(the Notes column: green, amber or red).

## 4. Fonts and text

| Text | Font |
|---|---|
| Words, card titles, setting names | Inter: card title 18 px semibold, signal rows 14 px, setting names 13.5 px semibold |
| Numbers, labels, buttons, hints, legends | JetBrains Mono |
| Value in a value box | Mono 24 px bold, blue (20 px when the box holds text such as `VFD9`) |
| Value in an entry box | Mono 18 px bold, blue, right-aligned, unit after it (12 px) |
| Labels over values | Mono 11 px, UPPERCASE, `#555F6D`, letter-spacing .05em |
| Setting hint (under the name) | Mono 10.5 px, `#737686` |
| Step legend | Mono 10.5 px / 14 px line, `#555F6D` |
| Icons | Material Symbols Outlined, 18-20 px, same colour as their text |

**Writing rules:**
- Buttons are UPPERCASE verbs or names: START, EMPTY, ZERO POCKET COUNT, HOLD TO JOG.
- Lamp texts say what is true when the lamp is ON: "Waiting for the bag maker", "Bag maker OK - press Reset".
- Setting rows: a short name, plus a hint of 2-5 words in lower case ("set while stopped", "per move · 0 = off").
- Step legends list every step number with a few words each, separated by ` · `
  (`STEP 0 start · 10 on a flap · 15 dump held? ...`). Keep them up to date with the PLC: a stale legend is worse
  than none.
- Use plain words, no PLC tag names. Put a D register on screen only when the operator needs it.

## 5. Parts

| Part | Class in `gen.py` | Size | Use |
|---|---|---|---|
| Value box | `vb()` / `.vb` | flex, label above the value | Read-only numbers (step, fault code, counters) |
| Signal row | `sig()` / `.sig` | 38 px high, 18 px lamp, line under it | One BOOL with a text. Two columns with `.lg2` |
| Setting row | `setting()` / `.set` | 50 px high: name + hint left, 118 px entry box right | A Numeric Entry in the Settings card |
| Entry box | `.ebox` | 38 px high, 1 px `#737686` border, white | The tap target of a setting |
| Toggle panel | `.tog` | 20 px lamp, text with a bold title, 150 × 44 px button | A switch that stays ON (Empty, sim switches). The lamp shows its state. |
| Button | `.btn2` | 44 px high, 2 px corners, mono 14 px bold, icon 18 px | Normal action: white, 1 px `#737686` border |
| Filled button | `.btn2.btnp` | as above | Main action on a screen (ACKNOWLEDGE, HOLD TO JOG): blue fill |
| START | `.btn2.btng` | as above | White with a 2 px green border, green text |
| STOP | `.btn2.btnr` | as above | Red fill, white text |
| Device badge | `.n2` | 26 × 26 px, blue, white mono 13 px bold | Device number in the top bar |
| Note | `.note` | 11.5 px with a 16 px icon | Short info line (`info`, `touch_app`, `pan_tool`) |
| Step legend | `.legend2` | mono 10.5 px | Under the value boxes it explains |

Touch targets are at least 38 px high. Buttons the operator presses often are 44 px or more.

## 6. Element ids and DIAScreen elements

The id rules in `..\HMI-PROJECT-GUIDE.md` §5 apply (`btn-`, `nav-`, `lamp-`, `ind-`, `val-`, kebab-case, never "inc").
How the Bag Maker screens build them in DIAScreen:

| Element | DIAScreen | Settings |
|---|---|---|
| `btn-…` | Momentary button, invisible over the drawn background | The PLC releases it (`hmi_x…PB` style tags). Empty (M216) is the one Maintained button. |
| `nav-…` | Goto Screen | Screen numbers: 1 Home, 2 BM Infeed, 3 Bag Maker, 4 Alarms, 5 Sim, 6-13 conveyors, 14 Recipes, 15-19 vacuum sealer branch |
| `lamp-…` | 2-state State Graphic, round | OFF grey, ON the colour from §3 |
| `val-…` display | Numeric Display | INT, or DINT for counters (D6-D7) |
| `val-…` entry | Numeric Entry | Times are WORD in 0.1 s: 1 decimal, unit "s". Counts: 0 decimals, with a Min and Max (D49 Full pockets: 0-11). |
| `ind-mode` | Multistate Indicator | `hmi_iModeSelect`: 0 MANUAL, 1 AUTO, 2 WASH |

- Tags are bound by DIA Tag name from the one global table (`Default_Tag_Table`, `GVL_ALL.csv`).
- Every element id and its tag is in `tags.csv`. `gen.py` stops if an id in the table isn't on the page.
- A new value or entry on a built screen: follow `..\..\DIAScreenAuto\HMI_ADD_ELEMENT_GUIDE.md` (mock-up first,
  then `hmi_add_element.py`). Each new background needs a new picture bank name, 20 pictures at most per bank.

## 7. Where the built screens differ from the general rules

These are in the built screens now. Ask the user before you copy them onto a new screen or remove them:

- **Conveyor screens show I/O addresses** (Run output `Y0.11`, Healthy input `X0.12`) and have a **HOLD TO JOG**
  button. `HMI-PROJECT-GUIDE.md` §4 says no addresses and no JOG on manual pages.
- **The header says "Baobab Junction" on most screens.** The Home picture from 7 Dec still says "Malelane Packer HMI".
- **The BM Infeed Empty text** ("Bags every pocket, then ends.") is from before Update 21. Empty now stays ON
  after it is done until the operator switches it off. The new hint text is waiting for the user's OK.
- **Alarm texts D800.12 / D800.13** (Ishida did not dump / dump not finished) no longer occur since Update 20.
  They are still in `alarm_texts.csv`.
