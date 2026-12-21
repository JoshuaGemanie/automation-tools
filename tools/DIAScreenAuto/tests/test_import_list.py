"""import_pictures.py --list: exactly the listed files, in list order, found in the given folders."""
import pytest

from import_pictures import files_from_list


def test_list_order_kept_and_found_across_folders(tmp_path):
    el, top = tmp_path / "elements", tmp_path
    el.mkdir()
    for f in ("E09_a.svg", "E09_a_pressed.svg", "E35_dot.svg"):
        (el / f).write_text("<svg/>")
    (top / "screen.svg").write_text("<svg/>")
    lst = tmp_path / "x_pictures.txt"
    lst.write_text("E09_a_pressed.svg\nE09_a.svg\n\nscreen.svg\n", encoding="utf-8")
    got = files_from_list(lst, [el, top])
    assert [f.name for f in got] == ["E09_a_pressed.svg", "E09_a.svg", "screen.svg"]   # E35 not listed: left out


def test_list_file_not_found_stops_naming_it(tmp_path):
    lst = tmp_path / "x_pictures.txt"
    lst.write_text("nope.svg\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="nope.svg"):
        files_from_list(lst, [tmp_path])
