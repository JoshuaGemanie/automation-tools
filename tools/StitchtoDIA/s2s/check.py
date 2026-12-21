"""Self-check: draw the SVG the way DIAScreen does (Qt5) and the way a browser does, compare to reference."""
import io
import os
from pathlib import Path

import pymupdf  # noqa: F401  must load before PyQt5: pymupdf 2.0 pulls in onnxruntime, which crashes if Qt's DLLs are loaded first
from PIL import Image, ImageChops, ImageDraw

_qt = None          # None = not tried yet, False = PyQt5 unavailable, else (QtCore, QtGui, QtSvg)
_app = None
_argv = ["stitch2svg"]   # PyQt keeps a pointer to argv: it must outlive the app


def pct_diff(a: Image.Image, b: Image.Image, thresh: int = 40) -> float:
    """Percent of pixels whose greyscale difference is above `thresh`."""
    if a.size != b.size:
        b = b.resize(a.size)
    d = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).convert("L")
    d = d.point(lambda v: 255 if v > thresh else 0)
    return 100 * (1 - d.histogram()[0] / (a.size[0] * a.size[1]))


def _load_qt():
    global _qt, _app
    if _qt is None:
        try:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.*=false;qt.svg=false")
            from PyQt5 import QtCore, QtGui, QtSvg
            _qt = (QtCore, QtGui, QtSvg)
        except Exception:
            _qt = False
    if _qt and _app is None:
        QtGui = _qt[1]
        _app = QtGui.QGuiApplication.instance() or QtGui.QGuiApplication(_argv)
    return _qt


def qt5_png(svg_path: Path, size: tuple[int, int]) -> Image.Image | None:
    qt = _load_qt()
    if not qt:
        return None
    QtCore, QtGui, QtSvg = qt
    r = QtSvg.QSvgRenderer(str(svg_path))
    img = QtGui.QImage(size[0], size[1], QtGui.QImage.Format_RGB32)
    img.fill(QtGui.QColor("white"))
    p = QtGui.QPainter(img)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    r.render(p, QtCore.QRectF(0, 0, size[0], size[1]))
    p.end()
    buf = QtCore.QBuffer()
    buf.open(QtCore.QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return Image.open(io.BytesIO(bytes(buf.data()))).convert("RGB")


def chromium_svg_png(browser, svg_path: Path, size: tuple[int, int]) -> Image.Image:
    pg = browser.new_page(viewport={"width": size[0], "height": size[1]})
    try:
        pg.goto(Path(svg_path).resolve().as_uri())
        pg.wait_for_timeout(200)
        png = pg.screenshot(clip={"x": 0, "y": 0, "width": size[0], "height": size[1]})
        return Image.open(io.BytesIO(png)).convert("RGB")
    finally:
        pg.close()


def write_compare(path: Path, ref: Image.Image, renders: dict[str, Image.Image]) -> None:
    w, h = ref.size
    panels = [("reference", ref, None)] + [(k, v, pct_diff(ref, v)) for k, v in renders.items()]
    sheet = Image.new("RGB", (len(panels) * (w + 10) - 10, h + 20), "white")
    d = ImageDraw.Draw(sheet)
    for i, (name, img, pct) in enumerate(panels):
        x = i * (w + 10)
        sheet.paste(img.convert("RGB").resize((w, h)), (x, 20))
        d.text((x + 4, 4), name if pct is None else f"{name}  mismatch {pct:.2f}%", fill="black")
    sheet.save(path)
