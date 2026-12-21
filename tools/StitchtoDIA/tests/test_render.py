import io

import pymupdf
from PIL import Image, ImageChops

from s2s.inputs import Screen
from s2s.render import render_screen


def test_pump_renders_at_panel_size(pump_rendered):
    r = pump_rendered
    assert Image.open(io.BytesIO(r.png)).size == (1024, 600)
    assert pymupdf.open(stream=r.pdf, filetype="pdf").page_count == 1
    assert r.warnings == []


def _same_downloads(browser):
    """`browser` whose pages get each web file exactly as it first came (a frozen internet), so two renders
    differ only by what the page itself does. A failed download fails the same way every time."""
    cache = {}

    def answer(route):
        url = route.request.url
        if not url.startswith("http"):
            return route.continue_()
        if url not in cache:
            try:
                r = route.fetch()
                cache[url] = dict(status=r.status, body=r.body(), headers={
                    k: v for k, v in r.headers.items() if k.lower() not in ("content-encoding", "content-length")})
            except Exception:
                cache[url] = None
        if cache[url] is None:
            return route.abort()
        route.fulfill(**cache[url])

    class Frozen:
        def new_context(self, **kw):
            ctx = browser.new_context(**kw)
            ctx.route("**/*", answer)
            return ctx
    return Frozen()


def test_clock_frozen_two_renders_identical(browser, pump_screen):
    """Same page, same downloads -> same pixels: the clock and Math.random are frozen. The downloads are held
    the same: a CDN hiccup in one render is the internet (render_screen warns about it), not the clock."""
    fixed = _same_downloads(browser)
    a, b = (render_screen(fixed, pump_screen, (1024, 600), None) for _ in range(2))
    box = ImageChops.difference(Image.open(io.BytesIO(a.png)).convert("RGB"),
                                Image.open(io.BytesIO(b.png)).convert("RGB")).getbbox()
    assert box is None, f"the renders differ in {box}; warnings: {a.warnings} / {b.warnings}"



def test_live_clock_and_ticker_are_frozen(browser, tmp_path):
    """A page that shows the time and a random value every 100 ms draws the same twice (no internet needed)."""
    f = tmp_path / "clock.html"
    f.write_text('<body style="margin:0;font:40px monospace"><div id="c"></div><div id="v"></div><script>'
                 'const t = () => { c.textContent = new Date().toISOString(); v.textContent = Math.random(); };'
                 't(); setInterval(t, 100);</script></body>')
    a, b = (render_screen(browser, Screen("clock", f), (1024, 600), None) for _ in range(2))
    assert ImageChops.difference(Image.open(io.BytesIO(a.png)).convert("RGB"),
                                 Image.open(io.BytesIO(b.png)).convert("RGB")).getbbox() is None

def test_overflow_warns_with_design_hint(browser, tmp_path):
    f = tmp_path / "big.html"
    f.write_text('<body style="margin:0"><div style="width:1500px;height:900px"></div></body>')
    r = render_screen(browser, Screen("big", f), (1024, 600), None)
    assert any("1500x900" in w and "--design" in w for w in r.warnings)


def test_design_scales_to_panel(browser, tmp_path):
    f = tmp_path / "d.html"
    f.write_text('<body style="margin:0;background:#123456"></body>')
    r = render_screen(browser, Screen("d", f), (1024, 600), (1280, 750))
    assert Image.open(io.BytesIO(r.png)).size == (1024, 600)
    page = pymupdf.open(stream=r.pdf, filetype="pdf")[0]
    assert abs(page.rect.width / 0.75 - 1280) <= 1 and abs(page.rect.height / 0.75 - 750) <= 1  # Chromium rounds to pt


def test_tailwind_blocked_warns(browser, pump_screen):
    r = render_screen(browser, pump_screen, (1024, 600), None, block=["**/cdn.tailwindcss.com/**"])
    assert any("Tailwind" in w for w in r.warnings)


def test_slow_cdn_keeps_warnings_and_returns(browser, tmp_path):
    import socket
    import threading
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen()
    held = []
    threading.Thread(target=lambda: held.append(srv.accept()), daemon=True).start()   # accept, never answer
    f = tmp_path / "slow.html"
    f.write_text(f'<html><head><script src="http://127.0.0.1:{srv.getsockname()[1]}/tw.js"></script></head>'
                 '<body style="margin:0;background:#123456"><h1>hello</h1></body></html>')
    try:
        r = render_screen(browser, Screen("slow", f), (1024, 600), None, timeout_s=3)
    finally:
        srv.close()
    assert any("still loading" in w for w in r.warnings)
    assert Image.open(io.BytesIO(r.png)).size == (1024, 600)


def test_inner_scroll_overflow_warns(browser, tmp_path):
    f = tmp_path / "inner.html"
    f.write_text('<body style="margin:0;height:100vh;overflow:hidden">'
                 '<main style="height:100%;overflow-y:auto"><div style="height:1500px"></div></main></body>')
    r = render_screen(browser, Screen("inner", f), (1024, 600), None)
    assert any("--design" in w for w in r.warnings)


def test_design_with_other_aspect_is_not_stretched(browser, tmp_path):
    f = tmp_path / "a.html"
    f.write_text('<body style="margin:0;background:#123456"></body>')
    r = render_screen(browser, Screen("a", f), (1024, 600), (1024, 1000))
    page = pymupdf.open(stream=r.pdf, filetype="pdf")[0]
    assert abs(page.rect.width / page.rect.height - 1024 / 600) < 0.01


def test_missing_web_fonts_warn(browser, pump_screen):
    r = render_screen(browser, pump_screen, (1024, 600), None, block=["**/fonts.googleapis.com/**", "**/fonts.gstatic.com/**"])
    assert any("font" in w.lower() for w in r.warnings)


def test_open_screen_keeps_page_usable(browser, pump_screen):
    from s2s.render import open_screen
    with open_screen(browser, pump_screen, (1024, 600), None) as o:
        assert o.page.evaluate("document.querySelectorAll('button').length") >= 26
        assert (o.dw, o.dh) == (1024, 600) and o.scale == 1

