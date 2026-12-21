import base64
import io
import re

from PIL import Image

try:
    from s2s.check import pct_diff  # noqa: F401  (shared rule once Task 5 exists)
except ImportError:
    from PIL import ImageChops

    def pct_diff(a, b, thresh=40):
        d = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).convert("L").point(lambda v: 255 if v > thresh else 0)
        return 100 * (1 - d.histogram()[0] / (a.size[0] * a.size[1]))


def chromium_png(browser, svg: str, size, bg: str = "#fff") -> Image.Image:
    pg = browser.new_page(viewport={"width": size[0], "height": size[1]})
    try:
        pg.set_content(f'<html><body style="margin:0;background:{bg}">{svg[svg.index("<svg"):]}</body></html>')
        pg.wait_for_timeout(100)
        return Image.open(io.BytesIO(pg.screenshot(clip={"x": 0, "y": 0, "width": size[0], "height": size[1]}))).convert("RGB")
    finally:
        pg.close()


def first_embedded_png(svg: str) -> Image.Image:
    b = re.search(r'data:image/png;base64,([^"]+)"', svg).group(1)
    return Image.open(io.BytesIO(base64.b64decode(b))).convert("RGBA")


def edge_pixels(a: Image.Image) -> list[int]:
    w, h = a.size
    return ([a.getpixel((x, 0)) for x in range(w)] + [a.getpixel((x, h - 1)) for x in range(w)] +
            [a.getpixel((0, y)) for y in range(h)] + [a.getpixel((w - 1, y)) for y in range(h)])
