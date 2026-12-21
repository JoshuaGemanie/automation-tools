# stitch2svg: Google Stitch screen → DIAScreen picture (SVG)

Status: draft for approval · 2026-11-11

## Intent

Stitch generates good-looking HMI screens as HTML/Tailwind. The user wants to use them
on a Delta **DOP-300** (tested: DOP-3S07S3E2, 1024×600) without redrawing them in
DIAScreen. The screen goes in **as a picture only**: one SVG placed as a Picture
element. There are no buttons, tags or PLC addresses. The user can add native DIAScreen
objects on top by hand later.

The output must be **vector SVG** (the user's stated preference), not PNG.

## Goals

- One command turns a Stitch export into one SVG per screen that DIAScreen 1.9 imports
  (Picture Bank, `*.svg`) and that looks the same as the Stitch render in Offline
  Simulation.
- Text is sharp vector outlines, so it doesn't depend on fonts on the panel.
- Each output has a self-check showing how close it is to the browser render.

## Non-goals

- No live objects, tags, buttons or macros.
- No writing of `.dpa` project files. The format is a BMP thumbnail plus a compressed,
  undocumented body. The user imports the SVG by hand.
- No editable text inside DIAScreen.

## Anti-goals (a failure even if it "works")

- Output that looks right in a browser but wrong in DIAScreen. The DIAScreen / Qt5
  renderer is what counts.
- Silently dropping parts of the screen. Anything the tool can't convert safely must be
  turned into an image, or at least reported.

## Constraints (measured in the spike, 2026-11-11)

DIAScreen 1.9 / DOP-300 emulator V1.0144 renders SVG with a Qt5 SVG engine
(`Qt5Svg.dll`). PyQt5 5.15 predicted every result correctly, so it is used as the
offline stand-in.

| Works | Broken in DIAScreen |
|---|---|
| rect/path/circle, rounded corners, strokes, dashes, caps | `<style>` CSS blocks → shape drawn **black** |
| linear + radial gradients | `rgba()` colours → **black** |
| fill-opacity, group opacity | `mask` → **ignored** (shape drawn solid) |
| inline `style=""` attribute | `clip-path` → **ignored** (whole shape drawn) |
| nested transforms, viewBox scaling | `filter` (drop shadow etc.) → **ignored** |
| embedded PNG/JPEG via data URI | `<text>` with fonts embedded from a PDF → **invisible** |
| `<text>` with system fonts (Arial; others fall back) | |

The panel is 1024×600 for the tested model. Other DOP-300 sizes must be settable
(`--size`).

## How it works (proven in the spike: `spike/`)

1. **Render.** Headless Chromium (Playwright) opens the Stitch `code.html` at the panel
   size. It freezes animations and waits for Tailwind, Google Fonts and Material
   Symbols from their CDNs (needs internet).
2. **Vectorise.** Chromium prints the page to a single PDF page at exactly W×H px. PyMuPDF
   converts it to SVG with `text_as_path=True`. The root `width`/`height` are set to
   W×H; the existing viewBox does the scaling.
3. **Repair for Qt5.** The SVG is cleaned up so it only uses features from the "Works"
   column:
   - **Mask backdrops:** PyMuPDF fills each mask with a white rectangle, but the PDF
     uses black. Swapping it to black removes the box edges around glows.
   - **Masks:** each top-level `<g mask>` is rendered on its own in Chromium onto a
     transparent background at 2× resolution, padded 12 px. It is replaced with an
     `<image>` at the same position and layer, using the parent's inverse
     screen-to-local transform (`getScreenCTM()`). All `<mask>` definitions are then
     removed.
   - **Safety pass:** fail or fix any `<style>`, `rgba()`, `filter`, or `<text>`
     remaining after repair. Expected none from PyMuPDF; report if found.
4. **Self-check.** Render the final SVG with PyQt5 and with Chromium. Compare each with
   the step-1 PNG screenshot, then write `check/<screen>_compare.png` and the mismatch %.
   Print a warning above a threshold.

Spike result on `stitch_pump_panel_hmi_dashboard`: 83 masks flattened, 1.0 MB SVG,
1.1 % pixels differ from the PNG (live clock and values that ticked while capturing,
plus antialiasing). It looks identical in DIAScreen Offline Simulation.

## Command line

```
python stitch2svg.py <stitch .zip | folder | code.html> [-o out] [--size 1024x600]
                     [--design WxH] [--keep-intermediate] [--threshold 3.0]
```

- Input: a Stitch `.zip` export, a folder containing one or more screens
  (`*/code.html`), or one `code.html`.
- Output per screen: `<screen>.svg`, plus `check/<screen>_reference.png`,
  `check/<screen>_qt5.png` and `check/<screen>_compare.png`.
- `--design WxH`: lay out at the design size and scale to `--size`. This covers Stitch
  screens designed bigger than the panel. The spike's screens laid out fine at 1024×600.

## Builder's choices (my calls, open to change)

- New separate tool `stitch2svg.py` next to the old `stitch2dia.py`, which slices PNGs.
  The old tool is left untouched.
- Python 3.11, Playwright + Chromium, PyMuPDF, Pillow, PyQt5 (check step only; if
  PyQt5 is missing, warn and skip that part of the check).
- Stop the page clock: freeze `Date`/timers before load so values like `14:28:09` and
  "3.20 BAR" are captured deterministically.
- Padding for flattened masks: 12 px, or grow until the edge alpha is 0.
- Tests: pytest using the two Stitch exports already in `StitchtoDIA/` as fixtures
  (structure checks and a mismatch threshold), plus the 18 feature SVGs as Qt5
  regression cases.

## Known risks / open items

1. **Build/download not yet verified.** Only Offline Simulation was tested. Acceptance
   test: compile and download a 1 MB SVG screen to the DOP-300.
2. **Clip paths are ignored by DIAScreen.** There are 542 in the test screen and they
   did no visible harm. Screens with overflowing or cropped content (scroll areas,
   rounded photo corners, text cut off with "…") could show extra content. Planned
   handling: detect clip paths whose content actually extends outside the clip, and
   flatten those groups the same way as masks. Needs a second, harder Stitch screen to
   test.
3. Many embedded PNGs raise file size. If size matters on the panel, merge neighbouring
   flattened images or lower the scale to 1×.
4. Needs internet to render (CDNs). An offline mode is out of scope.

## Acceptance

- Both sample Stitch exports convert without errors.
- Each SVG imports into DIAScreen 1.9 and matches the reference by eye in Offline
  Simulation.
- Qt5 mismatch is ≤ 3 % with the clock frozen.
- A project with the SVG compiles and downloads to the DOP-300.
