"""Stitch export (elements.csv + text.csv) -> a build_screen.py table."""
from pathlib import Path

import pytest

from s2s.table import COLUMNS, make_rows, read_outputs, write_table


def el(id, kind, box, hit=None, html_id="", text=""):
    x, y, w, h = box
    hx, hy, hw, hh = hit or box
    return dict(id=id, kind=kind, tag="div", html_id=html_id, text=text, x=x, y=y, w=w, h=h,
                hit_x=hx, hit_y=hy, hit_w=hw, hit_h=hh)


def txt(text, box):
    x, y, w, h = box
    return dict(text=text, font_family="Inter", font_px=12.0, font_weight="700", color="#fff", align="right",
                x=x, y=y, w=w, h=h)


def by_type(rows):
    return {(r["Type"], r["Label"]) for r in rows}


def test_button_becomes_momentary_at_its_touch_box_with_its_label():
    rows, skipped = make_rows([el("E01", "button", (10, 10, 120, 60), (14, 14, 112, 52), "btn-start", "START")], [])
    assert rows == [dict(rows[0], Type="Momentary", Label="START", X=14, Y=14, Width=112, Height=52)]
    assert rows[0]["Source"] == "E01 btn-start" and skipped == []


def test_button_types_follow_stitchtodias_rules():
    rows, _ = make_rows([el("E01", "button", (0, 0, 100, 40), html_id="nav-alarms", text="ALARMS"),
                         el("E02", "button", (0, 50, 40, 40), html_id="btn-freq-plus", text="+1"),
                         el("E03", "button", (0, 100, 40, 40), html_id="btn-freq-minus", text="-1")], [])
    assert by_type(rows) == {("Goto Screen", "ALARMS"), ("Increment", "+1"), ("Decrement", "-1")}
    nav = next(r for r in rows if r["Type"] == "Goto Screen")
    assert "target screen" in nav["Notes"].lower()


def test_lamps_values_and_clock():
    rows, _ = make_rows([el("E01", "lamp", (100, 10, 26, 27), (108, 18, 10, 11), "lamp-estop"),
                         el("E02", "indicator", (200, 10, 40, 18), text="41°C"),
                         el("E03", "indicator", (300, 10, 70, 27), text="14:03:22")],
                        [txt("50.00", (500, 100, 34, 15)), txt("2026-11-13", (500, 200, 70, 15))])
    types = {r["Source"].split()[0]: r["Type"] for r in rows}
    assert types == {"E01": "Simple Indicator", "E02": "Numeric Display", "E03": "Time Display",
                     "T1": "Numeric Display", "T2": "Date Display"}
    value = next(r for r in rows if r["Source"].startswith("T1"))
    # padded 2 px to (498,98,38,19), then grown to the 55x32 minimum keeping its right edge (536)
    assert (value["X"], value["Y"], value["Width"], value["Height"]) == (481, 91, 55, 32)
    assert "50.00" in value["Notes"]


def test_pictures_and_plain_text_are_left_to_the_background():
    rows, skipped = make_rows([el("E01", "panel", (0, 0, 500, 300)), el("E02", "icon", (5, 5, 20, 20)),
                               el("E03", "indicator", (10, 10, 90, 20), text="15 kW / 20 HP")],
                              [txt("Max Output Frequency", (20, 40, 130, 16)), txt("Hz", (60, 40, 14, 15))])
    assert rows == [] and skipped == []


def test_keypad_keys_are_skipped_unless_asked():
    els = [el(f"E{i:02d}", "button", (i * 50, 0, 45, 45), html_id=f"key-{i}", text=str(i)) for i in range(10)]
    rows, skipped = make_rows(els, [])
    assert rows == [] and len(skipped) == 10 and "keypad" in skipped[0][1].lower()
    rows, _ = make_rows(els, [], keep_keypad=True)
    assert len(rows) == 10 and {r["Type"] for r in rows} == {"Momentary"}


def test_element_covered_by_a_later_one_is_dropped():
    """Stitch overflow: the footer (later in the page) is painted over the buttons under it."""
    rows, skipped = make_rows([el("E01", "panel", (190, 562, 559, 38)),                   # a row of the table
                               el("E02", "button", (190, 569, 164, 31), html_id="btn-write", text="WRITE"),
                               el("E03", "button", (672, 508, 54, 47), html_id="btn-edit", text="EDIT"),
                               el("E04", "panel", (1, 543, 1022, 56)),                     # the footer
                               el("E05", "button", (13, 549, 142, 47), html_id="nav-overview", text="OVERVIEW")],
                              [txt("150", (600, 575, 27, 15))])                            # in E01's row
    assert by_type(rows) == {("Momentary", "EDIT"), ("Goto Screen", "OVERVIEW")}   # EDIT is only 25% covered
    assert {s[0] for s in skipped} == {"E02 btn-write", "T1 150"}
    assert all("covered" in s[1] for s in skipped)


def test_something_drawn_inside_an_element_does_not_hide_it():
    rows, _ = make_rows([el("E01", "button", (20, 20, 50, 30), text="GO"), el("E02", "icon", (25, 25, 10, 10))], [])
    assert by_type(rows) == {("Momentary", "GO")}


def test_off_page_and_overlapping_rows():
    rows, skipped = make_rows([el("E01", "button", (1000, 580, 60, 40), text="OUT"),
                               el("E02", "button", (100, 100, 80, 40), text="A"),
                               el("E03", "lamp", (150, 110, 20, 20))], [], page=(1024, 600))
    assert by_type(rows) == {("Simple Indicator", "")}
    reasons = dict(skipped)
    assert "page" in reasons["E01"] and "overlaps" in reasons["E02"]


def test_small_parts_grow_to_diascreen_minimum_sizes():
    """DIAScreen raises a Numeric Display to 55x32, a Time Display to 103x32, a Simple Indicator to height 18
    (seen 2026-11-24), growing right/down from X/Y. Grow them here instead, the way the design anchors them."""
    right = dict(txt("150", (616, 523, 21, 15)), align="right")      # padded box (614,521,25,19)
    left = dict(txt("42", (100, 300, 14, 15)), align="start")
    rows, skipped = make_rows([el("E01", "lamp", (811, 11, 27, 27), (819, 19, 11, 11)),
                               el("E02", "indicator", (940, 11, 71, 27), text="14:03:22")], [right, left])
    box = {r["Source"].split()[0]: (r["X"], r["Y"], r["Width"], r["Height"]) for r in rows}
    assert box["T1"] == (584, 514, 55, 32)          # right edge kept at 639, centred vertically
    assert box["T2"] == (98, 291, 55, 32)           # left edge kept
    assert box["E02"] == (921, 8, 103, 32)          # centred, then pushed back inside the 1024 page
    assert box["E01"] == (819, 15, 11, 18)          # only the height has a minimum
    assert "minimum" in next(r for r in rows if r["Source"].startswith("T1"))["Notes"]
    assert skipped == []


def test_grown_part_that_now_overlaps_is_reported():
    rows, skipped = make_rows([el("E01", "button", (640, 100, 50, 40), text="EDIT")],
                              [dict(txt("10.0", (600, 112, 27, 15)), align="start")])   # grows right into EDIT
    assert len(rows) == 1 and "overlaps" in skipped[0][1]


def test_write_and_read_back(tmp_path):
    rows, skipped = make_rows([el("E01", "button", (10, 10, 120, 60), html_id="btn-start", text="START")],
                              [txt("50.00", (500, 100, 34, 15))])
    out = tmp_path / "t.xlsx"
    write_table(out, rows, skipped, "demo")
    from openpyxl import load_workbook
    wb = load_workbook(out)
    ws = wb["Screen"]
    assert [c.value for c in ws[1]] == COLUMNS
    table = [[c.value for c in r] for r in ws.iter_rows(min_row=2)]
    assert ["Momentary", "START", 10, 10, 120, 60] in [r[:6] for r in table]       # numbers stay numbers
    assert len(table) == 2
    assert "Skipped" in wb.sheetnames


VFD = Path(__file__).parent.parent / "svg_out" / "stitch_delta_vfd_industrial_hmi"


@pytest.mark.skipif(not (VFD / "elements.csv").exists(), reason="VFD sample output not present")
def test_vfd_sample():
    els, texts = read_outputs(VFD)
    rows, skipped = make_rows(els, texts)
    labels = {r["Label"] for r in rows}
    assert {"OVERVIEW", "ACK", "SILENCE", "01 BASIC"} <= labels
    assert "WRITE TO DRIVE" not in labels and "ENTER" not in labels         # under the footer in Stitch
    assert not any(r["Label"] == "7" for r in rows)                          # keypad keys skipped
    boxes = [(r["X"], r["Y"], r["Width"], r["Height"]) for r in rows]
    for i, (x, y, w, h) in enumerate(boxes):                                 # build_screen refuses overlaps
        assert x >= 0 and y >= 0 and x + w <= 1024 and y + h <= 600
        for ox, oy, ow, oh in boxes[i + 1:]:
            assert not (x < ox + ow and ox < x + w and y < oy + oh and oy < y + h)


# --- pictures (pipeline step 5): picture boxes, Picture 0/1, missing pictures -------------------------------
from s2s.table import missing_pictures, picture_files

CONV = Path(__file__).parent / "fixtures" / "conveyor"
SCREEN = "stitch_industrial_conveyor_hmi_panel"


def conveyor(extra=()):
    els, texts = read_outputs(CONV)
    have = set((CONV / "have.txt").read_text(encoding="utf-8").split()) | set(extra)
    return els, texts, have


def rows_by_source(rows):
    return {r["Source"]: r for r in rows}


def table(extra=()):
    els, texts, have = conveyor(extra)
    return make_rows(els, texts, pictures=True, have=have)


def test_button_uses_picture_box_and_both_pictures():
    r = rows_by_source(table()[0])["E09 btn-start"]
    assert (r["X"], r["Y"], r["Width"], r["Height"]) == (27, 189, 216, 75)
    assert r["Picture 0"] == "E09_btn-start_button.svg"
    assert r["Picture 1"] == "E09_btn-start_button_pressed.svg"
    assert r["Style"] == "Invisible" and r["Label"] == ""


def test_glowing_lamp_was_drawn_on_so_its_picture_is_state_1():
    r = rows_by_source(table()[0])["E16 lamp-running"]
    assert r["Type"] == "Graphic:State Graphic" and r["Data Type"] == "Bit"
    assert r["State Counts"] == "2"            # Bit alone leaves State Counts at 1 (seen 2026-11-25)
    assert (r["X"], r["Y"], r["Width"], r["Height"]) == (286, 149, 37, 37)
    assert r["Picture 1"] == "E16_lamp-running_lamp.svg" and r["Picture 0"] == ""


def test_lamp_without_glow_was_drawn_off_so_its_picture_is_state_0():
    r = rows_by_source(table()[0])["E18 lamp-fault"]
    assert (r["X"], r["Y"], r["Width"], r["Height"]) == (296, 249, 17, 17)
    assert r["Picture 0"] == "E18_lamp-fault_lamp.svg" and r["Picture 1"] == ""


def test_missing_lamp_states_are_listed_with_the_file_to_make():
    els, texts, have = conveyor()
    rows, _ = make_rows(els, texts, pictures=True, have=have)
    miss = {(m["Source"], m["State"]): m for m in missing_pictures(rows, els, have)}
    assert set(miss) == {("E16 lamp-running", 0), ("E18 lamp-fault", 1),
                         ("E20 lamp-estop", 0), ("E22 lamp-guard", 0)}
    m = miss[("E16 lamp-running", 0)]
    assert m["File"] == "E16_lamp-running_lamp_off.svg"
    assert m["Size"] == "37x37" and m["Like"] == "E16_lamp-running_lamp.svg"
    assert miss[("E18 lamp-fault", 1)]["File"] == "E18_lamp-fault_lamp_on.svg"


def test_a_picture_the_user_added_is_picked_up():
    els, texts, have = conveyor(["E16_lamp-running_lamp_off.png"])
    rows, _ = make_rows(els, texts, pictures=True, have=have)
    assert rows_by_source(rows)["E16 lamp-running"]["Picture 0"] == "E16_lamp-running_lamp_off.png"
    assert ("E16 lamp-running", 0) not in {(m["Source"], m["State"]) for m in missing_pictures(rows, els, have)}


def test_button_without_pressed_picture_is_missing():
    els = [el("E01", "button", (10, 10, 120, 60), (14, 14, 112, 52), "btn-go", "GO")]
    els[0].update(states="normal", files="E01_btn-go_button.svg")
    have = {"E01_btn-go_button.svg"}
    rows, _ = make_rows(els, [], pictures=True, have=have)
    assert rows[0]["Picture 0"] == "E01_btn-go_button.svg" and rows[0]["Picture 1"] == ""
    assert [(m["State"], m["File"]) for m in missing_pictures(rows, els, have)] == [
        (1, "E01_btn-go_button_pressed.svg")]


def test_tiny_lamp_is_decoration():
    rows, skipped = table()
    assert "E35" not in {r["Source"].split()[0] for r in rows}
    assert any(s.startswith("E35") and "decoration" in why for s, why in skipped)


def test_slider_scale_labels_are_skipped():
    rows, skipped = table()
    labels = {"0%", "25%", "50%", "75%", "100%"}
    assert not [r for r in rows if r["Notes"].removeprefix("sample ").split(";")[0] in labels]
    assert sum("slider scale label" in why for _, why in skipped) == 5
    assert "E32" in {r["Source"].split()[0] for r in rows}          # the 75 % readout stays


def test_pictures_false_is_unchanged():
    els, texts, _ = conveyor()
    r = rows_by_source(make_rows(els, texts)[0])["E09 btn-start"]
    assert r["X"] == 32 and r["Picture 0"] == "" and r["Style"] == ""


def test_picture_files_sorted_unique_with_background():
    files = picture_files(table()[0], SCREEN)
    assert files == sorted(files) and len(files) == len(set(files)) == 17
    assert files[-1] == f"{SCREEN}.svg"
    assert "E18_lamp-fault_lamp.svg" in files and not [f for f in files if "_off." in f or "_on." in f]


def test_missing_pictures_sheet(tmp_path):
    els, texts, have = conveyor()
    rows, skipped = make_rows(els, texts, pictures=True, have=have)
    out = tmp_path / "t.xlsx"
    write_table(out, rows, skipped, SCREEN, missing=missing_pictures(rows, els, have))
    from openpyxl import load_workbook
    ws = load_workbook(out)["Missing pictures"]
    assert [c.value for c in ws[1]][:3] == ["Source", "State", "File"] and ws.max_row == 5


def _screen_folder(tmp_path, extra=()):
    import shutil
    d = tmp_path / SCREEN
    (d / "elements").mkdir(parents=True)
    for f in ("elements.csv", "text.csv"):
        shutil.copy(CONV / f, d / f)
    for f in list((CONV / "have.txt").read_text(encoding="utf-8").split()) + list(extra):
        (d / "elements" / f).write_text("<svg/>", encoding="utf-8")
    return d


def _run_cli(*args):
    import subprocess
    import sys
    root = Path(__file__).parent.parent
    return subprocess.run([sys.executable, str(root / "stitch2table.py"), *map(str, args)], cwd=root,
                          capture_output=True, text=True, encoding="utf-8")


def test_cli_writes_import_list_and_missing_pictures(tmp_path):
    d = _screen_folder(tmp_path)
    p = _run_cli(d)
    assert p.returncode == 0, p.stderr
    imports = (d / f"{SCREEN}_pictures.txt").read_text(encoding="utf-8").split()
    assert len(imports) == 17 and imports[-1] == f"{SCREEN}.svg"
    missing = (d / f"{SCREEN}_missing_pictures.txt").read_text(encoding="utf-8")
    assert "E16_lamp-running_lamp_off.svg" in missing and "E18_lamp-fault_lamp_on.svg" in missing
    assert "4 pictures missing" in p.stdout and "17 pictures to import" in p.stdout


def test_cli_rerun_after_the_user_adds_pictures(tmp_path):
    adds = ["E16_lamp-running_lamp_off.svg", "E18_lamp-fault_lamp_on.svg",
            "E20_lamp-estop_lamp_off.svg", "E22_lamp-guard_lamp_off.svg"]
    d = _screen_folder(tmp_path, adds)
    (d / f"{SCREEN}_missing_pictures.txt").write_text("stale", encoding="utf-8")
    p = _run_cli(d)
    assert p.returncode == 0, p.stderr
    assert len((d / f"{SCREEN}_pictures.txt").read_text(encoding="utf-8").split()) == 21
    assert not (d / f"{SCREEN}_missing_pictures.txt").exists()
    assert "no pictures missing" in p.stdout


def test_neighbours_whose_shadows_touch_are_both_kept_at_their_touch_box():
    # hit boxes 10 px apart, picture boxes (with shadow) overlap by 6 px
    a = dict(el("E01", "button", (0, 0, 108, 60), (4, 4, 100, 52), "btn-a", "A"), files="E01_btn-a_button.svg")
    b = dict(el("E02", "button", (102, 0, 108, 60), (106, 4, 100, 52), "btn-b", "B"), files="E02_btn-b_button.svg")
    rows, skipped = make_rows([a, b], [], pictures=True)
    got = {r["Source"]: (r["X"], r["Y"], r["Width"], r["Height"]) for r in rows}
    assert got == {"E01 btn-a": (4, 4, 100, 52), "E02 btn-b": (106, 4, 100, 52)}
    assert skipped == []
    assert all("touch box" in r["Notes"] for r in rows)


def test_button_or_lamp_without_any_picture_stays_visible():                      # pictures-plan minor 5
    els, texts, have = conveyor()
    els = [dict(e, files="") if e["id"] in ("E10", "E16") else e for e in els]
    by = rows_by_source(make_rows(els, texts, pictures=True, have=have)[0])
    plain = rows_by_source(make_rows(els, texts)[0])
    stop, lamp = by["E10 btn-stop"], by["E16 lamp-running"]
    assert stop["Label"] == "STOP" and stop["Style"] == "" and stop["Picture 0"] == ""
    assert (stop["X"], stop["Y"], stop["Width"], stop["Height"]) == tuple(
        plain["E10 btn-stop"][k] for k in ("X", "Y", "Width", "Height"))
    assert lamp["Type"] == "Simple Indicator"
    assert by["E09 btn-start"]["Style"] == "Invisible"                             # the others are unchanged
