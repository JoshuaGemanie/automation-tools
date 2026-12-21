"""Replace every masked group with a transparent PNG <image> rendered by Chromium.

DIAScreen's Qt5 SVG renderer ignores `mask`, so glows/soft shadows from Chromium's PDF come out
as solid shapes. Chromium renders masks correctly, so each top-level masked group is drawn alone
on a transparent background and swapped for an <image> at the same place and z-order.
"""
import base64
import io
import math
import tempfile
from pathlib import Path

from PIL import Image

_MARK_JS = r"""
() => {
  const svg = document.documentElement;
  const els = [...svg.querySelectorAll('[mask]')].filter(e => !e.parentElement.closest('[mask]'));
  return els.map((e, i) => {
    e.setAttribute('data-fm', i);
    const r = e.getBoundingClientRect();
    return {i, x: r.left, y: r.top, w: r.width, h: r.height};
  });
}
"""
_SOLO_JS = r"""
(i) => {
  const svg = document.documentElement;
  const keep = svg.querySelector(`[data-fm="${i}"]`);
  for (const el of svg.querySelectorAll('*')) {
    if (el.closest('defs,mask,clipPath')) continue;
    const related = el === keep || el.contains(keep) || keep.contains(el);
    el.style.visibility = related ? 'visible' : 'hidden';
  }
}
"""
_RESTORE_JS = r"""
() => { for (const el of document.documentElement.querySelectorAll('*')) el.style.removeProperty('visibility'); }
"""
_SWAP_JS = r"""
(items) => {
  const NS = 'http://www.w3.org/2000/svg', XL = 'http://www.w3.org/1999/xlink';
  const svg = document.documentElement;
  for (const it of items) {
    const g = svg.querySelector(`[data-fm="${it.i}"]`);
    const parent = g.parentNode;
    const inv = parent.getScreenCTM().inverse();      // screen px -> parent's user space
    const img = document.createElementNS(NS, 'image');
    img.setAttribute('x', it.x); img.setAttribute('y', it.y);
    img.setAttribute('width', it.w); img.setAttribute('height', it.h);
    img.setAttribute('preserveAspectRatio', 'none');
    img.setAttributeNS(XL, 'xlink:href', it.href);
    img.setAttribute('transform', `matrix(${inv.a},${inv.b},${inv.c},${inv.d},${inv.e},${inv.f})`);
    parent.replaceChild(img, g);
  }
  for (const m of [...svg.querySelectorAll('mask')]) m.remove();
  for (const el of svg.querySelectorAll('[data-fm]')) el.removeAttribute('data-fm');
  for (const el of svg.querySelectorAll('[style]')) if (!el.getAttribute('style').trim()) el.removeAttribute('style');
  return new XMLSerializer().serializeToString(svg);
}
"""


def _box(b, pad, W, H):
    x0 = max(0, math.floor(b["x"]) - pad)
    y0 = max(0, math.floor(b["y"]) - pad)
    x1 = min(W, math.ceil(b["x"] + b["w"]) + pad)
    y1 = min(H, math.ceil(b["y"] + b["h"]) + pad)
    return x0, y0, x1, y1


def _open_edges_clear(png: bytes, box, W, H) -> bool:
    """True when alpha is 0 along every side that is not pinned to the canvas edge."""
    a = Image.open(io.BytesIO(png)).convert("RGBA").getchannel("A")
    w, h = a.size
    x0, y0, x1, y1 = box
    sides = []
    if y0 > 0: sides.append(a.crop((0, 0, w, 1)))
    if y1 < H: sides.append(a.crop((0, h - 1, w, h)))
    if x0 > 0: sides.append(a.crop((0, 0, 1, h)))
    if x1 < W: sides.append(a.crop((w - 1, 0, w, h)))
    return all(s.getextrema()[1] == 0 for s in sides)


def flatten_masks(browser, svg: str, size: tuple[int, int], scale: float = 2,
                  pad: int = 12, max_pad: int = 64) -> tuple[str, int]:
    W, H = size
    if "mask=" not in svg:
        return svg, 0
    with tempfile.TemporaryDirectory(prefix="s2s_flat_") as td:
        f = Path(td) / "in.svg"
        f.write_text(svg, encoding="utf-8")
        ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=scale)
        try:
            pg = ctx.new_page()
            pg.goto(f.as_uri())
            pg.wait_for_timeout(200)
            boxes = pg.evaluate(_MARK_JS)
            items = []
            for b in boxes:
                pg.evaluate(_SOLO_JS, b["i"])
                p = pad
                while True:
                    box = _box(b, p, W, H)
                    x0, y0, x1, y1 = box
                    if x1 <= x0 or y1 <= y0:
                        png = None
                        break
                    png = pg.screenshot(clip={"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0},
                                        omit_background=True)
                    if p >= max_pad or _open_edges_clear(png, box, W, H):
                        break
                    p = min(max_pad, p + pad)
                pg.evaluate(_RESTORE_JS)
                if png is None:
                    continue
                items.append({"i": b["i"], "x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0,
                              "href": "data:image/png;base64," + base64.b64encode(png).decode()})
            out = pg.evaluate(_SWAP_JS, items)
        finally:
            ctx.close()
    prolog = svg[:svg.index("<svg")] if svg.lstrip().startswith("<?xml") else '<?xml version="1.0" encoding="UTF-8"?>\n'
    return prolog + out, len(items)
