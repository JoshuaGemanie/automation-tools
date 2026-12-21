import pytest

from s2s.elements import find_elements
from s2s.inputs import Screen
from s2s.render import open_screen

PAGE = """<!doctype html><html><head><style>
body{{margin:0;background:#0b1326;width:1024px;height:600px;font-family:Arial}}
.card{{position:absolute;left:20px;top:20px;width:400px;height:300px;background:#1b2238;border-radius:8px}}
.btn{{position:absolute;left:40px;top:200px;width:120px;height:40px;background:#1a56db;color:#fff;border:0}}
.dot{{position:absolute;left:40px;top:40px;width:12px;height:12px;border-radius:9999px;background:#4edea3}}
.pill{{position:absolute;left:80px;top:36px;width:90px;height:20px;border-radius:9999px;background:#2d6a4f;color:#fff;font-size:11px}}
.rng{{position:absolute;left:40px;top:260px;width:300px}}
.ic{{position:absolute;left:300px;top:40px;width:24px;height:24px;font-family:"Material Symbols Outlined"}}
</style></head><body>
<div class="card" id="pump-card"><span class="dot"></span><span class="pill">RUNNING</span>
<span class="ic material-symbols-outlined">settings</span>
<h2 style="position:absolute;left:40px;top:80px;color:#fff;font-size:20px">P-101A</h2>
<button class="btn" id="btn-start">START</button>
<input class="rng" type="range"></div>
{extra}
</body></html>"""


def _els(browser, tmp_path, extra="", **kw):
    f = tmp_path / "p.html"
    f.write_text(PAGE.format(extra=extra), encoding="utf-8")
    with open_screen(browser, Screen("p", f), (1024, 600), None) as o:
        kw.setdefault("include", [])
        kw.setdefault("exclude", [])
        kw.setdefault("as_kind", {})
        kw.setdefault("text_mode", "native")
        return find_elements(o.page, o.dw, o.dh, o.scale, **kw)


@pytest.fixture(scope="session")
def pump_open(browser, pump_screen):
    with open_screen(browser, pump_screen, (1024, 600), None) as o:
        yield o


def test_pump_finds_buttons_and_pressed_flags(pump_open):
    els, texts = find_elements(pump_open.page, 1024, 600, 1, [], [], {}, "native")
    buttons = [e for e in els if e.kind == "button"]
    assert len(buttons) >= 26 and sum(e.has_active for e in buttons) >= 15
    assert any(e.html_id == "btn-101a-hand" for e in buttons)
    assert len(texts) > 20 and all(t.font_px > 0 for t in texts)


def test_kinds_on_synthetic_page(browser, tmp_path):
    els, texts = _els(browser, tmp_path)
    kinds = {e.kind for e in els}
    assert kinds >= {"button", "lamp", "indicator", "panel", "slider", "icon"}
    panel = next(e for e in els if e.kind == "panel")
    btn = next(e for e in els if e.kind == "button")
    assert btn.id in panel.children and btn.html_id == "btn-start" and btn.text == "START"
    assert btn.box == (60, 220, 120, 40)        # .btn is absolute inside .card at 20,20
    assert any(t.text == "P-101A" for t in texts)          # heading is native text, not a piece
    assert not any(t.text == "START" for t in texts)       # button label stays on the button


def test_hidden_and_zero_size_skipped(browser, tmp_path):
    extra = ('<button style="display:none">a</button>'
             '<button style="position:absolute;left:600px;top:10px;width:0;height:0;padding:0;border:0"></button>')
    els, _ = _els(browser, tmp_path, extra)
    assert [e for e in els if e.kind == "button" and e.html_id != "btn-start"] == []


def test_offcanvas_box_clamped(browser, tmp_path):
    extra = '<button id="edge" style="position:absolute;left:1000px;top:580px;width:100px;height:60px">x</button>'
    els, _ = _els(browser, tmp_path, extra)
    e = next(e for e in els if e.html_id == "edge")
    x, y, w, h = e.box
    assert x + w <= 1024 and y + h <= 600 and w > 0 and h > 0


def test_nested_button_exported_once_outer_lists_inner(browser, tmp_path):
    extra = ('<div id="outer" onclick="1" style="position:absolute;left:600px;top:100px;width:200px;height:100px;background:#333">'
             '<button id="inner" style="position:absolute;left:10px;top:10px;width:80px;height:30px">in</button></div>')
    els, _ = _els(browser, tmp_path, extra)
    outer = next(e for e in els if e.html_id == "outer")
    inner = next(e for e in els if e.html_id == "inner")
    assert outer.kind == "button" and inner.id in outer.children
    assert sum(e.html_id == "inner" for e in els) == 1


def test_include_exclude_and_as_kind(browser, tmp_path):
    extra = '<div id="plain" style="position:absolute;left:600px;top:300px;width:100px;height:50px;background:#444"></div>'
    els, _ = _els(browser, tmp_path, extra, include=["#plain"], exclude=["#btn-start"], as_kind={"lamp": ".pill"})
    ids = {e.html_id: e for e in els}
    assert "plain" in ids and "btn-start" not in ids
    assert next(e for e in els if e.text == "RUNNING").kind == "lamp"


def test_default_font_stack_is_not_an_icon_font(browser, tmp_path):
    f = tmp_path / "f.html"
    f.write_text('<html><body style=\'margin:0;font-family:ui-sans-serif,system-ui,"Segoe UI Symbol"\'>'
                 '<div style="position:absolute;left:10px;top:10px;width:300px;height:60px;background:#334">'
                 '<button id="b" style="position:absolute;left:10px;top:10px;width:100px;height:30px">GO</button>'
                 '<p style="position:absolute;left:150px;top:10px;margin:0;color:#fff">Hello label</p></div></body></html>',
                 encoding="utf-8")
    with open_screen(browser, Screen("f", f), (1024, 600), None) as o:
        els, texts = find_elements(o.page, o.dw, o.dh, o.scale, [], [], {}, "native")
    assert {e.kind for e in els} == {"panel", "button"}
    assert next(e for e in els if e.kind == "button").text == "GO"
    assert [t.text for t in texts] == ["Hello label"]


def test_find_elements_does_not_move_layout(browser, tmp_path):
    f = tmp_path / "s.html"
    f.write_text('<html><head><script src="https://cdn.tailwindcss.com"></script></head><body class="m-0">'
                 '<div class="flex space-x-8 p-4 bg-slate-800"><span>Alpha</span><span id="b">Beta</span>'
                 '<button class="px-4 py-2 bg-blue-700 text-white">GO</button></div></body></html>', encoding="utf-8")
    with open_screen(browser, Screen("s", f), (1024, 600), None) as o:
        before = o.page.evaluate("document.getElementById('b').getBoundingClientRect().left")
        els, texts = find_elements(o.page, o.dw, o.dh, o.scale, [], [], {}, "native")
        after = o.page.evaluate("document.getElementById('b').getBoundingClientRect().left")
    assert after == before
    assert {t.text for t in texts} == {"Alpha", "Beta"}


def test_order_follows_document_order(browser, tmp_path):
    els, texts = _els(browser, tmp_path)
    heading = next(t for t in texts if t.text == "P-101A")
    panel = next(e for e in els if e.kind == "panel")
    btn = next(e for e in els if e.kind == "button")
    assert panel.order < heading.order < btn.order
    assert [e.order for e in els] == sorted(e.order for e in els)
