"""render.py: find pages, copy renders over (also when screen.png is open), one overview sheet. No Edge needed."""
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
import render  # noqa: E402


def page(folder, name="code.html"):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text("<html></html>", encoding="utf-8")
    return folder / name


def test_find_pages_from_folders_and_files_in_order(tmp_path):
    a = page(tmp_path / "home")
    b = page(tmp_path / "manual" / "conveyor")
    c = page(tmp_path / "manual" / "4station")
    page(tmp_path / "home", "code_before_v4.html")            # backups are not pages
    got = render.find_pages([tmp_path / "home", tmp_path / "manual"])
    assert got == [a, c, b]
    assert render.find_pages([b]) == [b]


def test_find_pages_rejects_a_missing_path(tmp_path):
    with pytest.raises(SystemExit, match="nothing"):
        render.find_pages([tmp_path / "nope"])


def test_place_copies_to_screen_png(tmp_path):
    src = tmp_path / "r.png"
    Image.new("RGB", (4, 4)).save(src)
    out = render.place(src, tmp_path / "pg")
    assert out == tmp_path / "pg" / "screen.png" and out.exists()


def test_place_writes_screen_new_png_when_screen_png_is_open(tmp_path):
    src = tmp_path / "r.png"
    Image.new("RGB", (4, 4)).save(src)
    calls = []

    def copy(a, b):
        calls.append(Path(b).name)
        if Path(b).name == "screen.png":
            raise PermissionError("locked")
        Path(b).write_bytes(Path(a).read_bytes())

    out = render.place(src, tmp_path / "pg", copy=copy)
    assert out.name == "screen_new.png" and calls == ["screen.png", "screen_new.png"]


def test_edge_command_has_the_settings_that_load_the_fonts(tmp_path):
    cmd = render.edge_command(tmp_path / "code.html", tmp_path / "out.png", tmp_path / "profile")
    assert "--headless=new" in cmd and "--window-size=1024,600" in cmd
    assert "--virtual-time-budget=8000" in cmd and "--hide-scrollbars" in cmd
    assert any(c.startswith("--user-data-dir=") for c in cmd)      # own profile: renders can run side by side
    assert cmd[-1].startswith("file:///")


def test_sheet_puts_every_page_on_one_labelled_image(tmp_path):
    shots = []
    for i, col in enumerate(["red", "green", "blue"]):
        p = tmp_path / f"s{i}.png"
        Image.new("RGB", (1024, 600), col).save(p)
        shots.append((f"page {i}", p))
    out = render.sheet(shots, tmp_path / "sheet.png", cols=2)
    img = Image.open(out)
    assert img.size[0] == 2 * render.THUMB[0] + 3 * render.GAP
    assert img.size[1] >= 2 * render.THUMB[1]
