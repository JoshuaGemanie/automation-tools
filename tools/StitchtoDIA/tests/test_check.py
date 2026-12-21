import importlib.util
import sys

import pytest
from PIL import Image

from s2s.check import pct_diff, qt5_png, write_compare

_spec = importlib.util.spec_from_file_location("make_tests", __import__("conftest").ROOT / "spike" / "make_tests.py")


def _features():
    m = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(m)
    return m.FEATURES


def test_pct_diff_identical_and_opposite():
    w = Image.new("RGB", (10, 10), "white")
    k = Image.new("RGB", (10, 10), "black")
    assert pct_diff(w, w) == 0 and pct_diff(w, k) == 100


def test_qt5_rgba_draws_black(tmp_path):          # pins the DIAScreen behaviour we rely on
    pytest.importorskip("PyQt5")
    f = tmp_path / "r.svg"
    f.write_text(_features()["18_rgba_and_hsl_colors"], encoding="utf-8")
    img = qt5_png(f, (300, 200))
    assert img.getpixel((210, 100))[:3] == (0, 0, 0)


def test_qt5_missing_returns_none(monkeypatch, tmp_path):
    import s2s.check as chk
    monkeypatch.setattr(chk, "_qt", None)
    monkeypatch.setitem(sys.modules, "PyQt5", None)
    monkeypatch.setitem(sys.modules, "PyQt5.QtSvg", None)
    assert qt5_png(tmp_path / "x.svg", (10, 10)) is None


def test_compare_sheet_layout(tmp_path):
    ref = Image.new("RGB", (100, 60), "red")
    write_compare(tmp_path / "c.png", ref, {"qt5": ref, "chromium": ref})
    assert Image.open(tmp_path / "c.png").size[0] >= 300
