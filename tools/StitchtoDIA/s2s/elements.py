"""Find the controls, indicators and panels of a Stitch page and measure them on the panel grid.

Runs one pass in the browser (document order, so ancestors are classified before descendants),
marks every exported node with data-s2d-id="E05" and every native text run with data-s2d-text.
"""
import math
import re
from dataclasses import dataclass, field

FIND_JS = r"""
(opts) => {
  const W = innerWidth, H = innerHeight;
  // only the FIRST family counts: Tailwind's default stack ends in "Segoe UI Symbol", which is not an icon font
  const ICON_RE = /material (symbols|icons)|^icons?$|font ?awesome|glyphicons|^(fa|bi|mdi)$/i;
  const firstFamily = (cs) => (cs.fontFamily || '').split(',')[0].replace(/["']/g, '').trim();
  const isIconFont = (cs) => ICON_RE.test(firstFamily(cs));
  const matchesAny = (el, list) => list.some(s => { try { return el.matches(s); } catch (e) { return false; } });
  const hex = (c) => {
    const m = (c || '').match(/rgba?\(([^)]+)\)/); if (!m) return '';
    const p = m[1].split(',').map(parseFloat);
    if (p.length > 3 && p[3] === 0) return '';
    return '#' + p.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  };
  const shown = (el, r) => {
    const cs = getComputedStyle(el);
    return cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.01 &&
           r.width >= 1 && r.height >= 1 && r.right > 0 && r.bottom > 0 && r.left < W && r.top < H;
  };
  const classesOf = (el) => [el, ...el.querySelectorAll('*')].map(e => e.getAttribute('class') || '').join(' ');
  const onlyTextInside = (el) => [...el.querySelectorAll('*')].every(c => /^(span|i|b|strong|em|svg|path|small|sup|sub)$/i.test(c.tagName));
  const isButton = (el) => {
    const t = el.tagName.toLowerCase();
    if (t === 'button' || (t === 'a' && el.hasAttribute('href')) || el.getAttribute('role') === 'button' || el.hasAttribute('onclick')) return true;
    if (t === 'input' && /^(checkbox|radio|button|submit)$/i.test(el.type)) return true;
    if (t === 'label' && el.querySelector('input[type=checkbox],input[type=radio]')) return true;
    return false;
  };
  const visibleText = (el) => {               // innerText minus icon-font glyph names (e.g. "sync_alt")
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); const parts = [];
    while (w.nextNode()) { const p = w.currentNode.parentElement; if (p && !isIconFont(getComputedStyle(p))) parts.push(w.currentNode.nodeValue); }
    return parts.join(' ').trim().replace(/\s+/g, ' ').slice(0, 80);
  };
  const enclosingKind = (el) => { const a = el.parentElement && el.parentElement.closest('[data-s2d-kind]'); return a ? a.getAttribute('data-s2d-kind') : ''; };

  const pos = new Map();                       // document order of every element and text node
  { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    let i = 0; while (w.nextNode()) pos.set(w.currentNode, i++); }
  const out = [];
  let n = 0;
  for (const el of document.querySelectorAll('body *')) {
    if (/^(script|style|noscript|template|br|wbr)$/i.test(el.tagName)) continue;
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue;   // svg internals belong to the svg
    if (matchesAny(el, opts.exclude)) continue;
    const r = el.getBoundingClientRect();
    if (!shown(el, r)) continue;
    const cs = getComputedStyle(el);
    const bg = hex(cs.backgroundColor), border = parseFloat(cs.borderTopWidth) > 0 && hex(cs.borderTopColor);
    const radius = parseFloat(cs.borderTopLeftRadius) || 0;
    const area = r.width * r.height, canvas = W * H;
    const inside = enclosingKind(el);
    const inControl = inside === 'button' || inside === 'indicator' || inside === 'lamp' || inside === 'icon';
    const forced = matchesAny(el, opts.include);
    let kind = '';
    for (const [k, sel] of Object.entries(opts.asKind)) if (matchesAny(el, [sel])) kind = k;
    if (!kind) {
      if (isButton(el)) kind = 'button';
      else if (el.tagName.toLowerCase() === 'input' && el.type === 'range') kind = 'slider';
      else if (inControl && !forced) continue;                       // part of a control's face
      else if (bg && radius >= Math.min(r.width, r.height) / 2 - 0.5 && r.width <= 24 && r.height <= 24) kind = 'lamp';
      else if ((bg || border) && r.height <= 48 && r.width <= 320 && radius > 0 && onlyTextInside(el) && el.textContent.trim()) kind = 'indicator';
      else if (el.tagName.toLowerCase() === 'svg' || isIconFont(cs)) kind = 'icon';
      else if ((bg || border) && area >= 0.005 * canvas && area < 0.95 * canvas) kind = 'panel';
      else if (forced) kind = 'panel';
      else continue;
    }
    n += 1;
    const id = 'E' + String(n).padStart(2, '0');
    el.setAttribute('data-s2d-id', id); el.setAttribute('data-s2d-kind', kind);
    const cls = classesOf(el);
    out.push({id, order: pos.get(el), kind, tag: el.tagName.toLowerCase(), html_id: el.id || '',
              text: kind === 'icon' ? '' : (visibleText(el) || el.value || ''),
              x: r.left, y: r.top, w: r.width, h: r.height,
              has_active: /(^|\s|:)active:/.test(cls), has_hover: /(^|\s|:)hover:/.test(cls), parent: inside ? (el.parentElement.closest('[data-s2d-id]') || {}).getAttribute?.('data-s2d-id') || '' : ''});
  }
  for (const e of out) e.children = [...document.querySelector(`[data-s2d-id="${e.id}"]`).querySelectorAll('[data-s2d-id]')].map(d => d.getAttribute('data-s2d-id'));

  // native text: every text run not inside a control. Measured with a Range so the layout is NOT touched;
  // the parent element is marked so panel isolation can make its text transparent.
  const texts = [];
  if (opts.textMode === 'native') {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const tn of nodes) {
      const t = tn.nodeValue.trim(), pe = tn.parentElement;
      if (!t || !pe || /^(script|style|noscript|title|svg|text)$/i.test(pe.tagName)) continue;
      const ek = (pe.closest('[data-s2d-kind]') || {getAttribute: () => ''}).getAttribute('data-s2d-kind');
      if (ek === 'button' || ek === 'indicator' || ek === 'lamp' || ek === 'icon') continue;
      const cs = getComputedStyle(pe);
      if (isIconFont(cs) || cs.visibility === 'hidden' || cs.display === 'none') continue;
      const range = document.createRange(); range.selectNodeContents(tn);
      const r = range.getBoundingClientRect();
      if (!(r.width >= 1 && r.height >= 1)) continue;
      pe.setAttribute('data-s2d-textparent', '');
      texts.push({order: pos.get(tn), text: t.replace(/\s+/g, ' ').slice(0, 120), font_family: firstFamily(cs),
                  font_px: parseFloat(cs.fontSize) || 0, font_weight: cs.fontWeight, color: hex(cs.color), align: cs.textAlign,
                  x: r.left, y: r.top, w: r.width, h: r.height});
    }
  }
  return {elements: out, texts};
}
"""


@dataclass
class Element:
    id: str
    kind: str
    tag: str
    html_id: str
    text: str
    css_box: tuple[float, float, float, float]
    box: tuple[int, int, int, int]
    has_active: bool = False
    has_hover: bool = False
    children: list[str] = field(default_factory=list)
    order: int = 0                      # position in the Stitch document (elements and text interleaved)


@dataclass
class TextRun:
    text: str
    font_family: str
    font_px: float
    font_weight: str
    color: str
    align: str
    box: tuple[int, int, int, int]
    order: int = 0


def panel_box(x: float, y: float, w: float, h: float, scale: float, size: tuple[int, int]) -> tuple[int, int, int, int]:
    """CSS px box -> integer panel-pixel box, clamped to the canvas."""
    pw, ph = size
    x0 = max(0, math.floor(x * scale))
    y0 = max(0, math.floor(y * scale))
    x1 = min(pw, math.ceil((x + w) * scale))
    y1 = min(ph, math.ceil((y + h) * scale))
    return x0, y0, max(0, x1 - x0), max(0, y1 - y0)


def safe_id(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", s).strip("-")[:32]


def find_elements(page, dw: int, dh: int, scale: float, include: list[str], exclude: list[str],
                  as_kind: dict[str, str], text_mode: str) -> tuple[list[Element], list[TextRun]]:
    size = (round(dw * scale), round(dh * scale))
    res = page.evaluate(FIND_JS, {"include": include, "exclude": exclude, "asKind": as_kind, "textMode": text_mode})
    els, texts = [], []
    for e in res["elements"]:
        box = panel_box(e["x"], e["y"], e["w"], e["h"], scale, size)
        if box[2] == 0 or box[3] == 0:
            continue
        els.append(Element(e["id"], e["kind"], e["tag"], safe_id(e["html_id"]), e["text"],
                           (e["x"], e["y"], e["w"], e["h"]), box, e["has_active"], e["has_hover"], e["children"], e["order"]))
    for t in res["texts"]:
        texts.append(TextRun(t["text"], t["font_family"], round(t["font_px"] * scale, 1), t["font_weight"], t["color"],
                             t["align"], panel_box(t["x"], t["y"], t["w"], t["h"], scale, size), t["order"]))
    return els, texts
