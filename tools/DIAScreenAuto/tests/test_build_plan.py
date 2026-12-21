"""build_screen.make_plan with picture tables (no DIAScreen needed)."""
import json
from argparse import Namespace
from pathlib import Path

import pytest

from build_screen import PROBE, make_plan

PROBE_ROWS = json.loads(PROBE.read_text(encoding="utf-8"))
LIST = ["E09_btn-start_button.svg", "E09_btn-start_button_pressed.svg", "E16_lamp-running_lamp.svg",
        "E36_nav-home_button.svg", "screen.svg"]


def args(**kw):
    base = dict(size=(80, 45), zoom=50, link="EtherLink1_1", station="1", bank="Conveyor01",
                import_list=LIST, background=None)
    base.update(kw)
    return Namespace(**base)


def row(type_, x, y, w, h, p0="", p1="", style="", data_type="", **more):
    r = {"Type": type_, "Label": "", "X": str(x), "Y": str(y), "Width": str(w), "Height": str(h),
         "Picture 0": p0, "Picture 1": p1, "Style": style, "Data Type": data_type,
         "Write Address": "", "Read Address": "", "Source": "", "Notes": ""}
    r.update(more)
    return r


def test_button_row_gets_tiles_and_style():
    jobs = make_plan([row("Momentary", 27, 189, 216, 75, "E09_btn-start_button.svg",
                          "E09_btn-start_button_pressed.svg", "Invisible")], PROBE_ROWS, args())
    j = jobs[0]
    assert j["tiles"] == [0, 1] and j["files"] == ["E09_btn-start_button.svg", "E09_btn-start_button_pressed.svg"]
    assert j["before_pictures"] == [] and j["after_pictures"] == [("Style", "Invisible")]
    assert [c[0] for c in j["cells"]] == []                     # nothing typed: pictures and dropdowns aren't cells


def test_lamp_row_sets_data_type_before_pictures_and_keeps_an_empty_state():
    j = make_plan([row("Graphic:State Graphic", 286, 149, 37, 37, "", "E16_lamp-running_lamp.svg",
                       data_type="Bit")], PROBE_ROWS, args())[0]
    assert j["tiles"] == [None, 2]
    assert j["before_pictures"] == [("Data Type", "Bit")] and j["after_pictures"] == []


def test_picture_not_in_import_list_is_a_table_problem():
    with pytest.raises(SystemExit, match=r"row 2: .*E99_x\.svg.* not in the import list"):
        make_plan([row("Momentary", 27, 189, 216, 75, "E99_x.svg")], PROBE_ROWS, args())


def test_pictures_need_bank_and_import_list():
    with pytest.raises(SystemExit, match="--bank and --import-list"):
        make_plan([row("Momentary", 27, 189, 216, 75, "E09_btn-start_button.svg")], PROBE_ROWS,
                  args(bank=None, import_list=None))


def test_type_without_picture_name_is_a_table_problem():
    with pytest.raises(SystemExit, match="no Picture Name"):
        make_plan([row("Numeric Display", 500, 100, 60, 32, "E09_btn-start_button.svg")], PROBE_ROWS, args())


def test_style_on_a_type_without_style_is_a_table_problem():
    with pytest.raises(SystemExit, match="has no property 'Style'"):
        make_plan([row("Graphic:State Graphic", 286, 149, 37, 37, "E16_lamp-running_lamp.svg", style="Invisible")],
                  PROBE_ROWS, args())


def test_background_needs_the_page_corner_free():
    with pytest.raises(SystemExit, match="background"):
        make_plan([row("Momentary", 0, 0, 100, 50, "E09_btn-start_button.svg")], PROBE_ROWS,
                  args(background="screen.svg"))


def test_background_not_in_import_list_is_a_problem():
    with pytest.raises(SystemExit, match="other.svg.* not in the import list"):
        make_plan([], PROBE_ROWS, args(background="other.svg"))


def test_old_tables_without_picture_columns_still_plan():
    jobs = make_plan([{"Type": "Momentary", "Label": "GO", "X": "10", "Y": "10", "Width": "80", "Height": "40"}],
                     PROBE_ROWS, args(bank=None, import_list=None))
    assert jobs[0]["tiles"] == [] and [c[0] for c in jobs[0]["cells"]] == ["Label"]


def test_one_stop_class_when_build_screen_runs_as_a_script():
    """Run as a script, build_screen is __main__ while pictures.py imports build_screen again: a Stop raised in
    pictures.py must still be caught by the script's `except Stop` (it crashed instead, 2026-11-25)."""
    import subprocess
    import sys
    code = ("import runpy, sys; sys.argv = ['build_screen.py', '--props', 'Momentary']; "
            "g = runpy.run_path('build_screen.py', run_name='__main__'); import pictures; "
            "print('SAME' if g['Stop'] is pictures.Stop else 'DIFFERENT')")
    out = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parent.parent,
                         capture_output=True, text=True).stdout
    assert out.strip().endswith("SAME")


def test_background_check_clicks_the_largest_element():
    """The check after Send to Back clicks an element that was under the background: the 17x17 FAULT lamp
    (8 px at 50 %) was too small to hit (2026-11-25), so take the largest one."""
    from build_screen import check_target
    jobs = [dict(n=7, panel=(296, 249, 17, 17)), dict(n=8, panel=(27, 189, 216, 75)), dict(n="background",
            panel=(0, 0, 1024, 600))]
    assert check_target(jobs)["n"] == 8
    assert check_target([dict(n="background", panel=(0, 0, 1024, 600))]) is None


class _StickyCanvas:
    """DIAScreen's canvas: a click inside the selected element keeps it selected; otherwise the topmost
    element under the click (here: the target, as the background is behind it) gets selected."""
    def __init__(self, selected):
        self.sel = selected

    def selected_id(self):
        return self.sel

    def click_at(self, x, y):            # deselect() clicks the grey area beside the page
        self.sel = None

    def select_at(self, x, y):
        if self.sel != "State Graphic_018":
            self.sel = "Momentary_002"


def test_background_check_deselects_before_clicking(monkeypatch):
    import build_screen
    monkeypatch.setattr(build_screen.time, "sleep", lambda s: None)
    canvas = _StickyCanvas("State Graphic_018")              # still selected after Send to Back
    target = dict(n=3, rect=(100, 200, 108, 38))
    assert build_screen.background_on_top(canvas, "State Graphic_018", target, canvas.select_at) is False


def test_from_accepts_a_row_or_background():
    from build_screen import from_row, pick_jobs
    assert from_row("7") == 7 and from_row("background") == "background"
    jobs = [dict(n=3), dict(n=4), dict(n=5)]
    assert [j["n"] for j in pick_jobs(jobs, 4, None)] == [4, 5]
    assert pick_jobs(jobs, "background", None) == []              # only the background is built


def test_background_left_on_top_is_deleted_on_the_stop(monkeypatch):
    import build_screen
    monkeypatch.setattr(build_screen.time, "sleep", lambda s: None)
    canvas = _StickyCanvas(None)
    canvas.select_at = lambda x, y: setattr(canvas, "sel", "State Graphic_018")   # still on top
    with pytest.raises(build_screen.Stop) as ex:
        build_screen.check_background(canvas, "State Graphic_018", dict(n=3, rect=(1, 2, 3, 4)), canvas.select_at)
    assert ex.value.sid == "State Graphic_018"


class _Self:
    """Builder stand-in for delete_selected: the element is selected, but another program is in front."""
    def __init__(self):
        self.sent = []
        self.w = type("W", (), {"handle": 100})()

    def selected_id(self):
        return "Momentary_002"

    def send_keys(self, k):
        self.sent.append(k)


def test_delete_after_a_stop_never_types_into_another_program(monkeypatch):
    import build_screen
    import pictures
    import probe_properties
    from test_pictures import _FakeUser32
    monkeypatch.setattr(probe_properties, "focus_canvas", lambda w: True)
    monkeypatch.setattr(pictures, "u32", _FakeUser32(fg=300, root=300))
    s = _Self()
    assert build_screen.Builder.delete_selected(s, "Momentary_002") is False
    assert s.sent == []


# ---- deferred minors (pictures plan)
class _Reached(Exception):
    pass


class _Drawer:
    def __init__(self):
        self.w = type("W", (), {"handle": 100, "process_id": lambda self: 1})()

    def click_at(self, *xy):
        raise AssertionError("clicked")


JOB = dict(g="Button", item="Momentary", rect=(100, 100, 50, 30), menu_y=0, n=3)


def test_draw_accepts_diascreens_own_child_window_in_front(monkeypatch):          # minor 1
    import build_screen
    import pictures
    from test_pictures import _FakeUser32
    monkeypatch.setattr(pictures, "u32", _FakeUser32(fg=201, root=100))   # the drawing view has focus

    def reached(*a, **k):
        raise _Reached
    monkeypatch.setattr(build_screen, "deselect", reached)
    with pytest.raises(_Reached):
        build_screen.Builder.draw(_Drawer(), JOB, {"Button": (0, 0, 100, 40)}, set())


def test_draw_stops_for_another_program_before_clicking(monkeypatch):            # minor 1
    import build_screen
    import pictures
    from test_pictures import _FakeUser32
    monkeypatch.setattr(pictures, "u32", _FakeUser32(fg=300, root=300))
    with pytest.raises(build_screen.Stop, match="no longer the window in front"):
        build_screen.Builder.draw(_Drawer(), JOB, {"Button": (0, 0, 100, 40)}, set())


def test_background_needs_bank_and_import_list():                                 # minor 2
    with pytest.raises(SystemExit, match="--background needs --bank"):
        make_plan([], PROBE_ROWS, args(background="screen.svg", bank=None))


def test_background_outside_the_view_at_this_zoom():                              # minor 2
    with pytest.raises(SystemExit, match="background.*outside the visible view at 100% zoom"):
        make_plan([], PROBE_ROWS, args(background="screen.svg", zoom=100))
    make_plan([], PROBE_ROWS, args(background="screen.svg", zoom=50))          # fits at 50 %


def test_style_typo_is_a_table_problem_before_drawing():                          # minor 3
    with pytest.raises(SystemExit, match=r"row 2: Style 'Invisble'.*Standard, Raised, Round, Invisible"):
        make_plan([row("Momentary", 27, 189, 216, 75, style="Invisble")], PROBE_ROWS, args())


def test_dropdown_value_takes_the_lists_spelling():                               # minor 3
    j = make_plan([row("Momentary", 27, 189, 216, 75, style="invisible")], PROBE_ROWS, args())[0]
    assert j["after_pictures"] == [("Style", "Invisible")]
    j = make_plan([row("Graphic:State Graphic", 286, 149, 37, 37, data_type="bit")], PROBE_ROWS, args())[0]
    assert j["before_pictures"] == [("Data Type", "Bit")]


def test_goto_screen_target_is_chosen_from_its_list_not_typed():
    j = make_plan([row("Goto Screen", 805, 121, 219, 48, style="Invisible", **{"Goto Screen": "2 - Screen_2"})],
                  PROBE_ROWS, args())[0]
    assert ("Goto Screen", "2 - Screen_2") in j["after_pictures"]
    assert [c[0] for c in j["cells"]] == []                     # a list cell: never typed
