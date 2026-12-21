"""Screen editor tests: the edit layer, the .dpa move matching, and the layer in a real browser.

    python -m pytest editor/tests -q        (from StitchHMIdesign)
"""
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import edits_layer  # noqa: E402
import generate  # noqa: E402

PAGE = """<!DOCTYPE html><html><head><style>body{margin:0;width:1024px;height:600px;position:relative}
.mk{position:absolute;width:20px;height:20px}</style></head><body>
<div class="plan"><button class="mk" id="nav-dev-a" style="left:100px;top:50px">1</button></div>
<p id="t">Hello <b>x</b> world</p>
</body></html>
"""
EDITS = {"version": 1, "items": [
    {"sel": "#nav-dev-a", "dx": 30, "dy": -10},
    {"sel": "#t", "texts": {"0": "Bye "}},
    {"sel": "body > div:nth-child(1)", "border": "2px dashed #FF0000"},
    {"add": "box", "id": "ed-1", "x": 10, "y": 20, "w": 100, "h": 50, "border": "3px solid #003FB1"},
    {"add": "text", "id": "ed-2", "x": 300, "y": 400, "text": "</script><b>label", "size": 18}]}


def test_inject_strip_roundtrip():
    html = edits_layer.inject(PAGE, EDITS)
    assert edits_layer.START in html and html.index(edits_layer.END) < html.lower().rindex("</body>")
    assert edits_layer.strip(html) == PAGE
    assert edits_layer.inject(html, EDITS) == html                        # replacing gives the same page
    assert edits_layer.has_layer(html, EDITS) and not edits_layer.has_layer(PAGE, EDITS)
    assert "</script><b>" not in html.split('id="screen-edits"')[1].split("</script>\n" + edits_layer.END)[0]
    assert edits_layer.inject(html, edits_layer.empty()) == PAGE          # no edits: no layer
    assert edits_layer.has_layer(PAGE, edits_layer.empty())


def test_save_keeps_original_and_writes_json(tmp_path):
    (tmp_path / "code.html").write_text(PAGE, encoding="utf-8")
    edits_layer.save(tmp_path, EDITS)
    assert (tmp_path / "code_before_editor.html").read_text(encoding="utf-8") == PAGE
    assert json.loads((tmp_path / "edits.json").read_text(encoding="utf-8")) == EDITS
    assert edits_layer.has_layer((tmp_path / "code.html").read_text(encoding="utf-8"), EDITS)
    edits_layer.save(tmp_path, edits_layer.empty())                      # undo everything
    assert (tmp_path / "code.html").read_text(encoding="utf-8") == PAGE
    assert (tmp_path / "code_before_editor.html").read_text(encoding="utf-8") == PAGE


def test_cli_apply_after_regenerate(tmp_path, capsys):
    (tmp_path / "code.html").write_text(PAGE, encoding="utf-8")
    edits_layer.save(tmp_path, EDITS)
    (tmp_path / "code.html").write_text(PAGE, encoding="utf-8")           # gen.py rewrote the page
    edits_layer.main(["apply", str(tmp_path)])
    assert edits_layer.has_layer((tmp_path / "code.html").read_text(encoding="utf-8"), EDITS)
    edits_layer.main(["strip", str(tmp_path)])
    assert (tmp_path / "code.html").read_text(encoding="utf-8") == PAGE


def test_pages_skip_build_output(tmp_path):
    for d in ("a", "b/c", "build/x", "bagmaker_test_v1/home", "q/generated/z", "_snap_u1/k", "sample_x"):
        (tmp_path / d).mkdir(parents=True)
        (tmp_path / d / "code.html").write_text("x")
    assert edits_layer.pages(tmp_path) == ["bagmaker_test_v1/home", "sample_x", "a", "b/c"]


def test_changes():
    before = {"a": [0, 0, 10, 10], "b": [5, 5, 10, 10], "c": [1, 1, 1, 1], "d": None}
    after = {"a": [0, 0, 10, 10], "b": [9, 5, 10, 12], "c": None, "d": None}
    assert generate.changes(before, after) == [("b", [5, 5, 10, 10], [9, 5, 10, 12]), ("c", [1, 1, 1, 1], None)]


def test_plan_moves():
    els = [("Goto Screen", [85, 35, 30, 30]),        # the marker's touch area round a 26 px page box
           ("State Graphic", [400, 300, 14, 14]),
           ("Goto Screen", [600, 100, 200, 18]),
           ("Momentary", [100, 500, 80, 40])]
    moves = [("nav-dev-a", [87, 37, 26, 26], [117, 27, 26, 26]),     # moved 30 right, 10 up
             ("lamp-x", [402, 302, 10, 10], [402, 302, 12, 12]),      # grown by 2
             ("nav-dev-b-row", [600, 98, 200, 22], [500, 98, 200, 22]),
             ("btn-gone", [100, 500, 80, 40], None),
             ("btn-far", [900, 20, 40, 40], [910, 20, 40, 40])]
    got = generate.plan_moves(els, moves)
    assert got[0] == (0, "nav-dev-a", [115, 25, 30, 30], "moved")
    assert got[1] == (1, "lamp-x", [400, 300, 16, 16], "moved")
    assert got[2] == (2, "nav-dev-b-row", [500, 100, 200, 18], "moved")
    assert got[3][0] is None and got[3][3].startswith("hidden")
    assert got[4][0] is None and got[4][3].startswith("not found")
    # the project already has the move: left alone
    els2 = [("Goto Screen", [115, 25, 30, 30])]
    assert generate.plan_moves(els2, moves[:1])[0][3] == "already at its new place"
    # a Momentary is never taken for a Goto marker
    assert generate.plan_moves([("Momentary", [85, 35, 30, 30])], moves[:1])[0][0] is None


def test_plan_moves_clamps_to_screen():
    got = generate.plan_moves([("Goto Screen", [900, 100, 100, 20])], [("nav-x", [900, 100, 100, 20], [950, 100, 100, 20])])
    assert got[0][2] == [950, 100, 74, 20]


DPA = pathlib.Path(r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\projects\HMI_dpa_work\NewHMI2_home_v5.dpa")


@pytest.mark.skipif(not DPA.exists(), reason="no Home v5 project")
def test_update_dpa_moves_one_marker(tmp_path):
    sys.path.insert(0, r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto")
    from dpa_cli import Project, el_type, key
    from dpa_file import Dpa
    d = Dpa.load(str(DPA))
    s = Project(d).screen(1)
    blocks = [d.text[a:b] for a, b in s["elements"]]
    gotos = [b for b in blocks if el_type(b) == "Goto Screen" and key(b, "Width") == "30"]
    g = [int(key(gotos[0], k)) for k in ("X", "Y", "Width", "Height")]
    page_box = [g[0] + 2, g[1] + 2, 26, 26]
    out = tmp_path / "out.dpa"
    rep = generate.update_dpa(str(DPA), str(out), {1: [("nav-dev-test", page_box, [page_box[0] + 7, page_box[1] - 4, 26, 26])]})
    assert rep[0][5] == "moved" and rep[0][4] == [g[0] + 7, g[1] - 4, 30, 30]
    d2 = Dpa.load(str(out))
    s2 = Project(d2).screen(1)
    geo = [[int(key(d2.text[a:b], k)) for k in ("X", "Y", "Width", "Height")] for a, b in s2["elements"]]
    old = [[int(key(b, k)) for k in ("X", "Y", "Width", "Height")] for b in blocks]
    diff = [(o, n) for o, n in zip(old, geo) if o != n]
    assert diff == [(g, [g[0] + 7, g[1] - 4, 30, 30])]
    assert len(Project(d2).screens) == len(Project(d).screens)


def test_layer_in_browser(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    (tmp_path / "code.html").write_text(edits_layer.inject(PAGE, EDITS), encoding="utf-8")
    with pw.sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1024, "height": 600})
        pg.goto((tmp_path / "code.html").as_uri())
        r = pg.evaluate("() => { const r = document.getElementById('nav-dev-a').getBoundingClientRect(); return [r.x, r.y]; }")
        assert r == [130, 40]
        assert pg.inner_text("#t") == "Bye x world"
        assert pg.evaluate("getComputedStyle(document.querySelector('.plan')).borderTopStyle") == "dashed"
        assert pg.evaluate("[...document.querySelectorAll('.ed-add')].map(e => e.id)") == ["ed-1", "ed-2"]
        assert pg.inner_text("#ed-2") == "</script><b>label"
        b = pg.evaluate("() => { const r = document.getElementById('ed-1').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }")
        assert b == [10, 20, 100, 50]
        boxes = pg.evaluate(generate.MEASURE_JS, generate.ID_RE)
        assert boxes == {"nav-dev-a": [130, 40, 20, 20]}
        br.close()
