from conftest import write_csv

from delta_mcp.csvtable import naming_issue, read_table


def codes(issues, sev=None):
    return [i.code for i in issues if sev is None or i.severity == sev]


def test_clean(tmp_path):
    p = write_csv(tmp_path / "GVL_HMI.csv", ["VAR,hmi_xStart,M200,BOOL,FALSE,Start", 'VAR,hmi_wTime,D1,WORD,5,"Preset, x100 ms"'])
    vars_, issues = read_table(p)
    assert [v.name for v in vars_] == ["hmi_xStart", "hmi_wTime"]
    assert vars_[1].comment == "Preset, x100 ms"
    assert codes(issues, "error") == [] and codes(issues, "warning") == []


def test_format_problems(tmp_path):
    p = tmp_path / "X_Local.csv"
    p.write_bytes(b"Class,Identifiers,Address,Type,Initial Value\nVAR,m_xA,,BOOL,,a, with comma\nVAR,m_xB,,BOOL,,caf\xc3\xa9\n")
    _, issues = read_table(p)
    c = codes(issues)
    assert {"CSV-HEADER", "CSV-COLUMNS", "CSV-ASCII", "CSV-CRLF"} <= set(c)


def test_value_problems(tmp_path):
    p = write_csv(tmp_path / "Main_Local.csv", [
        "VAR,m_xFlag,D5,BOOL,,bool on a word",
        "VAR,m_iCount,M5,INT,,int on a bit",
        "VAR,m_xDup,,BOOL,,",
        "VAR,m_xDup,,BOOL,,",
        "VAR,m_tmrA,M3,TIMER,,timer not on T",
        "VAR,m_iBig,D9,INT,99999,too big",
        "VAR,m_xX,X64.0,BOOL,,",
        "VAR,hmi_xLocal,M9,BOOL,,hmi outside gvl",
        "VAR,9bad,,BOOL,,",
    ])
    _, issues = read_table(p)
    c = codes(issues)
    assert c.count("CSV-TYPE-ADDR") == 3
    assert "CSV-DUP" in c and "CSV-INIT" in c and "CSV-ADDR" in c and "HMI-GVL" in c and "CSV-NAME" in c


def test_bom(tmp_path):
    p = tmp_path / "A_Local.csv"
    p.write_bytes(b"\xef\xbb\xbfClass,Identifiers,Address,Type,Initial Value,Comment\r\n")
    assert "CSV-BOM" in codes(read_table(p)[1])


def test_naming():
    assert naming_issue("i_xStart", "BOOL") is None
    assert naming_issue("hmi_diCount", "DINT") is None
    assert naming_issue("m_tmrIndex", "TIMER") is None
    assert naming_issue("m_etMode", "E_machinemode") is None
    assert "not 'b'" in naming_issue("bRunning", "BOOL")
    assert naming_issue("m_iCount", "DINT")
    assert naming_issue("FB_X_Instance_1", "FB_X") is None


def test_hmi_tags_fine_in_any_global_table(tmp_path):
    # one global table (2026-12-07): hmi_ tags may sit in GVL_ALL.csv or any other global CSV
    for name in ("GVL_ALL.csv", "INPUTS.CSV", "GVL_ALL_Added2.csv"):
        p = write_csv(tmp_path / name, ["VAR,hmi_xStart,M200,BOOL,FALSE,Start"])
        assert "HMI-GVL" not in codes(read_table(p)[1]), name


def test_hmi_tag_in_local_table_points_to_global_table(tmp_path):
    p = write_csv(tmp_path / "Main_Local.csv", ["VAR,hmi_xStart,M200,BOOL,FALSE,Start"])
    msg = [i.message for i in read_table(p)[1] if i.code == "HMI-GVL"]
    assert msg and "GVL_ALL.csv" in msg[0] and "local" in msg[0]
