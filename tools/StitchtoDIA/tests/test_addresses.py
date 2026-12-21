"""The tracking CSV and placeholder addresses (s2s/addresses.py)."""
from openpyxl import load_workbook

from s2s.addresses import (TRACK_COLUMNS, add_placeholders, place_holders, read_tracking, tracking_rows, uses,
                           write_tracking)
from test_table import SCREEN, _run_cli, _screen_folder, table
from test_table import conveyor as _fixture


def conveyor():
    els, texts, _ = _fixture()
    return table()[0], els, texts


def test_uses_per_type():
    assert uses("Momentary") == ("Write", "bit") and uses("Graphic:State Graphic") == ("Read", "bit")
    assert uses("Numeric Display") == ("Read", "word") and uses("Slider") == ("Write+Read", "word")
    assert uses("Goto Screen") == ("-", "-") and uses("Time Display") == ("-", "-")
    assert uses("Simple Indicator") == ("Read", "bit")


def test_placeholders_bits_then_words_in_table_order():
    rows = [{"Type": t} for t in ["Momentary"] * 17 + ["Numeric Display", "Goto Screen", "Slider"]]
    ph = place_holders(rows)
    assert ph[0] == "$1000.0" and ph[15] == "$1000.15" and ph[16] == "$1001.0"
    assert ph[17:] == ["$2000", "", "$2001"]


def test_conveyor_tracking_rows():
    t = {r["Source"]: r for r in tracking_rows(*conveyor())}
    assert len(t) == 17
    start = t["E09 btn-start"]
    assert (start["Row"], start["Uses"], start["Kind"], start["Placeholder"]) == (3, "Write", "bit", "$1000.0")
    assert start["What"] == "START" and t["E16 lamp-running"]["What"] == "RUNNING"
    assert t["T19 1450"]["What"] == "MOTOR SPEED" and t["E33 sld-setpoint"]["What"] == "SPEED SETPOINT"
    assert all(r["Status"] == "placeholder" for r in t.values() if r["Uses"] != "-")
    assert sum(r["Uses"] == "-" for r in t.values()) == 4


def test_placeholders_go_into_the_table():
    rows = [{"Type": "Momentary", "Write Address": "", "Read Address": ""},
            {"Type": "Slider", "Write Address": "", "Read Address": ""}]
    add_placeholders(rows)
    assert rows[0]["Write Address"] == "$1000.0" and rows[0]["Read Address"] == ""
    assert rows[1]["Write Address"] == rows[1]["Read Address"] == "$2000"


def test_rerun_keeps_user_cells_by_source():
    first = tracking_rows(*conveyor())
    edited = [dict(r) for r in reversed(first)]                # the user sorted it in Excel
    for r in edited:
        if r["Source"] == "E09 btn-start":
            r.update(Variable="i_xStart", Address="X0.1", Element="Momentary_002")
    again = {r["Source"]: r for r in tracking_rows(*conveyor(), old=edited)}
    assert (again["E09 btn-start"]["Variable"], again["E09 btn-start"]["Element"]) == ("i_xStart", "Momentary_002")
    assert again["E09 btn-start"]["Address"] == "X0.1" and again["E10 btn-stop"]["Variable"] == ""


def test_write_and_read_tracking(tmp_path):
    p = tmp_path / "x_addresses.csv"
    write_tracking(p, tracking_rows(*conveyor()))
    back = read_tracking(p)
    assert list(back[0]) == TRACK_COLUMNS and back[1]["Placeholder"] == "$1000.0"


def test_cli_writes_tracking_csv(tmp_path):
    d = _screen_folder(tmp_path)
    p = _run_cli(d)
    assert p.returncode == 0, p.stderr
    track = read_tracking(d / f"{SCREEN}_addresses.csv")
    assert len(track) == 17 and list(track[0]) == TRACK_COLUMNS
    ws = load_workbook(d / f"{SCREEN}_table.xlsx")["Screen"]
    head = [c.value for c in ws[1]]
    start = [c.value for c in ws[3]]
    assert start[head.index("Write Address")] == "$1000.0"
    assert "13 addresses (13 placeholders, 0 set by you)" in p.stdout     # 4 rows need none


def test_table_gets_the_tracked_address_not_only_the_placeholder():      # review C1
    rows, els, texts = conveyor()
    old = tracking_rows(rows, els, texts)
    for t in old:
        if t["Source"] == "E09 btn-start":
            t["Address"] = "M2000"
    track = tracking_rows(rows, els, texts, old=old)
    add_placeholders(rows, track)
    by = {r["Source"]: r for r in rows}
    assert by["E09 btn-start"]["Write Address"] == "M2000" and by["E10 btn-stop"]["Write Address"] == "$1000.1"


def test_from_column_is_kept():                                           # review I3
    assert TRACK_COLUMNS.index("From") == TRACK_COLUMNS.index("Address") + 1
    rows, els, texts = conveyor()
    old = tracking_rows(rows, els, texts)
    old[1].update(Variable="i_xStart", Address="M2000", From="i_xStart")
    assert tracking_rows(rows, els, texts, old=old)[1]["From"] == "i_xStart"


def test_read_tracking_saved_by_excel(tmp_path):                         # review I4
    p = tmp_path / "x_addresses.csv"
    p.write_bytes("Row;Element;What;Source\n3;Momentary_002;Température;E09 btn-start\n".encode("cp1252"))
    assert read_tracking(p)[0]["What"] == "Température" and read_tracking(p)[0]["Source"] == "E09 btn-start"


def test_cli_o_names_the_tracking_csv_after_the_table(tmp_path):          # review I5
    d = _screen_folder(tmp_path)
    p = _run_cli(d, "-o", tmp_path / "pump.xlsx")
    assert p.returncode == 0, p.stderr
    assert (tmp_path / "pump_addresses.csv").exists()
