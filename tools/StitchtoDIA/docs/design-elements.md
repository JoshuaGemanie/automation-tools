# Element extraction: every Stitch element as its own SVG, in every state

Status: approved in conversation 2026-11-12 (user opted out of further questions; builder's calls marked)

## Intent

The user builds working HMI screens in DIAScreen by pasting the full Stitch screen as a reference
image, then placing real DIAScreen objects (Button, Lamp, State Graphic, Slider) over it, each with
the matching Stitch artwork. Today they cut that artwork out by hand in Figma, including the
pressed look of each button. This feature does the cutting automatically from the Stitch export.

## Goals

- One run produces, per screen: the full-screen SVG (existing) **plus** one SVG per element per
  state, plus a CSV with each element's exact X/Y/W/H on the panel.
- The pressed state is Stitch's own design (its `active:` Tailwind classes), not a guess.
  Elements with no pressed design get a generated one, 15 % darker, and are marked as generated.
- Each element SVG has a transparent background and is cropped to the element, so it sits over
  the reference image pixel-for-pixel at the CSV position.
- Same DIAScreen-safety rules as the full-screen SVG (outlined text, masks flattened, audit).

## Non-goals

- No writing of `.dpa` projects, no tag binding. The user places objects in DIAScreen by hand.
- No "selected" state for toggle groups (HAND / OFF / AUTO): Stitch marks the selected button with
  different classes, so one button's selected look would have to be copied onto another. Out of
  scope; noted for later.
- No hover state by default (panels have no mouse). `--hover` adds it.

## Anti-goals

- A piece that bleeds in pixels from neighbours or from the card behind it.
- A pressed SVG whose box differs from the normal one (buttons shift 2 px when pressed); both
  states share the union box so swapping states in DIAScreen does not move the picture.

## What counts as an element (builder's call, overridable)

| kind | rule | states |
|---|---|---|
| `button` | `button`, `a[href]`, `[role=button]`, `[onclick]`, `input[type=checkbox/radio]`, `label` wrapping one | normal, pressed (+hover) |
| `slider` | `input[type=range]` | normal |
| `lamp` | `rounded-full` box ≤ 24 px with a background colour, not inside a button | normal |
| `indicator` | small box (≤ 48 px tall) with a background colour whose content is only text/icon, not inside a button: status pills, badges, tabs that aren't buttons | normal |
| `icon` | icon-font span or inline `<svg>` not inside any of the above | normal |
| `panel` | block with a background colour or border, area ≥ 2 % of the screen, that contains other elements | normal, drawn **without** its exported descendants and without native text |
| `text` | every other text run (card titles, values, units): listed in `text.csv`, not drawn in any piece | — |

Text inside a `button`/`indicator` is part of that piece (the START label stays on the START face).
Overrides: `--include CSS` (force export), `--exclude CSS`, `--as kind=CSS` (force a kind),
`--text bake` (keep text in panels instead of listing it).

## How it works

1. Open the page once (existing render: frozen clock, fonts ready). Tag and measure elements in
   the browser; assign ids `E01…`, and use the HTML `id` attribute in file names when present.
2. For each element and state:
   - **Isolate:** every node outside the element's subtree `visibility:hidden`; the element itself
     visible (descendants inherit, so ones that hide themselves stay hidden). Exported descendants
     (nested pieces) are hidden for every kind; a `panel`'s native text is made transparent.
     `html, body { background: transparent }` so the PDF has no page rect.
   - **State:** for `pressed`, force the element's real `:active` pseudo-class through DevTools
     (`CSS.forcePseudoState`), so Tailwind's own `active:` rules apply whatever their order or
     variant prefix (`md:active:`, `group-active:`). Same with `:hover`. Cleared afterwards.
   - **Print** the page to PDF at the design size, convert to SVG (text as paths), set
     `viewBox` to the element's box (pt = px × 0.75) and `width/height` to its panel-pixel size.
     Then the existing repairs: mask backdrops, flatten masks, audit.
   - If the pressed SVG is byte-identical to normal, generate it instead by darkening every
     colour (fill/stroke/stop-color hex × 0.85; embedded PNGs via Pillow) and set
     `generated_pressed=yes`.
3. Write `elements.csv` (`id, kind, tag, html_id, text, x, y, w, h, states, files, generated_pressed`),
   `text.csv` (`text, font_family, font_px, font_weight, color, align, x, y, w, h`),
   `check/elements_map.png` (reference with numbered boxes) and `check/<id>_states.png`.

Performance (builder's estimate): ~60 elements × 2 states × ~1.5 s ≈ 3 min per screen. Progress
is printed per element.

## Output layout

```
svg_out/
  <screen>.svg                               full screen (reference layer)
  <screen>/
    elements.csv   text.csv
    elements/E05_btn-101a-hand_button.svg
    elements/E05_btn-101a-hand_button_pressed.svg
    check/elements_map.png   check/E05_states.png
```

## Acceptance

- Pump sample: ≥ 26 buttons found, each with a pressed SVG from Stitch's `active:` classes
  (not generated); the START button's pressed SVG differs from normal.
- A piece rendered over a magenta page shows magenta at its four corners (transparent).
- Normal and pressed pieces of one element have the same width/height.
- A panel piece contains none of its buttons' pixels (the START button area shows the panel background).
- `audit()` is empty for every piece; Qt5 render of every piece matches Chromium ≤ 3 %.
- Placing `E05` at its CSV X/Y over the full-screen SVG in DIAScreen lines up (user check).
