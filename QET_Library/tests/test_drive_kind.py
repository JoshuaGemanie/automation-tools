"""Drive specs: category drive, the 40_drives folder, catalogue bridges and `qetlib drive`."""
import pytest

from qetlibrary import cli, draw, install, spec
from tests.conftest import GOOD
from tests.test_cli import make_config

DRIVE = GOOD.replace("brand: Siemens", "brand: INVT").replace("key: plc_test", "key: drive_test") + \
    "category: drive\nlayout: box\n" \
    "catalogue: {default_function: Variable speed drive, letter_code: T, bridges: PE.1-PE.2}\n"


def write(tmp_path, text, name="a.yaml"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_drive_element_path(tmp_path):
    s = spec.load(write(tmp_path, DRIVE))
    assert install.category_dir(s) == "40_drives"
    row = install.catalogue_row(s)
    assert row["path"] == "user/10_qet_auto/40_drives/invt/drive_test.elmt"
    assert (row["letter_code"], row["default_function"], row["bridges"]) == ("T", "Variable speed drive", "PE.1-PE.2")
    assert install.catalogue_row(spec.load(write(tmp_path, GOOD, "p.yaml")))["bridges"] == ""


def test_drive_folder_names(tmp_path):
    s = spec.load(write(tmp_path, DRIVE))
    install.write_element(draw.build(s), s, str(tmp_path))
    assert '<name lang="en">Drives</name>' in \
        (tmp_path / "10_qet_auto" / "40_drives" / "qet_directory").read_text(encoding="utf-8")


def test_bad_catalogue_key_still_rejected(tmp_path):
    with pytest.raises(spec.SpecError, match="catalogue"):
        spec.load(write(tmp_path, GOOD + "catalogue: {colour: red}\n"))


def test_cli_drive_all_globs_drive(tmp_path, monkeypatch, capsys):
    root = tmp_path / "root"
    (root / "specs" / "drive" / "invt").mkdir(parents=True)
    (root / "specs" / "plc" / "siemens").mkdir(parents=True)
    write(root / "specs" / "drive" / "invt", DRIVE, "drive_test.yaml")
    write(root / "specs" / "plc" / "siemens", GOOD, "plc_test.yaml")
    monkeypatch.setattr(cli, "ROOT", str(root))
    rc = cli.main(["drive", "all", "--dry-run", "--config", make_config(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "ok drive_test" in out and "plc_test" not in out
