"""A rough SVG picture of an element, to look at without QElectroTech (lines, rects, texts, terminals)."""
import os
from xml.sax.saxutils import escape

from .check import num

MARGIN = 20


def _font_px(font):
    try:
        return int(font.split(",")[1])
    except (IndexError, ValueError):
        return 7


def svg(defn):
    w, h = int(num(defn.get("width"))), int(num(defn.get("height")))
    hx, hy = int(num(defn.get("hotspot_x"))), int(num(defn.get("hotspot_y")))
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%d %d %d %d" '
           'font-family="sans-serif">' % (2 * w + 2 * MARGIN, 2 * h + 2 * MARGIN,
                                           -hx - MARGIN // 2, -hy - MARGIN, w + MARGIN, h + 2 * MARGIN)]
    out.append('<rect x="%d" y="%d" width="%d" height="%d" fill="white" stroke="#ddd" stroke-dasharray="2"/>'
               % (-hx, -hy, w, h))
    desc = defn.find("description")
    if desc is None:
        return "\n".join(out) + "\n</svg>\n"
    for e in desc:
        a = e.attrib
        if e.tag == "rect":
            out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="black"/>'
                       % (a.get("x"), a.get("y"), a.get("width"), a.get("height")))
        elif e.tag == "line":
            out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="black"/>'
                       % (a.get("x1"), a.get("y1"), a.get("x2"), a.get("y2")))
        elif e.tag == "text":
            x, y, rot = num(a.get("x")), num(a.get("y")), num(a.get("rotation"))
            tr = ' transform="rotate(%g %g %g)"' % (rot, x, y) if rot else ""
            out.append('<text x="%g" y="%g" font-size="%d"%s>%s</text>'
                       % (x, y, _font_px(a.get("font", "")), tr, escape(a.get("text", ""))))
        elif e.tag == "dynamic_text":
            out.append('<text x="%s" y="%g" font-size="9" font-weight="bold" fill="#0000cc">-A1</text>'
                       % (a.get("x", "0"), num(a.get("y")) + 9))
        elif e.tag == "terminal":
            out.append('<circle cx="%s" cy="%s" r="2" fill="red"/>' % (a.get("x"), a.get("y")))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def write(defn, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg(defn))
    return path
