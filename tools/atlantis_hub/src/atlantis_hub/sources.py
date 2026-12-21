"""One reader per source. Each returns plain data; nothing here writes anywhere."""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path

from delta_mcp import diaproject
from delta_mcp import project as dproject
from delta_mcp.csvtable import Var, read_table
from delta_mcp.plc import Plc, PlcConfig, PlcError

from . import paths  # noqa: F401  (puts DIAScreenAuto on sys.path)
from dpa_cli import Project, el_type, key  # noqa: E402
from dpa_file import Dpa  # noqa: E402

SIM_HOST, SIM_PORT = "127.0.0.1", 10002

RAW = re.compile(r"\r\n(\w+)=\{([^}\r\n]+)\}(\d+)@([^\r\n]+)(?=\r\n)")
NAMED = re.compile(r"\r\n(\w+)=DIA_TAG@\{([^}\r\n]+)\}(\d+)\.([^.\r\n]+)\.([^\r\n]+)(?=\r\n)")


@dataclass
class HmiRef:
    screen: int
    screen_name: str
    element: int
    kind: str
    key: str
    by: str          # "address" or "name"
    ref: str         # "M220" or "hmi_xCV01_Jog"
    link: str
    station: str
    x: int
    y: int
    w: int
    h: int


@dataclass
class QetRow:
    address: str
    device: str
    function: str


def read_project(path) -> tuple[list[diaproject.ProjectTag], str | None]:
    """Tags of a DIADesigner project (folder, .diade or tag XML) and a note when the tag file is stale."""
    xml, diade = diaproject.find_tag_file(path)
    note = None
    if diade is not None and diade.stat().st_mtime - xml.stat().st_mtime > diaproject.STALE_SECONDS:
        note = (f"The tag file {xml.name} is older than the last project save: tags added since then may be "
                "missing. Compile the project in DIADesigner to refresh it.")
    return diaproject.read_tags(xml), note


def read_csvs(folder) -> list[Var]:
    """Variables of the global CSV tables (INPUTS*, OUTPUTS*, IO_*, GVL_*) of an import folder."""
    out: list[Var] = []
    for f in dproject.scan(folder).global_tables:
        out.extend(read_table(f)[0])
    return out


def _int(v) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def read_hmi(dpa_path) -> list[HmiRef]:
    """Every PLC reference of every element on every screen of a DIAScreen .dpa."""
    p = Project(Dpa.load(str(dpa_path)))
    t = p.d.text
    out: list[HmiRef] = []
    for s in p.screens:
        for es, ee in s["elements"]:
            b = t[es:ee]
            common = dict(screen=s["id"], screen_name=s["name"], element=_int(key(b, "nPartsID")), kind=el_type(b),
                          x=_int(key(b, "X")), y=_int(key(b, "Y")), w=_int(key(b, "Width")), h=_int(key(b, "Height")))
            for m in RAW.finditer(b):
                out.append(HmiRef(key=m.group(1), by="address", ref=m.group(4).strip().upper(), link=m.group(2),
                                  station=m.group(3), **common))
            for m in NAMED.finditer(b):
                out.append(HmiRef(key=m.group(1), by="name", ref=m.group(5).strip(), link=m.group(2),
                                  station=m.group(3), **common))
    return out


def read_qet_io(csv_path) -> list[QetRow]:
    """An I/O list exported from the drawings: columns found by header (address, device/tag, function/description)."""
    text = Path(csv_path).read_text(encoding="utf-8-sig", errors="replace")
    dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=";,\t")
    rows = list(csv.reader(io.StringIO(text), dialect))
    head = [h.strip().lower() for h in rows[0]]

    def col(pat):
        return next((i for i, h in enumerate(head) if re.search(pat, h)), None)

    ia, idev, ifn = col(r"addr"), col(r"dev|tag"), col(r"func|desc")
    if ia is None:
        raise ValueError(f"{csv_path}: no address column in header {rows[0]}")
    out = []
    for r in rows[1:]:
        if len(r) <= ia or not r[ia].strip():
            continue
        def _get_col(idx):
            return r[idx].strip() if idx is not None and idx < len(r) else ""
        out.append(QetRow(r[ia].strip().upper(), _get_col(idev), _get_col(ifn)))
    return out


def read_live(items: list[tuple[str, str | None]], host: str = SIM_HOST, port: int = SIM_PORT) -> dict | None:
    """Values from the simulator (read only), keyed by the address text given. None when it can't be reached."""
    plc = Plc(PlcConfig(host=host, port=port, unit=1, timeout=1, write_allow=[], name="sim"))
    try:
        res = plc.read(items)
    except Exception:   # refused, hung (pymodbus ModbusIOException), dropped mid-read: no live values
        return None
    return {text: r.get("value") for (text, _), r in zip(items, res)}
