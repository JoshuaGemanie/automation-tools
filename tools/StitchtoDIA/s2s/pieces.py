"""Export one element of the open Stitch page as its own transparent, DIAScreen-safe SVG, per state.

Isolation works by visibility: everything outside the element's subtree is hidden, nested pieces inside
it are hidden too, and (for panels) native text is made transparent. The page background is made
transparent so the PDF has no page rectangle. The pressed/hover state is Stitch's own design: the
element's :active (:hover) pseudo-class is forced through DevTools so Tailwind's `active:` rules apply,
whatever their order or variant prefix (md:active:, group-active:, ...).
"""
import base64
import io
import math
import re
from dataclasses import dataclass, field

from PIL import Image

from .elements import Element
from .flatten import flatten_masks
from .render import print_pdf
from .vectorise import audit, fix_mask_backdrops, pdf_to_svg

DARKEN = 0.85
STATE_PREFIX = {"pressed": "active", "hover": "hover"}

_ISO_JS = """
(css) => { let s = document.getElementById('s2d-iso');
  if (!s) { s = document.createElement('style'); s.id = 's2d-iso'; document.head.appendChild(s); }
  s.textContent = css; }
"""
_UNISO_JS = "() => { const s = document.getElementById('s2d-iso'); if (s) s.remove(); }"

# bounding box of the subtree including box-shadows (glows reach outside the layout box)
_EXTENT_JS = r"""
(id) => {
  const root = document.querySelector(`[data-s2d-id="${id}"]`);
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const el of [root, ...root.querySelectorAll('*')]) {
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue;
    const r = el.getBoundingClientRect(); if (r.width < 0.5 && r.height < 0.5) continue;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden') continue;
    let l = 0, t = 0, rr = 0, b = 0;
    const sh = cs.boxShadow;
    if (sh && sh !== 'none') for (const part of sh.split(/,(?![^(]*\))/)) {
      const nums = (part.match(/-?\d*\.?\d+px/g) || []).map(parseFloat);
      if (nums.length < 2 || /inset/.test(part)) continue;
      const [ox, oy, blur = 0, spread = 0] = nums;
      l = Math.max(l, blur + spread - ox); rr = Math.max(rr, blur + spread + ox);
      t = Math.max(t, blur + spread - oy); b = Math.max(b, blur + spread + oy);
    }
    x0 = Math.min(x0, r.left - l); y0 = Math.min(y0, r.top - t);
    x1 = Math.max(x1, r.right + rr); y1 = Math.max(y1, r.bottom + b);
  }
  return [x0, y0, x1, y1];
}
"""

_forced: list = []          # [(cdp_session, nodeId)] currently holding a forced pseudo-class


@dataclass
class Piece:
    svg: str
    box: tuple[int, int, int, int]
    generated: bool = False
    problems: list[str] = field(default_factory=list)


def isolate(page, el: Element, text_mode: str) -> None:
    """Hide everything except the element's subtree. Descendants that hide themselves stay hidden;
    exported descendants (nested pieces) are hidden for every kind; a panel's native text goes transparent."""
    S = f'[data-s2d-id="{el.id}"]'
    css = (f"*:not({S}):not({S} *) {{ visibility: hidden !important; }} {S} {{ visibility: visible !important; }} "
           f"html, body {{ background: transparent !important; }} "
           f"{S} [data-s2d-id], {S} [data-s2d-id] * {{ visibility: hidden !important; }}")
    if el.kind == "panel" and text_mode == "native":
        css += (f" {S}[data-s2d-textparent], {S} [data-s2d-textparent] {{ color: transparent !important; "
                f"-webkit-text-fill-color: transparent !important; text-shadow: none !important; }}")
    page.evaluate(_ISO_JS, css)


def set_state(page, el: Element, state: str) -> None:
    """Force the real :active / :hover pseudo-class on the element through DevTools."""
    if state not in STATE_PREFIX:
        return
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
    nid = cdp.send("DOM.querySelector", {"nodeId": root, "selector": f'[data-s2d-id="{el.id}"]'})["nodeId"]
    cdp.send("CSS.forcePseudoState", {"nodeId": nid, "forcedPseudoClasses": [STATE_PREFIX[state]]})
    _forced.append((cdp, nid))
    page.wait_for_timeout(50)


def restore(page) -> None:
    page.evaluate(_UNISO_JS)
    while _forced:
        cdp, nid = _forced.pop()
        try:
            cdp.send("CSS.forcePseudoState", {"nodeId": nid, "forcedPseudoClasses": []})
        finally:
            cdp.detach()


def _extent(page, el: Element, dw: int, dh: int) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = page.evaluate(_EXTENT_JS, el.id)
    return max(0.0, x0), max(0.0, y0), min(float(dw), x1), min(float(dh), y1)


def _panel_box(css: tuple[float, float, float, float], scale: float, size) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = css
    X0, Y0 = max(0, math.floor(x0 * scale)), max(0, math.floor(y0 * scale))
    X1, Y1 = min(size[0], math.ceil(x1 * scale)), min(size[1], math.ceil(y1 * scale))
    return X0, Y0, max(0, X1 - X0), max(0, Y1 - Y0)


def _crop(svg: str, box: tuple[int, int, int, int], scale: float) -> str:
    x, y, w, h = box
    k = 0.75 / scale                      # panel px -> PDF pt in design space
    start = svg.index("<svg")
    end = svg.index(">", start)
    head = svg[start:end]
    head = re.sub(r'\swidth="[^"]*"', f' width="{w}"', head, count=1)
    head = re.sub(r'\sheight="[^"]*"', f' height="{h}"', head, count=1)
    head = re.sub(r'\sviewBox="[^"]*"', f' viewBox="{x * k:g} {y * k:g} {w * k:g} {h * k:g}"', head, count=1)
    return svg[:start] + head + svg[end:]


def render_piece(browser, page, el: Element, state: str, dw: int, dh: int, size: tuple[int, int],
                 text_mode: str = "native", box: tuple[int, int, int, int] | None = None) -> tuple[str, tuple[int, int, int, int]]:
    """Print one element in one state; returns (DIAScreen-safe SVG cropped to box, box in panel px)."""
    scale = size[0] / dw
    try:
        isolate(page, el, text_mode)
        set_state(page, el, state)
        if box is None:
            box = _panel_box(_extent(page, el, dw, dh), scale, size)
        pdf = print_pdf(page, dw, dh)
    finally:
        restore(page)
    svg = _crop(pdf_to_svg(pdf, size), box, scale)
    svg, _ = fix_mask_backdrops(svg)
    svg, _ = flatten_masks(browser, svg, (box[2], box[3]))
    return svg, box


def state_box(page, el: Element, state: str, dw: int, dh: int, size, text_mode: str) -> tuple[int, int, int, int]:
    scale = size[0] / dw
    try:
        isolate(page, el, text_mode)
        set_state(page, el, state)
        return _panel_box(_extent(page, el, dw, dh), scale, size)
    finally:
        restore(page)


def union(a, b):
    x0, y0 = min(a[0], b[0]), min(a[1], b[1])
    x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
    return x0, y0, x1 - x0, y1 - y0


def export_element(browser, page, el: Element, states: list[str], dw: int, dh: int, size: tuple[int, int],
                   text_mode: str = "native") -> dict[str, Piece]:
    """All requested states of one element, sharing one box. A pressed state identical to normal is generated."""
    box = None
    for st in states:
        b = state_box(page, el, st, dw, dh, size, text_mode)
        box = b if box is None else union(box, b)
    out: dict[str, Piece] = {}
    for st in states:
        svg, _ = render_piece(browser, page, el, st, dw, dh, size, text_mode, box)
        generated = False
        if st != "normal" and svg == out["normal"].svg:
            svg, generated = darken_svg(out["normal"].svg), True
        out[st] = Piece(svg, box, generated, audit(svg))
    return out


def _dark_hex(m):
    r, g, b = (int(m.group(2)[i:i + 2], 16) for i in (0, 2, 4))
    return f'{m.group(1)}="#{round(r * DARKEN):02x}{round(g * DARKEN):02x}{round(b * DARKEN):02x}"'


def _dark_img(m):
    img = Image.open(io.BytesIO(base64.b64decode(m.group(2)))).convert("RGBA")
    rgb = img.convert("RGB").point(lambda v: round(v * DARKEN))
    rgb.putalpha(img.getchannel("A"))
    buf = io.BytesIO()
    rgb.save(buf, "PNG")
    return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"


def darken_svg(svg: str, factor: float = DARKEN) -> str:
    global DARKEN
    old, DARKEN = DARKEN, factor
    try:
        svg = re.sub(r'\b(fill|stroke|stop-color|flood-color)="#([0-9a-fA-F]{6})"', _dark_hex, svg)
        return re.sub(r'data:image/(png|jpeg);base64,([A-Za-z0-9+/=]+)', _dark_img, svg)
    finally:
        DARKEN = old
