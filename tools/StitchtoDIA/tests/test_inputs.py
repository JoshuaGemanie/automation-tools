import argparse

import pytest

from s2s.inputs import collect_screens, parse_wh


def test_zip_root_html_named_after_zip(pump_zip, tmp_path):
    s = collect_screens(pump_zip, tmp_path)
    assert [x.name for x in s] == ["stitch_pump_panel_hmi_dashboard"]
    assert s[0].html.name == "code.html" and s[0].html.exists()


def test_folder_of_screens_one_per_subfolder(tmp_path):
    for n in ("alpha", "beta"):
        (tmp_path / "in" / n).mkdir(parents=True)
        (tmp_path / "in" / n / "code.html").write_text("<html></html>")
    assert [x.name for x in collect_screens(tmp_path / "in", tmp_path / "w")] == ["alpha", "beta"]


def test_duplicate_names_get_suffix(tmp_path):
    for p in ("a/x", "b/x"):
        (tmp_path / "in" / p).mkdir(parents=True)
        (tmp_path / "in" / p / "code.html").write_text("<html></html>")
    assert [x.name for x in collect_screens(tmp_path / "in", tmp_path / "w")] == ["x", "x_2"]


def test_single_html_file(tmp_path):
    f = tmp_path / "panel.html"
    f.write_text("<html></html>")
    assert collect_screens(f, tmp_path / "w")[0].name == "panel"


def test_ignores_macosx_and_errors_when_empty(tmp_path):
    (tmp_path / "in" / "__MACOSX").mkdir(parents=True)
    (tmp_path / "in" / "__MACOSX" / "code.html").write_text("")
    with pytest.raises(SystemExit):
        collect_screens(tmp_path / "in", tmp_path / "w")


def test_parse_wh():
    assert parse_wh("1024x600") == (1024, 600) and parse_wh(" 800X480 ") == (800, 480)
    with pytest.raises(argparse.ArgumentTypeError):
        parse_wh("1024")


def test_generated_suffix_never_collides(tmp_path):
    for p in ("a/dash", "b/dash", "dash_2"):
        (tmp_path / "in" / p).mkdir(parents=True)
        (tmp_path / "in" / p / "code.html").write_text("<html></html>")
    names = [x.name for x in collect_screens(tmp_path / "in", tmp_path / "w")]
    assert len({n.lower() for n in names}) == 3


def test_case_only_names_do_not_collide(tmp_path):
    for p in ("Pump Status", "pump_status"):
        (tmp_path / "in" / p).mkdir(parents=True)
        (tmp_path / "in" / p / "code.html").write_text("<html></html>")
    names = [x.name for x in collect_screens(tmp_path / "in", tmp_path / "w")]
    assert len({n.lower() for n in names}) == 2
