"""copy_screen.py: the address files for a screen pasted from a finished one (no DIAScreen needed)."""
import openpyxl
import pytest

from addresses import read_tracking, save_tracking
from copy_screen import copy_rows, copy_files

HEAD = ["Row", "Element", "Type", "What", "Source", "Uses", "Kind", "Placeholder", "Variable", "Address",
        "In screen", "Status", "From"]


def r(row, source, variable="", address="", uses="Write", kind="bit", element="Momentary_001", placeholder="$1000.0"):
    d = dict.fromkeys(HEAD, "")
    d.update(Row=str(row), Element=element, Type="Momentary", What=source, Source=source, Uses=uses, Kind=kind,
             Placeholder=placeholder, Variable=variable, Address=address,
             From=variable if variable else "", Status="set")
    d["In screen"] = address or placeholder
    return d


TEMPLATE = [
    r(2, "btn-4st-conv-start", "hmi_xConv4Start", "{EtherLink1_1}1@M100"),
    r(3, "lamp-4st-conv-run", "hmi_xConv4Run", "{EtherLink1_1}1@M101", uses="Read"),
    r(4, "btn-mode-manual", "hmi_xModeManual", "{EtherLink1_1}1@M10"),
    r(5, "lamp-spare", "", "", uses="Read"),
    r(6, "nav-overview", uses="-", kind="-", placeholder=""),
]


def test_renamed_variables_get_a_fresh_address_and_are_found_again():
    rows, kept = copy_rows(TEMPLATE, [("Conv4", "Elevator")])
    start = rows[0]
    assert start["Variable"] == "hmi_xElevatorStart"
    assert start["Address"] == start["From"] == start["In screen"] == start["Element"] == start["Status"] == ""
    assert rows[1]["Variable"] == "hmi_xElevatorRun"


def test_shared_variables_are_kept_as_pasted():
    rows, kept = copy_rows(TEMPLATE, [("Conv4", "Elevator")])
    mode = rows[2]
    assert mode["Variable"] == "hmi_xModeManual"
    assert mode["In screen"] == "{EtherLink1_1}1@M10" and mode["Address"] == "{EtherLink1_1}1@M10"
    assert mode["Element"] == ""                 # the copy's element names differ: found by position if needed
    assert [k["Source"] for k in kept] == ["btn-mode-manual"]


def test_rows_without_a_variable_and_no_address_rows_are_unchanged():
    rows, _ = copy_rows(TEMPLATE, [("Conv4", "Elevator")])
    assert rows[3]["In screen"] == "$1000.0" and rows[3]["Variable"] == ""
    assert rows[4]["Uses"] == "-" and rows[4]["Status"] == "set"


def test_template_rows_are_not_changed():
    copy_rows(TEMPLATE, [("Conv4", "Elevator")])
    assert TEMPLATE[0]["Variable"] == "hmi_xConv4Start"


def test_replacements_apply_in_order():
    rows, _ = copy_rows(TEMPLATE, [("Conv4", "X"), ("XStart", "Go")])
    assert rows[0]["Variable"] == "hmi_xGo"


def table(path, sources):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Screen"
    ws.append(["Type", "X", "Y", "Write Address", "Source"])
    for i, s in enumerate(sources):
        ws.append(["Momentary", 10 * i, 10, "{EtherLink1_1}1@M100", s])
    wb.save(path)


def test_copy_files_writes_tracking_and_table_next_to_the_template(tmp_path):
    t = tmp_path / "conveyor_addresses.csv"
    save_tracking(t, TEMPLATE)
    table(tmp_path / "conveyor_table.xlsx", [x["Source"] for x in TEMPLATE])
    track, tab, kept = copy_files(t, "elevator", [("Conv4", "Elevator")])
    assert track == tmp_path / "elevator_addresses.csv"
    assert tab == tmp_path / "elevator_table.xlsx" and tab.exists()
    assert read_tracking(track)[0]["Variable"] == "hmi_xElevatorStart"
    assert len(kept) == 1


def test_copy_files_never_overwrites(tmp_path):
    t = tmp_path / "conveyor_addresses.csv"
    save_tracking(t, TEMPLATE)
    table(tmp_path / "conveyor_table.xlsx", ["a"])
    copy_files(t, "elevator", [("Conv4", "Elevator")])
    with pytest.raises(SystemExit, match="already exists"):
        copy_files(t, "elevator", [("Conv4", "Elevator")])


def test_copy_files_needs_the_build_table(tmp_path):
    t = tmp_path / "conveyor_addresses.csv"
    save_tracking(t, TEMPLATE)
    with pytest.raises(SystemExit, match="build table"):
        copy_files(t, "elevator", [("Conv4", "Elevator")])


def test_a_replacement_that_changes_nothing_is_an_error():
    with pytest.raises(SystemExit, match="Conv9"):
        copy_rows(TEMPLATE, [("Conv9", "Elevator")])
