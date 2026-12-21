from qetlibrary import draw, preview


def test_svg_has_box_terminals_and_texts(good_spec):
    s = preview.svg(draw.build(good_spec))
    assert s.startswith("<svg") and s.rstrip().endswith("</svg>")
    assert "<rect" in s and s.count("<circle") == len(good_spec.pin_names())
    assert "CPU 1214C DC/DC/DC" in s and ">L+<" in s and ">X10<" in s


def test_svg_file_written(good_spec, tmp_path):
    p = preview.write(draw.build(good_spec), str(tmp_path / "out" / "a.svg"))
    assert p.endswith("a.svg") and open(p, encoding="utf-8").read().startswith("<svg")
