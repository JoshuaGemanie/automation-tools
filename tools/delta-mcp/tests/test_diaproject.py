import os
from pathlib import Path

import pytest
from conftest import write_csv

from delta_mcp import diaproject

# the real V11 project, if this PC has it (SharePoint sync). V10 still has the X-ray on X1.12 (now X0.13)
REAL_PRJ = Path.home() / ("TechnoServe/Technoserve EEE-Atlantis - Documents/Atlantis/Projects/Malelane/plc/"
                          "Ishida_To_Index_To_BagMachineV11")
REAL_CODE = Path(__file__).resolve().parents[2] / "Template" / "Conveyor_Ishida_BagMaker"


def node(name, typ, addr, comment=""):
    c = f"<Comment>{comment}</Comment>" if comment else ""
    return f'<Node name="{name}" type="T_{typ}" access="ReadWrite" directaddress="{addr}">{c}</Node>'


def make_dia_project(tmp_path: Path, tables: dict[str, list[str]]) -> Path:
    """A DIADesigner project folder with only the parts this module reads."""
    d = tmp_path / "Proj"
    (d / "DiaTag").mkdir(parents=True)
    body = "".join(f'<Node name="{t}" nodeflags="NonAccessibleName">{"".join(rows)}</Node>' for t, rows in tables.items())
    (d / "DiaTag" / "93c1aa0a-0000.xml").write_text(
        '<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n<Symbolconfiguration><Header>'
        '<ProjectInfo name="Proj" devicename="Controller_1" /></Header><TypeList /><NodeList>'
        f'<Node name="Controller_1" nodeflags="NonAccessibleName">{body}'
        '<Node name="C_Tag_Table" nodeflags="NonAccessibleName" /></Node></NodeList></Symbolconfiguration>',
        encoding="utf-8-sig")
    (d / "DiaTag" / "DeviceList.xml").write_text('<?xml version="1.0"?><DeviceList><ProjectInfo /></DeviceList>')
    (d / "Proj.diade").write_bytes(b"IOQ01w4mqc")       # encrypted in real life
    return d


@pytest.fixture
def matching(tmp_path, mini_project):
    return make_dia_project(tmp_path, {
        "INPUTS": [node("i_xEStop", "BOOL", "X0.0", "E-stop"), node("i_xStart", "BOOL", "X0.1", "Start")],
        "OUTPUTS": [node("q_xVSD1_Run", "BOOL", "Y0.3", "VSD1"), node("q_xTrippedLamp", "BOOL", "Y0.0", "Lamp")],
        "GVL_HMI": [node("hmi_wPulseTime", "WORD", "D1", "Pulse x100 ms"), node("hmi_diCount", "DINT", "D6", "Count (D6-D7)")],
    })


def test_read_tags(matching):
    xml, diade = diaproject.find_tag_file(matching)
    assert xml.name == "93c1aa0a-0000.xml" and diade.name == "Proj.diade"
    tags = diaproject.read_tags(xml)
    assert [(t.name, t.table, t.address, t.type) for t in tags][:1] == [("i_xEStop", "INPUTS", "X0.0", "BOOL")]
    assert len(tags) == 6 and tags[-1].comment == "Count (D6-D7)"


def test_find_from_diade_or_xml(matching):
    assert diaproject.find_tag_file(matching / "Proj.diade")[0].parent.name == "DiaTag"
    xml = next((matching / "DiaTag").glob("9*.xml"))
    assert diaproject.find_tag_file(xml) == (xml, matching / "Proj.diade")


def test_not_a_project(tmp_path):
    with pytest.raises(FileNotFoundError, match="DiaTag"):
        diaproject.find_tag_file(tmp_path)


def test_all_match(matching, mini_project):
    res = diaproject.compare_tags(matching, mini_project)
    s = res["summary"]
    assert s["matched"] == 6 and s["not_in_project"] == 0 and s["not_in_csvs"] == 0
    assert s["address_differs"] == s["type_differs"] == s["comment_differs"] == s["renamed"] == 0
    assert "note" not in res                       # tag file written after the .diade here


def test_differences(matching, mini_project):
    # a new change set not imported yet, a spare input renamed in the CSV, and edits
    write_csv(mini_project / "GVL_HMI_Added3.csv", ["VAR,hmi_xNewButton,M300,BOOL,,new", "VAR,hmi_xNoAddr,,BOOL,,"])
    write_csv(mini_project / "INPUTS.CSV", ["VAR,i_xEStop,X0.0,BOOL,,E-stop", "VAR,i_xStartPB,X0.1,BOOL,,Start"])
    write_csv(mini_project / "GVL_HMI.csv", ["VAR,hmi_wPulseTime,D2,WORD,2,Pulse x100 ms",
                                             "VAR,hmi_diCount,D6,INT,,Count of bags"])
    res = diaproject.compare_tags(matching, mini_project)
    assert res["not_in_project"] == {"GVL_HMI_Added3.csv": [{"name": "hmi_xNewButton", "address": "M300", "type": "BOOL"}]}
    assert res["not_compared"]["names"] == ["hmi_xNoAddr"]
    assert res["renamed"] == [{"csv_name": "i_xStartPB", "project_name": "i_xStart", "address": "X0.1",
                               "csv_file": "INPUTS.CSV", "project_table": "INPUTS"}]
    assert res["not_in_csvs"] == []
    assert [d["name"] for d in res["address_differs"]] == ["hmi_wPulseTime"]
    assert res["type_differs"] == [{"name": "hmi_diCount", "project": "DINT", "csv": "INT", "csv_file": "GVL_HMI.csv"}]
    assert [d["name"] for d in res["comment_differs"]] == ["hmi_diCount"]


def test_only_in_project_and_stale_note(matching, mini_project):
    xml = next((matching / "DiaTag").glob("9*.xml"))
    xml.write_text(xml.read_text(encoding="utf-8-sig").replace(
        "</Node><Node name=\"C_Tag_Table\"",
        "</Node><Node name=\"Default_Tag_Table\">" + node("Ishida_Pulse_ON_Time", "WORD", "W5000") +
        "</Node><Node name=\"C_Tag_Table\""), encoding="utf-8-sig")
    old = (matching / "Proj.diade").stat().st_mtime
    os.utime(xml, (old - 3600, old - 3600))
    res = diaproject.compare_tags(matching, mini_project)
    assert res["not_in_csvs"] == [{"name": "Ishida_Pulse_ON_Time", "table": "Default_Tag_Table",
                                   "address": "none (internal W5000)", "type": "WORD"}]
    assert "older than the last project save" in res["note"]


def test_internal_w_address(tmp_path, mini_project):
    # DIADesigner lists tags with no fixed address at W5000.. : equal to an empty CSV address, not to X0.1
    prj = make_dia_project(tmp_path, {
        "INPUTS": [node("i_xEStop", "BOOL", "W5001.0", "E-stop"), node("i_xStart", "BOOL", "X0.1", "Start")],
        "GVL_HMI": [node("hmi_xNoAddr", "BOOL", "W5002.0")]})
    write_csv(mini_project / "GVL_HMI.csv", ["VAR,hmi_xNoAddr,,BOOL,,"])
    write_csv(mini_project / "OUTPUTS.CSV", [])
    res = diaproject.compare_tags(prj, mini_project)
    assert res["address_differs"] == [{"name": "i_xEStop", "project": "none (internal W5001.0)", "csv": "X0.0",
                                       "csv_file": "INPUTS.CSV"}]
    assert res["summary"]["matched"] == 3 and "not_compared" not in res


def test_local_tables_ignored(matching, mini_project):
    write_csv(mini_project / "Main_Local.csv", ["VAR,m_tmrX,T5,TIMER,,", "VAR,m_xPulse,,BOOL,,"])
    assert diaproject.compare_tags(matching, mini_project)["summary"]["not_in_project"] == 0


@pytest.mark.skipif(not (REAL_PRJ.is_dir() and REAL_CODE.is_dir()), reason="real project not on this PC")
def test_real_v11():
    res = diaproject.compare_tags(REAL_PRJ, REAL_CODE)
    s = res["summary"]
    assert s["project_tags"] > 100 and s["matched"] > 100
    assert s["address_differs"] == 0
