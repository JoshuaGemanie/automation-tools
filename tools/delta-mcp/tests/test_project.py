import shutil
from pathlib import Path

import pytest
from conftest import write_csv

from delta_mcp import errors, project

REAL = Path(__file__).resolve().parents[2] / "Template" / "Conveyor_Ishida_BagMaker"


def codes(res, sev=None):
    return [i["code"] for i in res["issues"] if sev is None or i["severity"] == sev]


def test_clean_project(mini_project):
    res = project.check(mini_project)
    assert res["summary"]["error"] == 0 and res["summary"]["warning"] == 0, res["issues"]
    assert res["pous"]["FB_Pulse"]["kind"] == "fb" and res["pous"]["E_machinemode"]["kind"] == "dut"
    assert res["pous"]["Main"]["tables"] == ["Main_Local.csv"]


def test_project_level_problems(mini_project):
    write_csv(mini_project / "GVL_HMI.csv", ["VAR,hmi_wPulseTime,D1,WORD,2,", "VAR,hmi_diCount,D6,DINT,,", "VAR,hmi_iOther,D7,INT,,overlaps the DINT"])
    write_csv(mini_project / "FB_Pulse_Vars.csv", ["VAR_INPUT,i_xTrigger,,BOOL,,", "VAR_INPUT,i_wTime,,WORD,,",
                                                   "VAR_OUTPUT,q_xPulse,,BOOL,,", "VAR,xOld,,BOOL,,", "VAR,xActive,,BOOL,,",
                                                   "VAR,m_tmrX,T5,TIMER,,", "VAR,FB_Self,,FB_Pulse,,"])
    write_csv(mini_project / "Main_Local.csv", ["VAR,FB_Pulse_Instance_1,,FB_Pulse,,", "VAR,FB_Pulse_Instance_2,,FB_Pulse,,",
                                                "VAR,m_xPulse,,BOOL,,", "VAR,m_etMode,,E_machinemode,,",
                                                "VAR,m_xAllOutputsOff,,BOOL,,", "VAR,m_xGhost,,BOOL,,never used",
                                                "VAR,m_xMissing,,FB_Nowhere,,"])
    res = project.check(mini_project)
    c = codes(res)
    assert "ADDR-CLASH" in c                 # D7 used by the DINT and an INT
    assert "FB-TIMER" in c and "FB-RECURSION" in c
    assert "FB-T-MULTI" in c                 # FB uses T0 directly, 2 instances
    assert "TYPE-UNKNOWN" in c
    assert any("m_xGhost" in u for u in res["unused_locals"])


def test_undeclared_in_body(mini_project):
    (mini_project / "Main.st").write_text((mini_project / "Main.st").read_text() + "m_xPuls := TRUE;\n")
    res = project.check_file(mini_project / "Main.st")
    assert res["summary"]["error"] == 1 and "did you mean 'm_xPulse'" in res["issues"][0]["message"]


def test_import_order(mini_project):
    steps = project.import_order(mini_project)
    kinds = [s.split(":")[0].split(" ")[0] for s in steps]
    assert kinds.index("DUT") < kinds.index("FB") < kinds.index("Global") < kinds.index("Program")
    glob = [s for s in steps if s.startswith("Global")]
    # one global table: every global CSV goes into Default_Tag_Table, IO lists first
    assert all("Default_Tag_Table" in s for s in glob)
    assert [s.split("import ")[1] for s in glob] == ["INPUTS.CSV", "OUTPUTS.CSV", "GVL_HMI.csv"]


def test_one_global_table_note(mini_project):
    note = [i for i in project.check(mini_project)["issues"] if i["code"] == "GLOBAL-ONE"]
    assert len(note) == 1 and note[0]["severity"] == "info"
    assert "INPUTS.CSV" in note[0]["message"] and "GVL_ALL.csv" in note[0]["message"]
    for f in ("INPUTS.CSV", "OUTPUTS.CSV", "GVL_HMI.csv"):
        (mini_project / f).unlink()
    write_csv(mini_project / "GVL_ALL.csv", ["VAR,i_xEStop,X0.0,BOOL,,E-stop", "VAR,i_xStart,X0.1,BOOL,,Start",
                                            "VAR,q_xVSD1_Run,Y0.3,BOOL,,VSD1", "VAR,q_xTrippedLamp,Y0.0,BOOL,,Lamp",
                                            "VAR,hmi_wPulseTime,D1,WORD,2,", "VAR,hmi_diCount,D6,DINT,,"])
    res = project.check(mini_project)
    assert "GLOBAL-ONE" not in codes(res)
    assert res["summary"]["error"] == 0 and res["summary"]["warning"] == 0, res["issues"]


def test_find_and_free(mini_project):
    assert project.find_tags(mini_project, "D6")[0]["name"] == "hmi_diCount"
    assert project.find_tags(mini_project, "e-stop")[0]["name"] == "i_xEStop"
    free = project.free_addresses(mini_project, "D", start=0, count=6)
    assert free == ["D0", "D2", "D3", "D4", "D5", "D8"]   # D1, D6-D7 tags, D800 in body is beyond


def test_compare_copies(tmp_path):
    for sub, body in (("a", "x := 1;"), ("b", "x := 1;  \r\n"), ("c", "x := 2;")):
        (tmp_path / sub).mkdir()
        (tmp_path / sub / "FB_Pulse.st").write_text(body)
    res = project.compare_copies(tmp_path)
    assert len(res) == 1 and len(res[0]["versions"]) == 2


def test_known_errors(tmp_path):
    kb = tmp_path / "kb.json"
    shutil.copy(errors.DATA, kb)
    assert errors.match("Error 0500.0203: Unknown error", kb)[0]["code"] == "0500.0203"
    assert errors.match("Unsupported Data type: TIMER", kb)[0]["code"] == "0500.1001"
    errors.remember("0500.9999", r"0500\.9999", "Test", "cause", "fix", kb)
    assert errors.match("0500.9999 something", kb)[0]["fix"] == "fix"


@pytest.mark.skipif(not REAL.exists(), reason="real project folder not present")
def test_real_bag_maker_project_has_no_errors():
    res = project.check(REAL)
    assert res["summary"]["error"] == 0, [i for i in res["issues"] if i["severity"] == "error"]


@pytest.mark.skipif(not REAL.exists(), reason="real project folder not present")
def test_real_project_typo_is_caught(tmp_path):
    copy = tmp_path / "bm"
    shutil.copytree(REAL, copy)
    st = copy / "Main_BagMaker.st"
    st.write_text(st.read_text(encoding="ascii").replace("m_iBM_Step  := 10;", "m_iBM_Stp  := 10;", 1), encoding="ascii")
    res = project.check_file(st)
    errs = [i for i in res["issues"] if i["severity"] == "error"]
    assert len(errs) == 1 and "did you mean 'm_iBM_Step'" in errs[0]["message"]
