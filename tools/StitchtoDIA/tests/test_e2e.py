import re
import shutil

import stitch2svg
from s2s.vectorise import audit


def test_pump_end_to_end(pump_zip, tmp_path, capsys):
    assert stitch2svg.main([str(pump_zip), "-o", str(tmp_path)]) == 0
    svg = (tmp_path / "stitch_pump_panel_hmi_dashboard.svg").read_text(encoding="utf-8")
    assert audit(svg) == [] and 'width="1024"' in svg[:600]
    for f in ("reference", "qt5", "compare"):
        assert (tmp_path / "check" / f"stitch_pump_panel_hmi_dashboard_{f}.png").exists()
    out = capsys.readouterr().out
    pct = float(re.search(r"qt5 mismatch ([\d.]+)%", out).group(1))
    assert pct <= 3.0


def test_nexus_end_to_end(nexus_dir, tmp_path):
    assert stitch2svg.main([str(nexus_dir), "-o", str(tmp_path)]) == 0
    svg = (tmp_path / "stitch_modern_industrial_automation_interface.svg").read_text(encoding="utf-8")
    assert audit(svg) == []


def test_one_bad_screen_does_not_stop_others(pump_zip, tmp_path, monkeypatch, capsys):
    src = tmp_path / "in"
    (src / "good").mkdir(parents=True)
    (src / "bad").mkdir(parents=True)
    import zipfile
    with zipfile.ZipFile(pump_zip) as z:
        z.extract("code.html", src / "good")
    (src / "bad" / "code.html").write_text("<html></html>")
    real = stitch2svg.open_screen

    def boom(browser, screen, *a, **k):
        if screen.name == "bad":
            raise RuntimeError("simulated render failure")
        return real(browser, screen, *a, **k)
    monkeypatch.setattr(stitch2svg, "open_screen", boom)
    assert stitch2svg.main([str(src), "-o", str(tmp_path / "out"), "--no-elements"]) == 1
    assert (tmp_path / "out" / "good.svg").exists()
    assert "bad" in capsys.readouterr().out


def test_pump_elements_end_to_end(pump_zip, tmp_path, capsys):
    import csv
    assert stitch2svg.main([str(pump_zip), "-o", str(tmp_path)]) == 0
    d = tmp_path / "stitch_pump_panel_hmi_dashboard"
    with open(d / "elements.csv", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    buttons = [r for r in rows if r["kind"] == "button"]
    assert len(buttons) >= 26 and sum(r["generated_pressed"] == "no" for r in buttons) >= 15
    assert {"id", "kind", "html_id", "text", "x", "y", "w", "h", "hit_x", "hit_y", "hit_w", "hit_h",
            "states", "files", "generated_pressed", "qt5_mismatch"} <= set(rows[0])
    for r in rows:      # the touch box sits inside the (glow-inclusive) picture box
        assert int(r["x"]) <= int(r["hit_x"]) and int(r["hit_x"]) + int(r["hit_w"]) <= int(r["x"]) + int(r["w"])
    for r in buttons[:5]:
        assert len(r["files"].split("|")) == 2
        for f in r["files"].split("|"):
            svg = (d / "elements" / f).read_text(encoding="utf-8")
            assert audit(svg) == [] and f'width="{r["w"]}"' in svg[:600]
    assert (d / "text.csv").exists() and (d / "check" / "elements_map.png").exists()
    assert any((d / "check").glob("E*_states.png"))
    out = capsys.readouterr().out
    assert re.search(r"\d+ elements, \d+ pieces", out)


def test_no_elements_flag_skips(pump_zip, tmp_path):
    assert stitch2svg.main([str(pump_zip), "-o", str(tmp_path), "--no-elements"]) == 0
    assert not (tmp_path / "stitch_pump_panel_hmi_dashboard").exists()


def test_console_survives_non_cp1252_text(monkeypatch):
    import io
    import sys
    buf = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(buf, encoding="cp1252", errors="strict"))
    stitch2svg._configure_stdout()
    print("DP ΔP 5.40 BAR")            # must not raise
    sys.stdout.flush()
    assert b"?P 5.40 BAR" in buf.getvalue()


def test_one_bad_element_keeps_csv(pump_zip, tmp_path, monkeypatch):
    import csv
    real = stitch2svg.export_element

    def boom(browser, page, el, *a, **k):
        if el.id == "E02":
            raise RuntimeError("simulated piece failure")
        return real(browser, page, el, *a, **k)
    monkeypatch.setattr(stitch2svg, "export_element", boom)
    assert stitch2svg.main([str(pump_zip), "-o", str(tmp_path), "--exclude", "button", "--exclude", ".rounded"]) == 0
    d = tmp_path / "stitch_pump_panel_hmi_dashboard"
    with open(d / "elements.csv", encoding="utf-8-sig", newline="") as fh:
        rows = {r["id"]: r for r in csv.DictReader(fh)}
    assert "export failed" in rows["E02"]["problems"] and len(rows) > 2


def test_pump_checklist_xlsx(pump_zip, tmp_path):
    import openpyxl
    assert stitch2svg.main([str(pump_zip), "-o", str(tmp_path)]) == 0
    d = tmp_path / "stitch_pump_panel_hmi_dashboard"
    ws = openpyxl.load_workbook(d / "stitch_pump_panel_hmi_dashboard_checklist.xlsx")["Checklist"]
    rows = [[c.value for c in r] for r in ws.iter_rows(min_row=5)]
    ids = [r[1] for r in rows]
    n_el = sum(i.startswith("E") for i in ids)
    n_tx = sum(i.startswith("T") for i in ids)
    assert n_el >= 80 and n_tx >= 40
    assert ids.index("E01") < ids.index("T01")                       # title bar panel before its first label
    buttons = [r for r in rows if r[3] == "Button"]
    assert len(buttons) >= 26 and all("State 1 picture" in r[4] for r in buttons)
    assert {r[3] for r in rows} >= {"Button", "Indicator > Simple Indicator", "Graphic > State Graphic",
                                    "Data Display > Numeric Display", "Drawing > Text"}
    start = next(r for r in rows if "btn-start" in str(r[2]) or "START" in str(r[2]))
    assert start[5].count(".svg") == 2
