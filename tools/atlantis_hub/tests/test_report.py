import json

from atlantis_hub.report import write


def test_report_table(tmp_path):
    j = tmp_path / "sweep.jsonl"
    rows = [{"header": True, "origin": [163, 68], "started": "2026-12-08T01:00:00"},
            {"screen": 1, "screen_name": "Home", "element": 3, "kind": "lamp", "tag": "hmi_xA", "address": "M220",
             "result": "pass", "detail": "changed 0.62", "shot": None},
            {"screen": 1, "screen_name": "Home", "element": 4, "kind": "lamp", "tag": "hmi_xB", "address": "M221",
             "result": "fail", "detail": "changed 0.00", "shot": "shots/s1_e4.png"},
            {"screen": 2, "screen_name": "BM Infeed", "element": 9, "kind": "button", "tag": "hmi_xC", "address": "M222",
             "result": "skip", "detail": "X needs a force in DIADesigner", "shot": None}]
    j.write_text("\n".join(json.dumps(r) for r in rows))
    out = tmp_path / "r.md"
    write(j, out, {"title": "Overnight", "intro": "Hello."})
    s = out.read_text(encoding="utf-8")
    assert s.startswith("# Overnight")
    assert "| 1 Home | 1 | 1 | 0 |" in s          # per screen: pass, fail, skip
    assert "| 2 BM Infeed | 0 | 0 | 1 |" in s
    assert "![s1_e4](shots/s1_e4.png)" in s and "hmi_xB" in s
    assert "**Total: 1 pass, 1 fail, 1 skip**" in s


def test_report_latest_result_wins(tmp_path):
    j = tmp_path / "sweep.jsonl"
    rows = [{"header": True},
            {"screen": 5, "screen_name": "Simulator", "element": 3, "kind": "lamp", "tag": "a", "address": "M1",
             "result": "skip", "detail": "no link to screen 5 from screen 4", "shot": None},
            {"finished": "x"}, {"header": True},
            {"screen": 5, "screen_name": "Simulator", "element": 3, "kind": "lamp", "tag": "a", "address": "M1",
             "result": "pass", "detail": "changed 1.00", "shot": None}]
    j.write_text("\n".join(json.dumps(r) for r in rows))
    out = tmp_path / "r.md"
    write(j, out, {})
    s = out.read_text(encoding="utf-8")
    assert "**Total: 1 pass, 0 fail, 0 skip**" in s and "| 5 Simulator | 1 | 0 | 0 |" in s
