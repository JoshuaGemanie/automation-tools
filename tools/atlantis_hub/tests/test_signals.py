import os
import time
from pathlib import Path

import pytest
from helpers import CSV_FOLDER, DPA, XML, make_dia_project, needs_files, node

from atlantis_hub.signals import apply_live, build, live_items, to_dict
from atlantis_hub.sources import HmiRef, QetRow

HEADER = "Class,Identifiers,Address,Type,Initial Value,Comment"


def write_csv(path: Path, rows):
    path.write_bytes(("\r\n".join([HEADER] + rows) + "\r\n").encode("ascii"))


def ref(by, r, key="ReadVar", screen=1, element=1):
    return HmiRef(screen=screen, screen_name="S", element=element, kind="State Graphic", key=key, by=by, ref=r,
                  link="EtherLink2_1", station="1", x=0, y=0, w=10, h=10)


def row(sl, name):
    return next(r for r in sl.rows if r.tag == name)


@pytest.fixture
def small(tmp_path):
    prj = make_dia_project(tmp_path, {"Default_Tag_Table": [
        node("hmi_xA", "BOOL", "M220", "Jog"), node("only_prj", "BOOL", "M221"), node("t_type", "WORD", "D10"),
        node("a1", "BOOL", "M300"), node("a2", "BOOL", "M300"), node("i_xStart", "BOOL", "X0.14"),
        node("hmi_xNobody", "BOOL", "M240"), node("w_tag", "WORD", "W5002"), node("t_bit", "BOOL", "D25.0"),
        node("hmi_diCount", "DINT", "D6"), node("hmi_rSpeed", "REAL", "D10"), node("hmi_wStep", "WORD", "D4")]})
    csvs = tmp_path / "csv"
    csvs.mkdir()
    write_csv(csvs / "GVL_HMI.csv", ["VAR,hmi_xA,M220,BOOL,,Jog", "VAR,only_csv,M222,BOOL,,", "VAR,t_type,D10,INT,,"])
    hmi = [ref("address", "M220"), ref("address", "M999", element=2), ref("name", "nope_tag", element=3),
           ref("name", "i_xStart", key="WriteVar", element=4), ref("address", "D25", element=5),
           ref("address", "M300", element=6)]
    return prj, csvs, hmi


def test_needs_a_source():
    with pytest.raises(ValueError):
        build()


def test_join_by_name_and_address(small):
    prj, csvs, hmi = small
    sl = build(project=prj, folder=csvs, hmi=hmi)
    r = row(sl, "hmi_xA")
    assert r.in_project and r.csv_file == "GVL_HMI.csv" and len(r.hmi) == 1 and r.problems == []
    assert r.address == "M220" and r.type == "BOOL" and r.comment == "Jog" and r.table == "Default_Tag_Table"


def test_problems(small):
    prj, csvs, hmi = small
    sl = build(project=prj, folder=csvs, hmi=hmi)
    assert row(sl, "only_csv").problems == ["csv_only"]
    assert "project_only" in row(sl, "only_prj").problems
    assert "type_differs" in row(sl, "t_type").problems
    assert "shared_address" in row(sl, "a1").problems and "shared_address" in row(sl, "a2").problems
    assert len(row(sl, "a1").hmi) == 1 and len(row(sl, "a2").hmi) == 1
    assert [(o.ref, o.by) for o in sl.hmi_orphans] == [("M999", "address"), ("nope_tag", "name"), ("D25", "address")]
    assert "hmi_writes_non_hmi" in row(sl, "i_xStart").problems
    assert "hmi_tag_unused" in row(sl, "hmi_xNobody").problems
    assert row(sl, "w_tag").address == ""


def test_no_hmi_source_no_hmi_problems(small):
    prj, csvs, _ = small
    sl = build(project=prj, folder=csvs)
    assert "hmi_tag_unused" not in row(sl, "hmi_xNobody").problems


def test_project_only_needs_csv_source(small):
    prj, _, _ = small
    sl = build(project=prj)
    assert row(sl, "only_prj").problems == []


def test_d_bit_is_not_d_word(small):
    prj, csvs, hmi = small
    sl = build(project=prj, hmi=hmi)
    assert row(sl, "t_bit").hmi == []
    assert "D25" in [o.ref for o in sl.hmi_orphans]


def test_stale_note_carried(small):
    prj, _, _ = small
    xml = next((prj / "DiaTag").glob("93*.xml"))
    old = time.time() - 3600
    os.utime(xml, (old, old))
    sl = build(project=prj)
    assert any("older than the last project save" in n for n in sl.notes)


def test_sources_recorded(small):
    prj, csvs, hmi = small
    sl = build(project=prj, folder=csvs, hmi=hmi)
    assert [s["name"] for s in sl.sources] == ["project", "csv", "hmi"]
    assert all(s["read_at"] for s in sl.sources)


def test_qet_attached_by_address(small):
    prj, _, _ = small
    sl = build(project=prj, qet=[QetRow("X0.14", "S14", "Start button"), QetRow("X9.9", "S99", "spare")])
    assert row(sl, "i_xStart").qet == QetRow("X0.14", "S14", "Start button")


def test_live_items_types(small):
    prj, _, _ = small
    items = dict(live_items(build(project=prj)))
    assert items["hmi_xA"] == "M220"
    assert items["hmi_wStep"] == "D4:WORD"
    assert items["hmi_diCount"] == "D6:DINT"
    assert items["hmi_rSpeed"] == "D10:REAL"
    assert items["t_bit"] == "D25.0"
    assert "w_tag" not in items


def test_apply_live(small):
    prj, _, _ = small
    sl = build(project=prj)
    apply_live(sl, {"M220": True})
    assert row(sl, "hmi_xA").live is True and row(sl, "only_prj").live is None
    apply_live(sl, None)
    assert row(sl, "hmi_xA").live is None


def test_to_dict_is_json(small):
    import json
    prj, csvs, hmi = small
    d = to_dict(build(project=prj, folder=csvs, hmi=hmi))
    json.dumps(d)
    assert set(d) >= {"rows", "hmi_orphans", "sources", "notes"}
    assert d["rows"][0]["hmi"] == [] or isinstance(d["rows"][0]["hmi"][0], dict)


@needs_files
def test_real_sources():
    sl = build(project=XML, folder=CSV_FOLDER, hmi=DPA)
    assert len([r for r in sl.rows if r.in_project]) == 165
    assert sl.hmi_orphans == []          # D25.0-3 are bits of hmi_iSimPockets (D25)
    assert sorted(h.ref for h in row(sl, "hmi_iSimPockets").hmi) == ["D25.0", "D25.1", "D25.2", "D25.3"]
    assert row(sl, "hmi_xCV01_Jog").hmi


def test_orphans_carry_problem_code(small):
    prj, csvs, hmi = small
    d = to_dict(build(project=prj, hmi=hmi))
    assert [(o["ref"], o["problem"]) for o in d["hmi_orphans"]] == [
        ("M999", "hmi_unknown_address"), ("nope_tag", "hmi_unknown_tag"), ("D25", "hmi_unknown_address")]


def test_word_bit_element_attaches_to_word_tag(tmp_path):
    prj = make_dia_project(tmp_path, {"T": [node("hmi_iPockets", "INT", "D25")]})
    sl = build(project=prj, hmi=[ref("address", "D25.2")])
    r = row(sl, "hmi_iPockets")
    assert [h.ref for h in r.hmi] == ["D25.2"] and r.problems == [] and sl.hmi_orphans == []
