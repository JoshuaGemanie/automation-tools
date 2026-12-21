import base64
import io

from PIL import Image

from s2s.elements import find_elements
from s2s.inputs import Screen
from s2s.pieces import darken_svg, export_element, render_piece
from s2s.render import open_screen
from helpers import chromium_png

TW = '<script src="https://cdn.tailwindcss.com"></script>'
BODY = '<body style="margin:0;background:#0b1326;width:1024px;height:600px">{inner}</body>'


def _open(browser, tmp_path, inner, head=""):
    f = tmp_path / "p.html"
    f.write_text(f"<!doctype html><html><head>{head}</head>{BODY.format(inner=inner)}</html>", encoding="utf-8")
    return open_screen(browser, Screen("p", f), (1024, 600), None)


def _find(o, **kw):
    kw.setdefault("include", []); kw.setdefault("exclude", []); kw.setdefault("as_kind", {}); kw.setdefault("text_mode", "native")
    return find_elements(o.page, o.dw, o.dh, o.scale, **kw)[0]


MAGENTA = (255, 0, 255)


def test_piece_is_transparent_and_cropped(browser, tmp_path):
    inner = '<button style="position:absolute;left:50px;top:30px;width:100px;height:40px;background:#1a56db;border:0;border-radius:20px"></button>'
    with _open(browser, tmp_path, inner) as o:
        el = _find(o)[0]
        svg, box = render_piece(browser, o.page, el, "normal", o.dw, o.dh, (1024, 600), text_mode="native")
    assert box == (50, 30, 100, 40)
    img = chromium_png(browser, svg, (100, 40), bg="#f0f")
    assert img.getpixel((0, 0)) == MAGENTA and img.getpixel((50, 20)) == (26, 86, 219)


def test_pressed_uses_active_classes(browser, tmp_path):
    inner = '<button class="absolute left-[50px] top-[30px] w-[100px] h-[40px] bg-blue-700 active:bg-red-600 border-0"></button>'
    with _open(browser, tmp_path, inner, TW) as o:
        el = _find(o)[0]
        assert el.has_active
        out = export_element(browser, o.page, el, ["normal", "pressed"], o.dw, o.dh, (1024, 600), "native")
    assert out["pressed"].generated is False and "#dc2626" in out["pressed"].svg.lower()
    assert "#dc2626" not in out["normal"].svg.lower()


def test_translate_only_pressed_not_generated(browser, tmp_path):
    inner = '<button class="absolute left-[50px] top-[30px] w-[100px] h-[40px] bg-blue-700 active:translate-y-0.5 border-0"></button>'
    with _open(browser, tmp_path, inner, TW) as o:
        el = _find(o)[0]
        out = export_element(browser, o.page, el, ["normal", "pressed"], o.dw, o.dh, (1024, 600), "native")
    assert out["pressed"].generated is False and out["pressed"].svg != out["normal"].svg
    assert out["pressed"].box == out["normal"].box == (50, 30, 100, 42)      # union of both states


def test_no_active_classes_generates_darker(browser, tmp_path):
    inner = '<button style="position:absolute;left:50px;top:30px;width:100px;height:40px;background:#1a56db;border:0"></button>'
    with _open(browser, tmp_path, inner) as o:
        el = _find(o)[0]
        out = export_element(browser, o.page, el, ["normal", "pressed"], o.dw, o.dh, (1024, 600), "native")
    assert out["pressed"].generated is True and "#1649ba" in out["pressed"].svg.lower()


def test_panel_excludes_children_and_text(browser, tmp_path):
    inner = ('<div style="position:absolute;left:20px;top:20px;width:400px;height:300px;background:#1b2238">'
             '<p style="position:absolute;left:20px;top:20px;margin:0;color:#fff;font:bold 40px Arial">TITLE</p>'
             '<button style="position:absolute;left:20px;top:180px;width:120px;height:40px;background:#1a56db;border:0"></button></div>')
    with _open(browser, tmp_path, inner) as o:
        els = _find(o)
        panel = next(e for e in els if e.kind == "panel")
        svg, box = render_piece(browser, o.page, panel, "normal", o.dw, o.dh, (1024, 600), text_mode="native")
    assert box == (20, 20, 400, 300)
    img = chromium_png(browser, svg, (400, 300), bg="#f0f")
    assert img.getpixel((80, 200)) == (27, 34, 56)       # button hidden: panel background shows, no button blue
    assert img.getpixel((40, 40)) == (27, 34, 56)        # text area shows panel background only
    assert img.getpixel((390, 290)) == (27, 34, 56)


def test_darken_svg_hex_and_png():
    assert darken_svg('<rect fill="#FFFFFF" stroke="#000000"/>') == '<rect fill="#d9d9d9" stroke="#000000"/>'
    buf = io.BytesIO(); Image.new("RGBA", (2, 2), (255, 255, 255, 255)).save(buf, "PNG")
    svg = f'<image href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/>'
    out = darken_svg(svg)
    b64 = out.split("base64,")[1].split('"')[0]
    assert Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA").getpixel((0, 0)) == (217, 217, 217, 255)


def test_nested_button_outer_piece_excludes_inner(browser, tmp_path):
    inner = ('<div id="outer" onclick="1" style="position:absolute;left:100px;top:100px;width:200px;height:100px;background:#333333">'
             '<button id="inner" style="position:absolute;left:20px;top:20px;width:80px;height:30px;background:#ff0000;border:0"></button></div>')
    with _open(browser, tmp_path, inner) as o:
        els = _find(o)
        outer = next(e for e in els if e.html_id == "outer")
        svg, box = render_piece(browser, o.page, outer, "normal", o.dw, o.dh, (1024, 600), text_mode="native")
    img = chromium_png(browser, svg, (200, 100), bg="#f0f")
    assert img.getpixel((50, 30)) == (51, 51, 51)        # inner button hidden: outer background shows


def test_pressed_wins_regardless_of_class_order(browser, tmp_path):
    inner = '<button class="absolute left-[50px] top-[30px] w-[100px] h-[40px] bg-blue-700 active:bg-blue-500 border-0"></button>'
    with _open(browser, tmp_path, inner, TW) as o:
        el = _find(o)[0]
        out = export_element(browser, o.page, el, ["normal", "pressed"], o.dw, o.dh, (1024, 600), "native")
    assert out["pressed"].generated is False and "#3b82f6" in out["pressed"].svg.lower()


def test_pressed_with_variant_prefixes(browser, tmp_path):
    inner = ('<button class="group absolute left-[50px] top-[30px] w-[100px] h-[40px] bg-blue-700 md:active:bg-red-600 border-0">'
             '<span class="block w-5 h-5 bg-white group-active:bg-green-500"></span></button>')
    with _open(browser, tmp_path, inner, TW) as o:
        el = _find(o)[0]
        out = export_element(browser, o.page, el, ["normal", "pressed"], o.dw, o.dh, (1024, 600), "native")
    p = out["pressed"].svg.lower()
    assert out["pressed"].generated is False and "#dc2626" in p and "#22c55e" in p


def test_isolation_keeps_hidden_descendants_hidden(browser, tmp_path):
    inner = ('<button style="position:absolute;left:50px;top:30px;width:100px;height:40px;background:#1a56db;border:0">'
             '<span style="position:absolute;left:10px;top:10px;width:20px;height:20px;background:#ff0000;visibility:hidden"></span></button>')
    with _open(browser, tmp_path, inner) as o:
        el = _find(o)[0]
        svg, _ = render_piece(browser, o.page, el, "normal", o.dw, o.dh, (1024, 600), text_mode="native")
    img = chromium_png(browser, svg, (100, 40), bg="#f0f")
    assert img.getpixel((20, 20)) == (26, 86, 219)
