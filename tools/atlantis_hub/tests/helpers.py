"""Shared test inputs: the real test project (skipped when absent) and small in-memory sources."""
from pathlib import Path

import pytest

from atlantis_hub import paths

XML = r"C:\Users\DELL\Documents\DIATag_Test\DIATAG_Test\DiaTag\62cb15f9-2085-4fec-b7a7-19df7c3107b9.xml"
DPA = r"C:\Users\DELL\Documents\DIATag_Test\NewHMI2_Test.dpa"
CSV_FOLDER = r"C:\Users\DELL\Documents\DIATag_Test"
FIXTURE_DPA = Path(paths.DIASCREEN_AUTO) / "tests" / "fixtures" / "elementlist.dpa"
needs_files = pytest.mark.skipif(not Path(XML).exists() or not Path(DPA).exists(),
                                 reason="DIATag test project not on this PC")


def node(name, typ, addr, comment=""):
    c = f"<Comment>{comment}</Comment>" if comment else ""
    return f'<Node name="{name}" type="T_{typ}" access="ReadWrite" directaddress="{addr}">{c}</Node>'


def make_dia_project(root: Path, tables: dict[str, list[str]]) -> Path:
    """A DIADesigner project folder with only DiaTag\<id>.xml and a .diade."""
    d = root / "Proj"
    (d / "DiaTag").mkdir(parents=True)
    body = "".join(f'<Node name="{t}" nodeflags="NonAccessibleName">{"".join(rows)}</Node>' for t, rows in tables.items())
    (d / "DiaTag" / "93c1aa0a-0000.xml").write_text(
        '<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n<Symbolconfiguration><Header>'
        '<ProjectInfo name="Proj" devicename="Controller_1" /></Header><TypeList /><NodeList>'
        f'<Node name="Controller_1" nodeflags="NonAccessibleName">{body}</Node></NodeList></Symbolconfiguration>',
        encoding="utf-8-sig")
    (d / "DiaTag" / "DeviceList.xml").write_text('<?xml version="1.0"?><DeviceList><ProjectInfo /></DeviceList>')
    (d / "Proj.diade").write_bytes(b"IOQ01w4mqc")
    return d
