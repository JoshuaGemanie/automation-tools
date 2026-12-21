"""addresses.py: DIADesigner variables -> addresses for the tracking CSV (no DIAScreen needed)."""
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from addresses import (delta_address, read_tracking, read_variables, resolve, save_tracking, target,
                       update_table)

VARS = Path(__file__).parent / "fixtures" / "vars"
COLS = ["Row", "Element", "Type", "What", "Source", "Uses", "Kind", "Placeholder", "Variable", "Address",
        "In screen", "Status"]


def track_row(uses, kind, **cells):
    r = dict.fromkeys(COLS, "")
    r.update(Row="3", Type="Momentary", Source="E09 btn-start", Uses=uses, Kind=kind,
             Placeholder="$1000.0" if kind == "bit" else "$2000", Status="placeholder")
    r.update(cells)
    return r


def vars_of(**named):
    return {n.lower(): dict(name=n, address=a, type=t, file="T.CSV") for n, (a, t) in named.items()}


def test_conveyor_variables_resolve():
    v, problems = read_variables(sorted(VARS.glob("*.CSV")))
    assert v["i_xstart"]["address"] == "X0.1" and v["q_xstartlightgreen"]["address"] == "Y0.0"
    assert problems == []


def test_variable_names_ignore_case():
    v, _ = read_variables(sorted(VARS.glob("*.CSV")))
    rows = resolve([track_row("Read", "bit", Variable="I_XSTART")], v)
    assert rows[0]["Address"] == "X0.1" and rows[0]["Status"] == "to set"


def test_button_writing_an_input_is_a_problem():
    rows = resolve([track_row("Write", "bit", Variable="i_xStart")], vars_of(i_xStart=("X0.1", "BOOL")))
    assert "input" in rows[0]["Status"] and rows[0]["Address"] == ""


def test_problems_are_reported_not_typed():
    v = vars_of(a=("", "BOOL"), b=("D10", "INT"), c=("%MW3", "INT"), d=("M5", "BOOL"))
    st = [r["Status"] for r in resolve([track_row("Read", "bit", Variable=n) for n in "abcd"]
                                        + [track_row("Read", "bit", Variable="zz")], v)]
    assert st[0].startswith("no address") and "word" in st[1] and "%MW3" in st[2] and st[3] == "to set"
    assert "not in the variables" in st[4]


def test_word_variable_on_a_display_and_bit_mismatch():
    v = vars_of(speed=("D10", "INT"), flag=("M3", "BOOL"))
    ok, bad = resolve([track_row("Read", "word", Variable="speed"), track_row("Read", "word", Variable="flag")], v)
    assert ok["Address"] == "D10" and ok["Status"] == "to set" and "bit" in bad["Status"]


def test_iec_bits_become_delta():
    assert delta_address("%IX0.3") == ("X0.3", "") and delta_address("%QX1.2") == ("Y1.2", "")
    assert delta_address("M2000") == ("M2000", "") and delta_address("")[1].startswith("no address")
    assert delta_address("%MW3")[0] == "" and "%MW3" in delta_address("%MW3")[1]


def test_variable_wins_and_placeholder_is_the_fallback():
    r = resolve([track_row("Write", "bit", Variable="d", Address="M9"), track_row("Write", "bit")],
                vars_of(d=("M5", "BOOL")))
    assert r[0]["Address"] == "M5" and target(r[1]) == "$1000.0" and r[1]["Status"] == "to set"


def test_already_in_screen_is_set_and_no_address_rows_stay_dash():
    r = resolve([track_row("Write", "bit", **{"In screen": "$1000.0"}), track_row("-", "-", Placeholder="",
                                                                                  Status="-")], {})
    assert r[0]["Status"] == "set" and r[1]["Status"] == "-"


def test_resolve_ignores_row_order():
    a = track_row("Write", "bit", Source="E1", Variable="d")
    b = track_row("Read", "word", Source="E2")
    assert [r["Source"] for r in resolve([b, a], vars_of(d=("M5", "BOOL")))] == ["E2", "E1"]


def test_same_name_two_addresses_is_a_problem(tmp_path):
    head = "Class,Identifiers,Address,Type,Initial Value,Comment\n"
    (tmp_path / "A.CSV").write_text(head + "VAR,i_xStart,X0.1,BOOL,,\n", encoding="utf-8")
    (tmp_path / "B.CSV").write_text(head + "VAR,i_xStart,M2000,BOOL,,\n", encoding="utf-8")
    _, problems = read_variables([tmp_path / "A.CSV", tmp_path / "B.CSV"])
    assert problems == ["i_xStart: X0.1 in A.CSV, M2000 in B.CSV"]


def test_variables_csv_cp1252_and_semicolons(tmp_path):
    f = tmp_path / "V.CSV"
    f.write_bytes("Class;Identifiers;Address;Type;Initial Value;Comment\nVAR;bTemp°;D5;INT;;\n".encode("cp1252"))
    v, _ = read_variables([f])
    assert v["btemp°"]["address"] == "D5"


def test_not_a_variables_export(tmp_path):
    f = tmp_path / "X.CSV"
    f.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="not a DIADesigner variables export"):
        read_variables([f])


def test_save_tracking_open_in_excel(tmp_path, monkeypatch):
    import builtins
    real = builtins.open

    def locked(path, mode="r", *a, **kw):
        if "w" in mode:
            raise PermissionError(13, "Permission denied", str(path))
        return real(path, mode, *a, **kw)
    monkeypatch.setattr(builtins, "open", locked)
    with pytest.raises(SystemExit, match="open in Excel"):
        save_tracking(tmp_path / "x_addresses.csv", [track_row("Write", "bit")])


def test_save_and_read_keep_the_header(tmp_path):
    p = tmp_path / "x_addresses.csv"
    save_tracking(p, [track_row("Write", "bit", Variable="d")])
    back = read_tracking(p)
    assert list(back[0]) == COLS and back[0]["Variable"] == "d"


def test_update_table_writes_targets(tmp_path):
    t = tmp_path / "x_table.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Screen"
    ws.append(["Type", "X", "Write Address", "Read Address"])
    ws.append(["Momentary", 1, "$1000.0", ""])
    ws.append(["Slider", 2, "$2000", "$2000"])
    ws.append(["Goto Screen", 3, "", ""])
    wb.save(t)
    track = [track_row("Write", "bit", Row="2", Address="M5"), track_row("Write+Read", "word", Row="3"),
             track_row("-", "-", Row="4", Placeholder="")]
    update_table(t, track)
    rows = [[c.value for c in r] for r in load_workbook(t)["Screen"].iter_rows(min_row=2)]
    assert rows[0][2:] == ["M5", None] and rows[1][2:] == ["$2000", "$2000"] and rows[2][2:] == [None, None]


def test_tracking_path():
    from addresses import tracking_path
    assert tracking_path(Path("d/x_table.xlsx")) == Path("d/x_addresses.csv")


def test_record_element_fills_the_row(tmp_path):
    from addresses import record_element
    p = tmp_path / "x_addresses.csv"
    save_tracking(p, [track_row("Write", "bit", Row="3"), track_row("Read", "bit", Row="6", Source="E16")])
    assert record_element(tmp_path / "x_table.xlsx", "E09 btn-start", "Momentary_002") is True
    rows = read_tracking(p)
    assert rows[0]["Element"] == "Momentary_002" and rows[1]["Element"] == ""


def test_record_element_without_tracking_file(tmp_path):
    from addresses import record_element
    assert record_element(tmp_path / "x_table.xlsx", 3, "Momentary_002") is False


def test_element_check_refuses_other_element():
    from set_addresses import element_ok
    assert element_ok("State Graphic_018", "State Graphic", ("0", "0"), (286, 149)) is False   # the background
    assert element_ok("Momentary_002", "Momentary", ("27", "189"), (27, 189)) is True
    assert element_ok("Momentary_002", "Momentary", ("29", "187"), (27, 189)) is True          # within 3 px
    assert element_ok("Momentary_003", "Momentary", ("27", "267"), (27, 189)) is False
    assert element_ok("Goto Screen_015", "Momentary", ("27", "189"), (27, 189)) is False
    assert element_ok(None, "Momentary", (None, None), (27, 189)) is False


def test_rows_to_type_skips_problems_and_done():
    from set_addresses import rows_to_type
    rows = [track_row("Write", "bit", Status="to set", Source="a"),
            track_row("Write", "bit", Status="set", Source="b"),
            track_row("Write", "bit", Status="i_xStart: X0.1 is a PLC input", Source="c"),
            track_row("-", "-", Status="-", Source="d")]
    assert [r["Source"] for r in rows_to_type(rows)] == ["a"]


def test_data_size_per_type():
    from addresses import data_size
    assert data_size("INT") == ("Word", "Signed Decimal") and data_size("uint") == ("Word", "Unsigned Decimal")
    assert data_size("WORD") == ("Word", "Unsigned Decimal") and data_size("DINT") == ("Double Word", "Signed Decimal")
    assert data_size("UDINT") == ("Double Word", "Unsigned Decimal") and data_size("REAL") == ("Double Word", "Floating")
    assert data_size("LREAL") == ("Quad Word", "Floating") and data_size("BOOL") is None and data_size("") is None


def test_plc_addresses_need_a_link_but_placeholders_dont():
    from set_addresses import link_problem
    rows = [track_row("Write", "bit", Status="to set"), track_row("Read", "bit", Status="to set", Address="Y0.0")]
    assert link_problem(rows[:1], None) == ""                       # $1000.0: internal memory
    assert "--link" in link_problem(rows, None) and "Y0.0" in link_problem(rows, None)
    assert link_problem(rows, "EtherLink1_1") == ""
    rows.append(track_row("Read", "bit", Status="to set", Address="{Link2}1@M5"))
    assert link_problem(rows[2:], None) == ""                        # a full address names its own link


# ---- final review fixes
def test_record_element_matches_by_source_and_clears_in_screen(tmp_path):       # C1, C2
    from addresses import record_element
    p = tmp_path / "x_addresses.csv"
    save_tracking(p, [track_row("Write", "bit", Row="5", Source="E10", **{"In screen": "M2000"}),
                      track_row("Read", "bit", Row="6", Source="E16", **{"In screen": "Y0.0"})])
    assert record_element(tmp_path / "x_table.xlsx", "E16", "State Graphic_005") is True   # table row 5 now
    rows = {r["Source"]: r for r in read_tracking(p)}
    assert rows["E16"]["Element"] == "State Graphic_005" and rows["E16"]["In screen"] == ""
    assert rows["E10"]["Element"] == "" and rows["E10"]["In screen"] == "M2000"
    assert resolve(list(rows.values()), {})[1]["Status"] == "to set"                  # the rebuild typed the table's


def test_table_row_is_found_by_source():                                           # C2
    from set_addresses import table_row_for
    table = [{"Source": "E09 btn-start", "X": "27"}, {"Source": "E16 lamp-running", "X": "286"}]
    assert table_row_for(table, track_row("Read", "bit", Row="3", Source="E16 lamp-running"))["X"] == "286"
    assert table_row_for(table, track_row("Read", "bit", Source="E99")) is None


def test_update_table_by_source(tmp_path):                                         # C2
    t = tmp_path / "x_table.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Screen"
    ws.append(["Type", "Write Address", "Read Address", "Source"])
    ws.append(["Momentary", "$1000.1", "", "E10"])                  # the user deleted the START row above it
    wb.save(t)
    update_table(t, [track_row("Write", "bit", Row="2", Source="E09", Address="M1"),
                     track_row("Write", "bit", Row="3", Source="E10", Address="M2")])
    assert [c.value for c in load_workbook(t)["Screen"][2]][1] == "M2"


def test_found_element_change_clears_in_screen():                                  # I1
    from set_addresses import record_found
    r = track_row("Write", "bit", Element="Momentary_002", **{"In screen": "M2000"})
    record_found(r, "Momentary_002")
    assert r["In screen"] == "M2000"
    record_found(r, "Momentary_019")
    assert r["Element"] == "Momentary_019" and r["In screen"] == ""


def test_data_size_is_part_of_what_the_screen_must_have():                         # I2
    from addresses import screen_value
    v = vars_of(speed=("D100", "REAL"), amps=("D102", "INT"))
    disp = track_row("Read", "word", Type="Numeric Display", Variable="speed")
    r = resolve([dict(disp, **{"In screen": "D100"})], v)[0]
    assert screen_value(r, v) == "D100 (Double Word, Floating)" and r["Status"] == "to set"
    r = resolve([dict(disp, **{"In screen": "D100 (Double Word, Floating)"})], v)[0]
    assert r["Status"] == "set; Double Word, Floating"            # as the run that set it wrote it (minor 3)
    lamp = track_row("Read", "bit", Type="State Graphic", Variable="amps")      # no size for non-displays
    assert screen_value(dict(lamp, Address="M5"), v) == "M5"


def test_cleared_variable_goes_back_to_the_placeholder():                         # I3
    r = resolve([track_row("Write", "bit", Address="M5", From="d"), track_row("Write", "bit", Address="M7")], {})
    assert r[0]["Address"] == "" and target(r[0]) == "$1000.0" and r[0]["From"] == ""
    assert r[1]["Address"] == "M7"                                       # typed by hand: kept
    r = resolve([track_row("Write", "bit", Variable="d")], vars_of(d=("M5", "BOOL")))
    assert r[0]["From"] == "d"


def test_tracking_csv_saved_by_excel(tmp_path):                                    # I4
    p = tmp_path / "x_addresses.csv"
    p.write_bytes(";".join(COLS).encode("cp1252") + b"\n"
                  + ";".join(["3", "", "Momentary", "Temp\xe9rature".encode("latin-1").decode("latin-1"), "E09", "Write",
                              "bit", "$1000.0", "", "", "", "placeholder"]).encode("cp1252") + b"\n")
    rows = read_tracking(p)
    assert rows[0]["Uses"] == "Write" and rows[0]["What"] == "Température"


def test_placeholder_changed_by_excel_is_a_problem():                              # I4
    r = resolve([track_row("Write", "bit", Placeholder="$1,000.10")], {})[0]
    assert "Excel" in r["Status"]


def test_table_of_follows_stitch2table_names(tmp_path):                            # I5
    from set_addresses import table_of
    (tmp_path / "pump.xlsx").write_bytes(b"x")
    (tmp_path / "s_table.xlsx").write_bytes(b"x")
    assert table_of(tmp_path / "pump_addresses.csv") == tmp_path / "pump.xlsx"
    assert table_of(tmp_path / "s_addresses.csv") == tmp_path / "s_table.xlsx"
    from addresses import tracking_path
    assert tracking_path(tmp_path / "pump.xlsx") == tmp_path / "pump_addresses.csv"


# ---- deferred minors
def test_save_open_in_excel_mid_run_becomes_a_stop(monkeypatch):                 # minor 1
    import set_addresses
    from build_screen import Stop

    def locked(*_a, **_k):
        raise SystemExit("x_addresses.csv is open in Excel: close it and run again")
    monkeypatch.setattr(set_addresses, "save_tracking", locked)
    with pytest.raises(Stop, match="open in Excel"):
        set_addresses.save_or_stop(Path("x_addresses.csv"), [track_row("Write", "bit")])


def test_stop_keeps_its_reason_and_goes_back_to_code_when_the_save_fails(monkeypatch, capsys):   # minor 1
    import pictures
    import set_addresses
    from build_screen import Stop
    went = []
    monkeypatch.setattr(pictures, "back_to_code", lambda: went.append(1))

    def locked(*_a, **_k):
        raise SystemExit("x_addresses.csv is open in Excel: close it and run again")
    monkeypatch.setattr(set_addresses, "save_tracking", locked)
    a = type("A", (), {"track": Path("x_addresses.csv")})()
    with pytest.raises(SystemExit) as ex:
        set_addresses.stopped(a, [track_row("Write", "bit")], "row 3 START", Stop("Write Address shows ''"))
    out = capsys.readouterr().out
    assert ex.value.code == 1 and went == [1]
    assert "Write Address shows ''" in out and "open in Excel" in out


def test_hand_typed_full_address_keeps_the_link_case():                         # minor 2
    r = resolve([track_row("Write", "bit", Address="{EtherLink1_1}1@m2000")], {})[0]
    assert r["Address"] == "{EtherLink1_1}1@M2000" and r["Status"] == "to set"


def test_station_or_link_before_an_input_is_still_an_input():                    # minor 2
    from addresses import address_kind
    for addr in ("2@X0.1", "{L}1@X0.1"):
        r = resolve([track_row("Write", "bit", Address=addr)], {})[0]
        assert "input" in r["Status"], addr
    assert address_kind("{L}1@D10") == "word" and address_kind("2@M5") == "bit"


def test_check_keeps_the_slider_data_type_reminder():                           # minor 3
    v = vars_of(sp=("D10", "REAL"), amps=("D12", "REAL"))
    sld = track_row("Write+Read", "word", Type="Slider", Variable="sp", **{"In screen": "D10"})
    r = resolve([sld], v)[0]
    assert r["Status"] == "set; check its data type by hand: Double Word, Floating (REAL)"
    disp = track_row("Read", "word", Type="Numeric Display", Variable="amps",
                     **{"In screen": "D12 (Double Word, Floating)"})
    assert resolve([disp], v)[0]["Status"] == "set; Double Word, Floating"


class _Combo:
    def __init__(self, items):
        self.items, self.picked = items, None

    def item_texts(self):
        return self.items

    def select(self, t):
        self.picked = t

    def selected_text(self):
        return self.picked


def test_detail_dialog_with_too_few_lists_is_cancelled_untouched():             # minor 4
    from build_screen import Stop
    from set_addresses import fill_detail
    pressed, combo = [], _Combo(["Word", "Double Word"])
    with pytest.raises(Stop, match="1 list"):
        fill_detail([combo], ("Double Word", "Floating"), pressed.append)
    assert pressed == ["Cancel"] and combo.picked is None


def test_detail_dialog_without_the_button_stops_not_crashes():                  # minor 4
    from build_screen import Stop
    from set_addresses import press_button
    d = type("D", (), {"descendants": lambda self, **k: []})()
    with pytest.raises(Stop, match="no 'OK' button"):
        press_button(d, "OK")


def test_box_outside_the_view_is_not_clicked(monkeypatch):                      # minor 5
    import draw_buttons
    import set_addresses
    clicks = []
    monkeypatch.setattr(draw_buttons, "select_at", lambda *xy: clicks.append(xy))
    monkeypatch.setattr(draw_buttons, "deselect", lambda *a, **k: clicks.append("deselect"))
    trow = {"Type": "Momentary", "X": "1200", "Y": "40", "Width": "80", "Height": "40"}
    with pytest.raises(set_addresses.NotThere, match="outside"):
        set_addresses.select_row(object(), track_row("Write", "bit"), trow, 100)
    assert clicks == []


def test_problem_rows_are_not_counted_as_placeholders():                         # minor 6
    from set_addresses import summary
    rows = [track_row("Write", "bit", Status="to set", Source="a"),
            track_row("Write", "bit", Status="zz is not in the variables files", Variable="zz", Source="b")]
    assert summary(rows) == "1 to set, 0 unchanged, 1 problems, 1 left on placeholder"


def test_problem_rows_leave_the_table_alone(tmp_path):                           # minor 6
    t = tmp_path / "x_table.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Screen"
    ws.append(["Type", "Write Address", "Read Address", "Source"])
    ws.append(["Momentary", "M7", "", "E09"])
    ws.append(["Momentary", "$1000.1", "", "E10"])
    wb.save(t)
    update_table(t, [track_row("Write", "bit", Source="E09", Variable="zz", Status="zz is not in the variables files"),
                     track_row("Write", "bit", Source="E10", Address="M2", Status="to set")])
    got = [[c.value for c in row][1] for row in load_workbook(t)["Screen"].iter_rows(min_row=2)]
    assert got == ["M7", "M2"]
