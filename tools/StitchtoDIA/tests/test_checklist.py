import openpyxl

from s2s.checklist import write_checklist
from s2s.elements import Element, TextRun

E = lambda i, kind, order, **kw: Element(i, kind, "button", kw.get("html_id", ""), kw.get("text", ""), (0, 0, 1, 1), (10, 20, 30, 40),
                                         order=order)


def _build(tmp_path):
    els = [E("E01", "panel", 5), E("E02", "button", 20, html_id="btn-go", text="GO")]
    rows = [dict(id="E01", kind="panel", x=0, y=0, w=300, h=100, hit_x=0, hit_y=0, hit_w=300, hit_h=100, states="normal",
                 files="E01_panel.svg", generated_pressed="", qt5_mismatch="0.10", problems=""),
            dict(id="E02", kind="button", x=40, y=50, w=100, h=44, hit_x=44, hit_y=52, hit_w=92, hit_h=40, states="normal|pressed",
                 files="E02_btn-go_button.svg|E02_btn-go_button_pressed.svg", generated_pressed="yes", qt5_mismatch="0.30", problems="")]
    texts = [TextRun("TITLE", "Chivo", 20.0, "700", "#ffffff", "left", (12, 12, 80, 24), order=10),
             TextRun("48.6 Hz", "Chivo", 30.0, "700", "#00e5ff", "left", (200, 60, 90, 36), order=30)]
    p = tmp_path / "c.xlsx"
    write_checklist(p, "demo", els, rows, texts)
    return openpyxl.load_workbook(p)


def test_rows_in_stitch_order_with_columns(tmp_path):
    ws = _build(tmp_path)["Checklist"]
    header = [c.value for c in ws[4]]
    assert header[:7] == ["Done", "ID", "Element name", "DIAScreen object", "DIAScreen settings", "SVG files", "SVG states"]
    assert {"X", "Y", "W", "H", "Touch box", "Notes"} <= set(header)
    body = [[c.value for c in r] for r in ws.iter_rows(min_row=5)]
    assert [r[1] for r in body] == ["E01", "T01", "E02", "T02"]          # document order: panel, title, button, value
    assert all(r[0] == "☐" for r in body)
    button = body[2]
    assert button[3] == "Button" and "E02_btn-go_button.svg" in button[5] and "E02_btn-go_button_pressed.svg" in button[5]
    assert "pressed (generated)" in button[6]
    assert button[header.index("X"):header.index("H") + 1] == [40, 50, 100, 44]
    assert button[header.index("Touch box")] == "44,52 92x40"
    assert body[3][3] == "Data Display > Numeric Display" and body[3][5] == "(none: native object)"


def test_checkbox_dropdown_progress_and_summary(tmp_path):
    wb = _build(tmp_path)
    ws = wb["Checklist"]
    dv = ws.data_validations.dataValidation
    assert dv and "☑" in dv[0].formula1 and "A5:A8" in str(dv[0].sqref)
    assert "COUNTIF" in str(ws["B2"].value)
    assert ws.freeze_panes == "D5" and ws.auto_filter.ref.startswith("A4:")
    assert ws.conditional_formatting
    notes = wb["Notes"]
    text = " ".join(str(c.value) for r in notes.iter_rows() for c in r if c.value)
    assert "Button" in text and "State Graphic" in text and "Momentary" in text


def test_names_are_readable(tmp_path):
    els = [E("E01", "panel", 1, text="PT-101 SUCTION HEAD LIMIT > 1.8 BAR 3.20 BAR 46.4 PSI FT-101 NET FLOW RATE VELOCITY NOMINAL"),
           Element("E02", "lamp", "span", "", "", (0, 0, 1, 1), (100, 100, 20, 20), order=2),
           Element("E03", "icon", "span", "", "", (0, 0, 1, 1), (500, 300, 20, 20), order=3)]
    rows = [dict(id=e.id, kind=e.kind, x=0, y=0, w=20, h=20, hit_x=0, hit_y=0, hit_w=20, hit_h=20, states="normal",
                 files=f"{e.id}.svg", generated_pressed="", qt5_mismatch="0", problems="", text=e.text) for e in els]
    texts = [TextRun("PUMP A", "Chivo", 12.0, "400", "#fff", "left", (125, 100, 40, 14), order=2.5),
             TextRun("SETTINGS", "Chivo", 12.0, "400", "#fff", "left", (480, 300, 30, 14), order=3.5)]
    p = tmp_path / "n.xlsx"
    write_checklist(p, "demo", els, rows, texts)
    body = {r[1].value: r[2].value for r in openpyxl.load_workbook(p)["Checklist"].iter_rows(min_row=5)}
    assert len(body["E01"]) <= 52 and body["E01"].startswith("PT-101 SUCTION")
    assert "PUMP A" in body["E02"] and body["E02"].lower().startswith("lamp")
    assert "SETTINGS" in body["E03"] and body["E03"].lower().startswith("icon")


def test_slider_and_diagram_names(tmp_path):
    els = [Element("E01", "slider", "input", "slider-101a", "52.4", (0, 0, 1, 1), (20, 300, 390, 20), order=1),
           Element("E02", "icon", "svg", "", "", (0, 0, 1, 1), (430, 200, 165, 200), order=2),
           Element("E03", "slider", "input", "", "70", (0, 0, 1, 1), (20, 340, 390, 20), order=3)]
    rows = [dict(id=e.id, kind=e.kind, x=0, y=0, w=20, h=20, hit_x=0, hit_y=0, hit_w=20, hit_h=20, states="normal",
                 files=f"{e.id}.svg", generated_pressed="", qt5_mismatch="0", problems="", text=e.text) for e in els]
    p = tmp_path / "s.xlsx"
    write_checklist(p, "demo", els, rows, [])
    body = {r[1].value: r[2].value for r in openpyxl.load_workbook(p)["Checklist"].iter_rows(min_row=5)}
    assert body["E01"] == "slider-101a" and body["E03"] == "Slider"
    assert body["E02"].startswith("Diagram")
