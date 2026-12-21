#!/usr/bin/env python3
"""
stitch2dia.py - slice Google Stitch screens into Delta DIAScreen picture-bank images.

Stitch exports HTML + Tailwind (icons are Material Symbols font glyphs, not SVG files),
and DIAScreen's picture bank takes raster images (BMP/JPG/GIF/ICO/PNG), not SVG.
So instead of hunting for SVGs, this script renders each Stitch screen in a real browser
at the HMI's pixel resolution and cuts it into pieces that line up 1:1 with DIAScreen
coordinates:

  <Sxx>_bg.png          full-screen static background (cards, frames, labels, static icons)
                        -> one Picture at X=0, Y=0
  <Sxx>_btnNN_s0.png    button face as rendered (state 0)
  <Sxx>_btnNN_s1.png    same face darkened (state 1 / pressed)   -> Button element pictures
  <Sxx>_partNN.png      anything you asked to keep separate (--separate), e.g. status icons
                        -> State Graphic / Picture
  (no image)            live values such as "1450 RPM", "50.0 Hz" are blanked out of the
                        background and listed in placement.csv for native Numeric Display
                        elements

  placement.csv         id, file, X, Y, W, H (+ font, size, colour for text items)
  check/<Sxx>_map.png   background with numbered boxes = rows in placement.csv
  check/<Sxx>_reference.png   the untouched render, to compare against the HMI

Every cut-out is cropped from the real render at its exact position, so it already carries
whatever was behind it - no transparency needed. Type the X/Y/W/H from the CSV into the
element's properties and it sits pixel-for-pixel where Stitch drew it.

Usage
  pip install playwright pillow
  python -m playwright install chromium
  python stitch2dia.py stitch_download.zip -o hmi_out
  python stitch2dia.py stitch_download.zip -o hmi_out --separate ".status-pill" --text native

Input can be the Stitch download .zip, a folder of screens, or a single .html file.
Render on a PC with internet access: Stitch pages pull Tailwind, Google Fonts and
Material Symbols from CDNs.
"""
import argparse
import csv
import math
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFont
except ImportError:
    sys.exit("Pillow missing: pip install pillow")
try:
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
except ImportError:
    sys.exit("Playwright missing: pip install playwright && python -m playwright install chromium")


# --------------------------------------------------------------------------- browser side
TAG_JS = r"""
(opts) => {
  const ICON_RE = /material|icon|symbol|awesome|glyph/i;
  // a number with an optional short unit: 1450, 1450 RPM, 50.0 Hz, 85%, 12:45:03, -3.2 °C
  const VALUE_RE = /^[-+]?\d[\d\s.,:\/]*\s*(%|°\s?[CF]?|[A-Za-zµ°%\/³²]{1,6})?$/;
  const qs = (list) => list.length ? Array.from(document.querySelectorAll(list.join(','))) : [];
  const shown = (el) => {
    const cs = getComputedStyle(el);
    return cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) > 0.01;
  };
  const inMarked = (node) => {
    for (let p = node.parentElement; p; p = p.parentElement)
      if (p.hasAttribute('data-s2d-kind')) return true;
    return false;
  };
  const okRect = (r) => r.width >= 1 && r.height >= 1 && r.right > 0 && r.bottom > 0 &&
                        r.left < innerWidth && r.top < innerHeight;
  const hex = (c) => {
    const m = (c || '').match(/rgba?\(([^)]+)\)/);
    if (!m) return '';
    const p = m[1].split(',').map(s => parseFloat(s));
    if (p.length > 3 && p[3] === 0) return 'transparent';
    return '#' + p.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, '0')).join('').toUpperCase();
  };
  const style = (cs) => ({
    font_family: (cs.fontFamily || '').split(',')[0].replace(/["']/g, '').trim(),
    font_px: parseFloat(cs.fontSize) || 0,
    font_weight: cs.fontWeight,
    color: hex(cs.color),
    bg_color: hex(cs.backgroundColor),
    align: cs.textAlign,
  });
  const items = [];
  const push = (el, kind, r, text) => {
    el.setAttribute('data-s2d-kind', kind);
    items.push({kind, x: r.left, y: r.top, w: r.width, h: r.height,
                text: (text || '').trim().replace(/\s+/g, ' ').slice(0, 80),
                tag: el.tagName.toLowerCase(), ...style(getComputedStyle(el))});
  };

  // 1. elements the user wants kept separate
  for (const el of qs(opts.separate)) {
    if (inMarked(el) || el.hasAttribute('data-s2d-kind') || !shown(el)) continue;
    const r = el.getBoundingClientRect();
    if (okRect(r)) push(el, 'part', r, el.innerText);
  }
  // 2. anything touchable becomes a button face
  if (opts.buttons) {
    const BTN = ['button', 'a[href]', '[role=button]', 'input', 'select', 'textarea', '[onclick]'];
    for (const el of qs(BTN)) {
      if (inMarked(el) || el.hasAttribute('data-s2d-kind') || !shown(el)) continue;
      const r = el.getBoundingClientRect();
      if (okRect(r)) push(el, 'button', r, el.innerText || el.value || el.placeholder);
    }
  }
  // 3. text: live values (always lifted out) and, in native mode, every other label
  const forced = qs(opts.values);
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  const iconFonts = new Set();
  for (const tn of nodes) {
    const t = tn.nodeValue.trim();
    const pe = tn.parentElement;
    if (!t || !pe || /^(SCRIPT|STYLE|NOSCRIPT|TITLE|svg|text)$/i.test(pe.tagName)) continue;
    if (inMarked(tn) || !shown(pe)) continue;
    const cs = getComputedStyle(pe);
    if (ICON_RE.test(cs.fontFamily)) {            // icon-font glyph: it's a graphic, keep it
      iconFonts.add(cs.fontFamily.split(',')[0].replace(/["']/g, '').trim());
      continue;
    }
    let kind = null;
    if (forced.some(v => v.contains(tn)) || (opts.autoValues && VALUE_RE.test(t))) kind = 'value';
    else if (opts.textMode === 'native') kind = 'text';
    if (!kind) continue;
    const span = document.createElement('span');
    tn.parentNode.insertBefore(span, tn);
    span.appendChild(tn);
    const range = document.createRange();
    range.selectNodeContents(span);
    const r = range.getBoundingClientRect();
    if (okRect(r)) push(span, kind, r, t);
    else span.removeAttribute('data-s2d-kind');
  }
  return {items, iconFonts: [...iconFonts],
          docW: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight,
          tailwindMissing: !!document.querySelector('script[src*="tailwind"]') && typeof tailwind === 'undefined'};
}
"""

FREEZE_CSS = """
*, *::before, *::after { animation: none !important; transition: none !important; caret-color: transparent !important; }
html, body { overflow: hidden !important; }
::-webkit-scrollbar { display: none !important; }
"""
HIDE_CSS = "[data-s2d-kind] { visibility: hidden !important; opacity: 0 !important; }"

KIND_COLOURS = {"button": (37, 99, 235), "part": (22, 163, 74), "value": (234, 88, 12), "text": (120, 120, 120)}


# --------------------------------------------------------------------------- helpers
def parse_wh(s):
    m = re.fullmatch(r"\s*(\d+)\s*[xX*]\s*(\d+)\s*", s or "")
    if not m:
        raise argparse.ArgumentTypeError(f"expected WIDTHxHEIGHT, got {s!r}")
    return int(m.group(1)), int(m.group(2))


def collect_html(src: Path, work: Path):
    if src.is_file() and src.suffix.lower() == ".zip":
        dest = work / "src"
        with zipfile.ZipFile(src) as z:
            z.extractall(dest)          # zipfile strips absolute and ../ member paths
        src = dest
    if src.is_file():
        return [src]
    files = sorted(p for p in src.rglob("*.htm*") if p.is_file() and "__MACOSX" not in p.parts)
    if not files:
        sys.exit(f"No .html files found in {src}")
    return files


def screen_name(html: Path):
    base = html.parent.name if html.stem.lower() in ("code", "index", "screen") else html.stem
    return re.sub(r"[^A-Za-z0-9]+", "_", base).strip("_")[:24] or "screen"


def box(item, s, pad, size):
    W, H = size
    x0 = max(0, math.floor(item["x"] * s) - pad)
    y0 = max(0, math.floor(item["y"] * s) - pad)
    x1 = min(W, math.ceil((item["x"] + item["w"]) * s) + pad)
    y1 = min(H, math.ceil((item["y"] + item["h"]) * s) + pad)
    return x0, y0, x1, y1


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


# --------------------------------------------------------------------------- per screen
def scale_of(a):
    panel_w, panel_h = a.size
    design_w, design_h = a.design or a.size
    return min(panel_w / design_w, panel_h / design_h)


def process(page, html: Path, prefix: str, out: Path, a, rows):
    design_w, design_h = a.design or a.size
    s = scale_of(a)
    size = (round(design_w * s), round(design_h * s))

    page.set_viewport_size({"width": design_w, "height": design_h})
    try:
        page.goto(html.resolve().as_uri(), wait_until="networkidle", timeout=a.timeout * 1000)
    except PWTimeout:
        print(f"  ! {html.name}: page still loading after {a.timeout}s, rendering what is there")
    page.add_style_tag(content=FREEZE_CSS)
    page.evaluate("document.fonts.ready.then(() => true)")
    page.wait_for_timeout(800)              # let Tailwind's CDN JIT finish styling

    info = page.evaluate(TAG_JS, {
        "separate": a.separate, "values": a.values, "buttons": not a.no_buttons,
        "autoValues": not a.no_auto_values, "textMode": a.text,
    })
    if info["tailwindMissing"]:
        print("  ! Tailwind CDN did not load - the page is unstyled. Render on a PC with internet.")
    for fam in info["iconFonts"]:
        if not page.evaluate("f => document.fonts.check(`24px \"${f}\"`)", fam):
            print(f"  ! icon font '{fam}' not loaded - icons will show as words. Render with internet.")
    if info["docW"] > design_w + 2 or info["docH"] > design_h + 2:
        print(f"  ! page content is {info['docW']}x{info['docH']} but the canvas is {design_w}x{design_h}; "
              f"anything outside is cut off. Ask Stitch for a fixed {design_w}x{design_h} layout or pass --design.")

    clip = {"x": 0, "y": 0, "width": design_w, "height": design_h}
    full = out / "check" / f"{prefix}_reference.png"
    page.screenshot(path=str(full), clip=clip)
    page.add_style_tag(content=HIDE_CSS)
    page.wait_for_timeout(100)
    bg_path = out / f"{prefix}_bg.png"
    page.screenshot(path=str(bg_path), clip=clip)

    full_img = Image.open(full).convert("RGB")
    bg_img = Image.open(bg_path).convert("RGB")
    if full_img.size != size:                # fractional scale can land 1 px off
        full_img, bg_img = full_img.resize(size), bg_img.resize(size)
        full_img.save(full)
        bg_img.save(bg_path)

    rows.append(dict(screen=prefix, id=f"{prefix}-00", kind="background", file=bg_path.name,
                     x=0, y=0, w=size[0], h=size[1], text="", font_family="", font_px="",
                     font_weight="", color="", bg_color="", source=html.name))

    composite = bg_img.copy()
    mask = Image.new("L", size, 255)        # 255 = compare this pixel in the self-check
    mdraw = ImageDraw.Draw(mask)
    counters = {"button": 0, "part": 0, "value": 0, "text": 0}
    placed = []
    for it in info["items"]:
        k = it["kind"]
        counters[k] += 1
        n = counters[k]
        pad = a.pad if k in ("button", "part") else 0
        x0, y0, x1, y1 = box(it, s, pad, size)
        if x1 <= x0 or y1 <= y0:
            continue
        files = []
        if k in ("button", "part"):
            crop = full_img.crop((x0, y0, x1, y1))
            if k == "button":
                f0 = f"{prefix}_btn{n:02d}_s0.png"
                crop.save(out / f0)
                files.append(f0)
                if a.pressed > 0:
                    f1 = f"{prefix}_btn{n:02d}_s1.png"
                    ImageEnhance.Brightness(crop).enhance(a.pressed).save(out / f1)
                    files.append(f1)
            else:
                f0 = f"{prefix}_part{n:02d}.png"
                crop.save(out / f0)
                files.append(f0)
            composite.paste(crop, (x0, y0))
        else:
            mdraw.rectangle((x0 - 2, y0 - 2, x1 + 1, y1 + 1), fill=0)   # native element goes here
        rid = f"{prefix}-{len(placed) + 1:02d}"
        placed.append((rid, k, (x0, y0, x1, y1)))
        rows.append(dict(screen=prefix, id=rid, kind=k, file=" | ".join(files),
                         x=x0, y=y0, w=x1 - x0, h=y1 - y0, text=it["text"],
                         font_family=it["font_family"] if k in ("value", "text") else "",
                         font_px=round(it["font_px"] * s, 1) if k in ("value", "text") else "",
                         font_weight=it["font_weight"] if k in ("value", "text") else "",
                         color=it["color"] if k in ("value", "text") else "",
                         bg_color=it["bg_color"] if k == "button" else "",
                         source=html.name))

    # self-check: background + cut-outs must rebuild the original render
    diff = ImageChops.difference(composite, full_img).convert("L").point(lambda v: 255 if v > 24 else 0)
    diff = ImageChops.multiply(diff, mask)
    bad = diff.size[0] * diff.size[1] - diff.histogram()[0]
    total = (mask.size[0] * mask.size[1] - mask.histogram()[0]) or 1
    pct = 100 * bad / total

    # placement map
    mp = bg_img.convert("RGBA")
    ov = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = font(11)
    for rid, k, (x0, y0, x1, y1) in placed:
        c = KIND_COLOURS[k]
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=c + (50,), outline=c + (255,), width=2)
        label = rid.split("-")[1]
        tw = d.textlength(label, font=f)
        d.rectangle((x0, y0, x0 + tw + 6, y0 + 14), fill=c + (235,))
        d.text((x0 + 3, y0 + 1), label, fill=(255, 255, 255, 255), font=f)
    Image.alpha_composite(mp, ov).convert("RGB").save(out / "check" / f"{prefix}_map.png")

    print(f"  {prefix}  {html.name}: {counters['button']} buttons, {counters['part']} parts, "
          f"{counters['value']} values, {counters['text']} texts | rebuild mismatch {pct:.2f}% of pixels")


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Slice Google Stitch screens into Delta DIAScreen picture-bank PNGs.")
    ap.add_argument("input", type=Path, help="Stitch download .zip, a folder of screens, or one .html")
    ap.add_argument("-o", "--out", type=Path, default=Path("dia_export"), help="output folder")
    ap.add_argument("--size", type=parse_wh, default=(1024, 600), help="HMI resolution (default 1024x600)")
    ap.add_argument("--design", type=parse_wh, help="render at this size and scale down to --size "
                    "(e.g. 1280x800 if the Stitch screen was designed larger than the panel)")
    ap.add_argument("--separate", action="append", default=[], metavar="CSS",
                    help="CSS selector to cut out as its own picture (repeatable), e.g. '.status-pill'")
    ap.add_argument("--values", action="append", default=[], metavar="CSS",
                    help="CSS selector whose text is a live value (repeatable)")
    ap.add_argument("--no-auto-values", action="store_true", help="don't auto-detect numbers as live values")
    ap.add_argument("--text", choices=["bake", "native"], default="bake",
                    help="bake: static labels stay in the background (looks identical). "
                         "native: every label is lifted out for DIAScreen text elements (editable, multi-language)")
    ap.add_argument("--no-buttons", action="store_true", help="leave buttons/links baked into the background")
    ap.add_argument("--pad", type=int, default=2, help="extra px around cut-outs for anti-aliasing/shadows (default 2)")
    ap.add_argument("--pressed", type=float, default=0.85,
                    help="brightness of the generated pressed state (0 = don't make one; default 0.85)")
    ap.add_argument("--timeout", type=int, default=20, help="seconds to wait for CDNs (default 20)")
    a = ap.parse_args()

    if not a.input.exists():
        sys.exit(f"Not found: {a.input}")
    a.out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="stitch2dia_"))
    rows = []
    try:
        htmls = collect_html(a.input, work)
        print(f"{len(htmls)} screen(s) -> {a.out}  at {a.size[0]}x{a.size[1]}")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for i, h in enumerate(htmls, 1):
                prefix = f"S{i:02d}"
                sub = a.out / f"{prefix}_{screen_name(h)}"
                (sub / "check").mkdir(parents=True, exist_ok=True)
                ctx = browser.new_context(device_scale_factor=scale_of(a))
                page = ctx.new_page()
                process(page, h, prefix, sub, a, rows)
                ctx.close()
            browser.close()
    finally:
        shutil.rmtree(work, ignore_errors=True)

    cols = ["screen", "id", "kind", "file", "x", "y", "w", "h", "text",
            "font_family", "font_px", "font_weight", "color", "bg_color", "source"]
    with open(a.out / "placement.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"placement.csv: {len(rows)} rows. Import the PNGs in each S.. folder (not check/) into the picture bank.")


if __name__ == "__main__":
    main()
