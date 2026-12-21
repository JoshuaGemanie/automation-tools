import json

import pytest
from helpers import FIXTURE_DPA, make_dia_project, node
from PIL import Image

from atlantis_hub import paths  # noqa: F401
from atlantis_hub.sweep import Target, changed, nav_path, run, screen_graph, targets
from dpa_cli import bind_text, load_dia_tags
from dpa_file import Dpa


@pytest.fixture
def bound(tmp_path):
    prj = make_dia_project(tmp_path, {"Default_Tag_Table": [node("hmi_xL1", "BOOL", "M260"),
                                                            node("hmi_xJog", "BOOL", "M220")]})
    d = Dpa.load(str(FIXTURE_DPA))
    d.text, _ = bind_text(d.text, load_dia_tags(prj))
    out = tmp_path / "bound.dpa"
    d.save(str(out))
    return out, prj


def test_targets_kinds(bound):
    dpa, prj = bound
    ts = {t.element: t for t in targets(dpa, prj)}
    assert ts[3] == Target(1, 3, "lamp", "hmi_xL1", "M260", (979, 214, 14, 14))
    assert ts[5].kind == "lamp" and ts[5].address == "Y0.1" and ts[5].tag == ""
    assert ts[19].kind == "button" and ts[19].tag == "hmi_xJog" and ts[19].address == "M220"
    assert 2 not in ts            # ReadVar D0 is a word: not a lamp
    assert 20 not in ts           # goto screen
    assert sum(t.kind == "button" for t in ts.values()) == 7


GRAPH = {1: [(2, 100, 10)], 2: [(1, 5, 5), (3, 50, 50)], 3: [(1, 5, 5)]}


def test_nav_path():
    assert nav_path(GRAPH, 1, 1) == []
    assert nav_path(GRAPH, 1, 3) == [(1, 100, 10), (2, 50, 50)]
    assert nav_path(GRAPH, 3, 2) == [(3, 5, 5), (1, 100, 10)]
    assert nav_path(GRAPH, 1, 9) is None


def test_screen_graph_fixture():
    g = screen_graph(FIXTURE_DPA)
    assert [goal for goal, _, _ in g[1]] == [2] and g[1][0][1:] == (805 + 219 // 2, 121 + 40 // 2)


def test_changed():
    a = Image.new("RGB", (40, 40), (0, 0, 0))
    b = a.copy()
    b.paste((255, 0, 0), (10, 10, 20, 20))
    assert changed(a, b, (10, 10, 10, 10)) == pytest.approx(1.0)
    assert changed(a, b, (25, 25, 10, 10)) == 0.0
    assert changed(a, a, (0, 0, 40, 40)) == 0.0


class FakeHmi:
    """A pretend emulator: screens 1-3 (GRAPH), lamps light when their bit is on, buttons set theirs while held."""

    def __init__(self, ts, broken=()):
        self.ts, self.broken, self.io, self.screen, self.clicks = ts, set(broken), {}, 1, []

    # io
    def read(self, a): return self.io.get(a, False)
    def write(self, a, v):
        if a.startswith("X"):
            raise PermissionError("X")
        self.io[a] = bool(v)

    # mouse
    def click(self, x, y):
        self.clicks.append((x, y))
        for goal, gx, gy in GRAPH.get(self.screen, []):
            if (gx, gy) == (x, y):
                self.screen = goal

    def press(self, x, y, hold, during):
        t = next(t for t in self.ts if t.kind == "button" and t.screen == self.screen
                 and (t.rect[0] + t.rect[2] // 2, t.rect[1] + t.rect[3] // 2) == (x, y))
        if t.address not in self.broken:
            self.io[t.address] = True
        during()
        self.io[t.address] = False

    def grab(self, bbox):
        img = Image.new("RGB", (bbox[2] - bbox[0], bbox[3] - bbox[1]), (self.screen * 60 % 256, 0, 0))
        for t in self.ts:
            if t.kind == "lamp" and t.screen == self.screen and t.address not in self.broken and self.io.get(t.address):
                x, y, w, h = t.rect
                img.paste((0, 255, 0), (x - bbox[0], y - bbox[1], x - bbox[0] + w, y - bbox[1] + h))
        return img


def fake_targets():
    return [Target(1, 1, "lamp", "a", "M1", (10, 10, 10, 10)), Target(3, 2, "lamp", "b", "M2", (30, 30, 10, 10)),
            Target(3, 3, "lamp", "c", "M3", (60, 60, 10, 10)), Target(2, 4, "button", "d", "M4", (200, 200, 20, 20)),
            Target(1, 5, "lamp", "e", "X0.1", (80, 80, 5, 5)), Target(9, 6, "lamp", "f", "M6", (5, 5, 5, 5))]


def records(path):
    lines = [json.loads(x) for x in path.read_text().splitlines()]
    return lines[0], {r["element"]: r for r in lines[1:] if "result" in r}


def test_run_lamps_and_buttons(tmp_path):
    ts = fake_targets()
    hmi = FakeHmi(ts, broken={"M3"})
    out = run(ts, GRAPH, (0, 0), tmp_path, io=hmi, click=hmi.click, press=hmi.press, grab=hmi.grab,
              sleep=lambda s: None, hmi_size=(300, 300))
    head, r = records(out)
    assert head["header"] and head["origin"] == [0, 0]
    assert r[1]["result"] == "pass" and r[2]["result"] == "pass"
    assert r[3]["result"] == "fail" and r[3]["shot"]
    assert r[4]["result"] == "pass"
    assert r[5]["result"] == "skip" and "X" in r[5]["detail"]
    assert r[6]["result"] == "skip" and "no link" in r[6]["detail"]
    assert hmi.io == {"M1": False, "M2": False, "M3": False, "M4": False}   # everything back off


def test_run_stops_on_stop_file(tmp_path):
    ts = fake_targets()
    hmi = FakeHmi(ts)
    (tmp_path / "STOP").write_text("")
    out = run(ts, GRAPH, (0, 0), tmp_path, io=hmi, click=hmi.click, press=hmi.press, grab=hmi.grab,
              sleep=lambda s: None, hmi_size=(300, 300))
    lines = [json.loads(x) for x in out.read_text().splitlines()]
    assert [x["stopped"] for x in lines if "stopped" in x] == ["STOP file"]
    assert not any("result" in x for x in lines) and "finished" in lines[-1]


def test_run_stops_after_5_nav_failures(tmp_path):
    ts = [Target(s, s, "lamp", f"t{s}", f"M{s}", (10, 10, 5, 5)) for s in (2, 3)] * 1
    graph = {1: [(s, 100 + s, 10) for s in range(2, 9)]}
    ts = [Target(s, s, "lamp", f"t{s}", f"M{s}", (10, 10, 5, 5)) for s in range(2, 9)]

    class Dead(FakeHmi):
        def click(self, x, y):   # the screen never changes
            self.clicks.append((x, y))
    hmi = Dead(ts)
    out = run(ts, graph, (0, 0), tmp_path, io=hmi, click=hmi.click, press=hmi.press, grab=hmi.grab,
              sleep=lambda s: None, hmi_size=(300, 300))
    lines = [json.loads(x) for x in out.read_text().splitlines()]
    assert [x["stopped"] for x in lines if "stopped" in x] == ["5 navigation failures in a row"]
    assert sum(1 for x in lines if x.get("detail", "").startswith("navigation")) == 5


def test_similar_screens_count_as_navigated(tmp_path):
    """Device screens differ only in title/labels: ~0.4% of the pixels (measured 0.0037 on the real HMI)."""
    ts = [Target(2, 1, "lamp", "a", "M1", (100, 100, 10, 10))]

    class Similar(FakeHmi):
        def grab(self, bbox):
            img = Image.new("RGB", (bbox[2] - bbox[0], bbox[3] - bbox[1]), (0, 0, 0))
            if self.screen == 2:                       # a 0.4% patch tells screen 2 from screen 1
                img.paste((255, 255, 255), (0, 0, 30, 40))
            if self.io.get("M1") and bbox[2] - bbox[0] < 100:
                img.paste((0, 255, 0), (3, 3, 13, 13))
            return img
    hmi = Similar(ts)
    out = run(ts, GRAPH, (0, 0), tmp_path, io=hmi, click=hmi.click, press=hmi.press, grab=hmi.grab,
              sleep=lambda s: None, hmi_size=(1024, 300))
    _, r = records(out)
    assert r[1]["result"] == "pass", r[1]["detail"]


def test_no_click_when_emulator_not_in_front(tmp_path):
    """Clicks go only where the emulator is the window under the mouse; otherwise fail and stop after 5."""
    graph = {1: [(s, 100 + s, 10) for s in range(2, 9)]}
    ts = [Target(1, 1, "button", "b", "M1", (10, 10, 20, 20))] + \
         [Target(s, s, "lamp", f"t{s}", f"M{s}", (10, 10, 5, 5)) for s in range(2, 9)]
    hmi = FakeHmi(ts)
    out = run(ts, graph, (0, 0), tmp_path, io=hmi, click=hmi.click, press=hmi.press, grab=hmi.grab,
              sleep=lambda s: None, hmi_size=(300, 300), guard=lambda x, y: False)
    lines = [json.loads(x) for x in out.read_text().splitlines()]
    recs = [x for x in lines if "result" in x]
    assert hmi.clicks == []                                   # not one click
    assert recs[0]["element"] == 1 and recs[0]["result"] == "fail" and "not in front" in recs[0]["detail"]
    assert [x["stopped"] for x in lines if "stopped" in x] == ["5 checks in a row with the emulator not in front"]
    assert hmi.io.get("M1", False) is False
