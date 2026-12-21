import json
import os

from qetlibrary import cli
from tests.test_install import HEADER

SPEC = "specs/plc/siemens/s7_1214c_acdcrly.yaml"


def make_config(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"user_collection": str(tmp_path / "uc")}), encoding="utf-8")
    (tmp_path / "library").mkdir()
    (tmp_path / "library" / "catalogue.csv").write_text(HEADER, encoding="utf-8")
    return str(cfg)


def test_missing_config_message(tmp_path, capsys):
    rc = cli.main(["plc", "--config", str(tmp_path / "nope.json"), "x.yaml"])
    assert rc == 1 and "config not found" in capsys.readouterr().out


def test_real_spec_dry_run_clean(tmp_path, capsys):
    cfg = make_config(tmp_path)
    rc = cli.main(["plc", "--config", cfg, "--dry-run", SPEC])
    out = capsys.readouterr().out
    assert rc == 0 and "WARN" not in out and "FAIL" not in out
    assert not (tmp_path / "uc").exists()
    assert (tmp_path / "library" / "catalogue.csv").read_text(encoding="utf-8") == HEADER


def test_real_spec_installs(tmp_path, capsys):
    cfg = make_config(tmp_path)
    rc = cli.main(["plc", "--config", cfg, SPEC])
    out = capsys.readouterr().out
    assert rc == 0, out
    elmt = tmp_path / "uc" / "10_qet_auto" / "30_plc" / "siemens" / "plc_s7_1214c_acdcrly.elmt"
    assert elmt.exists() and "wrote " in out and "catalogue: plc_s7_1214c_acdcrly" in out
    text = (tmp_path / "library" / "catalogue.csv").read_text(encoding="utf-8")
    line = [ln for ln in text.splitlines() if ln.startswith("plc_s7_1214c_acdcrly,")][0]
    assert line.startswith("plc_s7_1214c_acdcrly,user/10_qet_auto/30_plc/siemens/plc_s7_1214c_acdcrly.elmt,A,")
    assert line.split(",")[3].count(";") == 35
    assert "preview " in out and os.path.exists(os.path.join(cli.ROOT, "output", "preview_plc_s7_1214c_acdcrly.svg"))


def test_bad_spec_reports_and_exits_1(tmp_path, capsys):
    cfg = make_config(tmp_path)
    bad = tmp_path / "bad.yaml"
    bad.write_text("brand: X\n", encoding="utf-8")
    rc = cli.main(["plc", "--config", cfg, str(bad)])
    assert rc == 1 and "missing field" in capsys.readouterr().out


def test_foreign_row_means_no_element_written(tmp_path, capsys):
    cfg = make_config(tmp_path)
    (tmp_path / "library" / "catalogue.csv").write_text(HEADER + "plc_s7_1214c_acdcrly,x.elmt,A,1,,PLC,,\n", encoding="utf-8")
    rc = cli.main(["plc", "--config", cfg, SPEC])
    out = capsys.readouterr().out
    assert rc == 1 and "FAIL plc_s7_1214c_acdcrly" in out and "Traceback" not in out
    assert not (tmp_path / "uc").exists()


def test_missing_catalogue_means_no_element_written(tmp_path, capsys):
    cfg = make_config(tmp_path)
    os.remove(tmp_path / "library" / "catalogue.csv")
    rc = cli.main(["plc", "--config", cfg, SPEC])
    out = capsys.readouterr().out
    assert rc == 1 and "FAIL" in out and "catalogue.csv" in out
    assert not (tmp_path / "uc").exists()


def test_dry_run_reports_preflight_problems(tmp_path, capsys):
    cfg = make_config(tmp_path)
    os.remove(tmp_path / "library" / "catalogue.csv")
    rc = cli.main(["plc", "--config", cfg, "--dry-run", SPEC])
    assert rc == 1 and "catalogue.csv" in capsys.readouterr().out


def test_yaml_error_in_all_does_not_abort(tmp_path, capsys, monkeypatch):
    cfg = make_config(tmp_path)
    specs = tmp_path / "specs" / "plc" / "x"
    specs.mkdir(parents=True)
    (specs / "a_bad.yaml").write_text("brand: [unclosed\n", encoding="utf-8")
    (specs / "b_good.yaml").write_text(open(os.path.join(cli.ROOT, SPEC), encoding="utf-8").read(), encoding="utf-8")
    monkeypatch.setattr(cli, "ROOT", str(tmp_path))
    rc = cli.main(["plc", "--config", cfg, "--dry-run", "all"])
    out = capsys.readouterr().out
    assert rc == 1 and "FAIL a_bad.yaml" in out and "ok plc_s7_1214c_acdcrly" in out


def test_bad_json_config_message(tmp_path, capsys):
    cfg = tmp_path / "config.json"
    cfg.write_text("{not json", encoding="utf-8")
    rc = cli.main(["plc", "--config", str(cfg), SPEC])
    assert rc == 1 and "config" in capsys.readouterr().out


def test_all_finds_specs(tmp_path, capsys):
    cfg = make_config(tmp_path)
    rc = cli.main(["plc", "--config", cfg, "--dry-run", "all"])
    assert rc == 0 and "plc_s7_1214c_acdcrly" in capsys.readouterr().out


ACDCRLY = "specs/plc/siemens/s7_1214c_acdcrly.yaml"


def test_acdcrly_spec_matches_wiring_diagram(tmp_path, capsys):
    from qetlibrary import spec as spec_mod
    s = spec_mod.load(os.path.join(cli.ROOT, ACDCRLY))
    assert s.order_no == "6ES7214-1BG40-0XB0" and s.unverified is False
    by_block = {b.id: [p.name for p in b.pins] for b in s.blocks}
    assert by_block["X10"] == ["L1", "N", "PE", "L+", "M"]
    assert by_block["X11"][0] == "1M" and len(by_block["X11"]) == 15
    assert by_block["X11_AI"] == ["2M", "AI0", "AI1"]
    assert by_block["X12"] == ["1L", "DQa.0", "DQa.1", "DQa.2", "DQa.3", "DQa.4",
                               "2L", "DQa.5", "DQa.6", "DQa.7", "DQb.0", "DQb.1"]
    cfg = make_config(tmp_path)
    rc = cli.main(["plc", "--config", cfg, "--dry-run", ACDCRLY])
    out = capsys.readouterr().out
    assert rc == 0 and "WARN" not in out and "ok plc_s7_1214c_acdcrly: 36 terminals" in out


def test_install_writes_profile(tmp_path, capsys):
    import yaml
    cfg = make_config(tmp_path)
    assert cli.main(["plc", "--config", cfg, SPEC]) == 0
    p = tmp_path / "library" / "plc_profiles" / "plc_s7_1214c_acdcrly.yaml"
    raw = p.read_bytes().decode("utf-8")
    assert raw.startswith("# Written by QET_Library") and "src: qetlib" in raw and "\r\n" not in raw
    assert yaml.safe_load(raw)["output_commons"]["2L"]["outputs"][-1] == "Q1.1"
    assert "profile: " in capsys.readouterr().out
    assert cli.main(["plc", "--config", cfg, SPEC]) == 0      # re-run replaces its own profile


def test_foreign_profile_refused(tmp_path, capsys):
    cfg = make_config(tmp_path)
    d = tmp_path / "library" / "plc_profiles"
    d.mkdir()
    (d / "plc_s7_1214c_acdcrly.yaml").write_text("symbols: [x]\n", encoding="utf-8")
    assert cli.main(["plc", "--config", cfg, SPEC]) == 1
    assert "not written by QET_Library" in capsys.readouterr().out and not (tmp_path / "uc").exists()


def test_dry_run_writes_no_profile(tmp_path, capsys):
    cfg = make_config(tmp_path)
    assert cli.main(["plc", "--config", cfg, "--dry-run", SPEC]) == 0
    assert not (tmp_path / "library" / "plc_profiles").exists()


def test_invalid_profile_means_nothing_written(tmp_path, capsys):
    cfg = make_config(tmp_path)
    bad = tmp_path / "bad.yaml"
    bad.write_text(open(os.path.join(cli.ROOT, SPEC), encoding="utf-8").read().replace("ethernet: PN", "ethernet: P9"),
                   encoding="utf-8")
    assert cli.main(["plc", "--config", cfg, str(bad)]) == 1
    assert "P9" in capsys.readouterr().out and not (tmp_path / "uc").exists()


def test_spec_without_profile_installs_element_only(tmp_path, capsys):
    cfg = make_config(tmp_path)
    text = open(os.path.join(cli.ROOT, SPEC), encoding="utf-8").read()
    plain = tmp_path / "plain.yaml"
    plain.write_text(text[:text.index("profile:")] + text[text.index("blocks:"):], encoding="utf-8")
    assert cli.main(["plc", "--config", cfg, str(plain)]) == 0, capsys.readouterr().out
    out = capsys.readouterr().out
    assert "wrote " in out and "profile: " not in out
    assert not (tmp_path / "library" / "plc_profiles").exists()
