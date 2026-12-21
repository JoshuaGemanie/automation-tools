"""Render a Stitch screen in Chromium: a reference PNG at panel size and a one-page PDF."""
import io
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime

from PIL import Image

from .inputs import Screen

FROZEN_AT = datetime(2026, 1, 1, 12, 0, 0)

# deterministic Math.random so JS "live value" tickers draw the same every run
SEED_RANDOM_JS = """
(() => { let s = 123456789;
  Math.random = () => { s = (1103515245 * s + 12345) % 2147483648; return s / 2147483648; }; })();
"""

FREEZE_CSS = """
*, *::before, *::after { animation: none !important; transition: none !important; caret-color: transparent !important; }
html, body { overflow: hidden !important; }
::-webkit-scrollbar { display: none !important; }
* { -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }
@page { size: %dpx %dpx; margin: 0; }
"""


@dataclass
class Opened:
    page: object
    warnings: list[str]
    dw: int
    dh: int
    scale: float
    content_size: tuple[int, int]


@dataclass
class Rendered:
    png: bytes
    pdf: bytes
    warnings: list[str] = field(default_factory=list)
    content_size: tuple[int, int] = (0, 0)


def panel_shaped(w: int, h: int, size: tuple[int, int]) -> tuple[int, int]:
    """Grow w or h so the canvas has the panel's aspect ratio (never stretch, never crop)."""
    pw, ph = size
    if w * ph < h * pw:
        return round(h * pw / ph), h
    return w, round(w * ph / pw)


MEASURE_JS = """() => {
  const tw = !!document.querySelector('script[src*="tailwind"]') && typeof tailwind === 'undefined';
  const root = document.documentElement;
  let w = root.scrollWidth, h = root.scrollHeight, ew = 0, eh = 0;
  for (const el of document.querySelectorAll('body *')) {      // inner scroll areas crop silently
    const cs = getComputedStyle(el);
    if (/(auto|scroll)/.test(cs.overflowY)) eh = Math.max(eh, el.scrollHeight - el.clientHeight);
    if (/(auto|scroll)/.test(cs.overflowX)) ew = Math.max(ew, el.scrollWidth - el.clientWidth);
  }
  const fontLinks = [...document.querySelectorAll('link[rel="stylesheet"][href*="fonts.googleapis"]')];
  const fontsFailed = fontLinks.some(l => !l.sheet) || [...document.fonts].some(f => f.status === 'error');
  const iconEl = document.querySelector('[class*="material-symbols"], [class*="material-icons"]');
  const iconFamily = iconEl ? getComputedStyle(iconEl).fontFamily.split(',')[0].replace(/["']/g, '').trim() : '';
  const iconsMissing = !!iconEl && !document.fonts.check(`24px "${iconFamily}"`);
  return {tw, w, h, ew, eh, fontsFailed, iconsMissing, iconFamily};
}"""


@contextmanager
def open_screen(browser, screen: Screen, size: tuple[int, int], design: tuple[int, int] | None,
                timeout_s: int = 30, block: list[str] | None = None):
    """Open the Stitch page frozen and ready to print; yields Opened(page, ...). block is a test hook."""
    pw, ph = size
    dw, dh = panel_shaped(*(design or size), size)
    scale = pw / dw
    warnings: list[str] = []
    if design and (dw, dh) != tuple(design):
        warnings.append(f"{screen.name}: --design {design[0]}x{design[1]} has a different shape from the panel; "
                        f"using {dw}x{dh} so nothing is stretched")

    ctx = browser.new_context(viewport={"width": dw, "height": dh}, device_scale_factor=scale)
    try:
        page = ctx.new_page()
        page.set_default_timeout(max(timeout_s, 10) * 1000)
        for pattern in block or []:
            page.route(pattern, lambda route: route.abort())
        page.clock.install(time=FROZEN_AT)
        page.clock.pause_at(FROZEN_AT)       # page time stands still; timers only run when we say
        page.add_init_script(SEED_RANDOM_JS)
        pending, failed = set(), []
        page.on("request", lambda r: pending.add(r.url))
        page.on("requestfinished", lambda r: pending.discard(r.url))
        page.on("requestfailed", lambda r: (pending.discard(r.url), failed.append(r.url)))
        url = screen.html.resolve().as_uri()
        try:
            page.goto(url, wait_until="networkidle", timeout=timeout_s * 1000)
        except Exception:  # Playwright TimeoutError
            # A stalled <script> in <head> blocks painting for good, so window.stop() is not enough:
            # block exactly the requests that never finished and load the page again without them.
            stuck = sorted(pending)
            hosts = sorted({u.split("/")[2] for u in stuck if "://" in u})
            warnings.append(f"{screen.name}: page still loading after {timeout_s}s "
                            f"(waiting on {', '.join(hosts) or 'unknown'}); rendering without those files")
            for u in stuck:
                page.route(u, lambda route: route.abort())
            page.goto(url, wait_until="load", timeout=timeout_s * 1000)
        page.clock.run_for(1000)             # fire start-up timers by exactly the same amount every run
        page.evaluate("document.fonts.ready.then(() => true)")
        page.wait_for_timeout(1000)

        info = page.evaluate(MEASURE_JS)
        if info["tw"]:
            warnings.append(f"{screen.name}: Tailwind CDN did not load - page is unstyled. Render with internet access.")
        if any(h in u for u in failed for h in ("fonts.googleapis.com", "fonts.gstatic.com")):
            info["fontsFailed"] = True
        if info["fontsFailed"] or info["iconsMissing"]:
            what = f"icon font '{info['iconFamily']}'" if info["iconsMissing"] else "web fonts"
            warnings.append(f"{screen.name}: {what} did not load - text/icons will look wrong. Render with internet access.")
        need_w = max(info["w"], dw + info["ew"])
        need_h = max(info["h"], dh + info["eh"])
        if not info["tw"] and (need_w > dw + 2 or need_h > dh + 2):
            hw, hh = panel_shaped(need_w, need_h, size)
            warnings.append(f"{screen.name}: content needs {need_w}x{need_h} but the canvas is {dw}x{dh}; "
                            f"anything outside (or below a scroll area) is cut off. "
                            f"Ask Stitch for a fixed {pw}x{ph} layout, or pass --design {hw}x{hh} to scale it down.")

        page.add_style_tag(content=FREEZE_CSS % (dw, dh))
        page.emulate_media(media="screen")
        page.wait_for_timeout(100)
        yield Opened(page, warnings, dw, dh, scale, (need_w, need_h))
    finally:
        ctx.close()


def print_pdf(page, dw: int, dh: int) -> bytes:
    return page.pdf(width=f"{dw}px", height=f"{dh}px", print_background=True, page_ranges="1",
                    margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})


def capture(o: Opened, size: tuple[int, int]) -> Rendered:
    """Reference PNG at panel size + full-page PDF from an open screen."""
    pw, ph = size
    png = o.page.screenshot(clip={"x": 0, "y": 0, "width": o.dw, "height": o.dh})
    img = Image.open(io.BytesIO(png))
    if img.size != (pw, ph):
        buf = io.BytesIO()
        img.resize((pw, ph), Image.LANCZOS).save(buf, "PNG")
        png = buf.getvalue()
    return Rendered(png, print_pdf(o.page, o.dw, o.dh), o.warnings, o.content_size)


def render_screen(browser, screen: Screen, size: tuple[int, int], design: tuple[int, int] | None,
                  timeout_s: int = 30, block: list[str] | None = None) -> Rendered:
    with open_screen(browser, screen, size, design, timeout_s, block) as o:
        return capture(o, size)
