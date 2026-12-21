"""What a saved DIADesigner project exposes in plain text, compared with the import folder.

The program code is encrypted on disk (Controller_1.prog is an AES zip; .diade, .mt and
*.EXPORT files are encrypted too), so the POU bodies can't be read. But DIADesigner writes
the global tag tables (INPUTS, OUTPUTS, GVL_HMI, ...) with address, type and comment to
<project>/DiaTag/<guid>.xml (a "Symbolconfiguration"). Comparing that with the CSVs shows
which tags were never imported, were renamed, or differ.

The tag file is not rewritten on every save, so it can lag the project slightly.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import project
from .csvtable import read_table

STALE_SECONDS = 60


@dataclass
class ProjectTag:
    name: str
    table: str
    address: str
    type: str
    comment: str


def _norm_addr(a: str | None) -> str:
    return (a or "").strip().lstrip("%").upper()


def _fixed(a: str) -> str:
    """The tag file gives tags without a fixed address an internal W address (W5000, W5001.0); the AS has no
    W device. Treat those as no address."""
    return "" if a.startswith("W") else a


def _show(a: str) -> str:
    return a if _fixed(a) else f"none (internal {a})" if a else "none"


def _norm_type(t: str | None) -> str:
    t = (t or "").strip().upper()
    return t[2:] if t.startswith("T_") else t


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts).isoformat(timespec="seconds")


def find_tag_file(project_path: str | Path) -> tuple[Path, Path | None]:
    """(tag XML, .diade or None) from a project folder, a .diade file or the tag XML itself."""
    p = Path(project_path)
    if p.is_file() and p.suffix.lower() == ".xml":
        diades = sorted(p.parent.parent.glob("*.diade"))
        return p, (diades[0] if diades else None)
    if p.is_file() and p.suffix.lower() == ".diade":
        p = p.parent
    if not p.is_dir():
        raise FileNotFoundError(f"Not a DIADesigner project folder or .diade file: {project_path}")
    tagdir = p / "DiaTag"
    cands = [x for x in tagdir.glob("*.xml") if x.name.lower() != "devicelist.xml"] if tagdir.is_dir() else []
    if not cands:
        raise FileNotFoundError(f"No DiaTag\\<id>.xml tag file in {p}. Is this a DIADesigner project folder "
                                "(the one holding the .diade file)? Save the project once in DIADesigner.")
    diades = sorted(p.glob("*.diade"))
    return max(cands, key=lambda x: x.stat().st_mtime), (diades[0] if diades else None)


def read_tags(xml_path: str | Path) -> list[ProjectTag]:
    root = ET.parse(xml_path).getroot()
    nodes = root.find("NodeList")
    if root.tag != "Symbolconfiguration" or nodes is None:
        raise ValueError(f"{xml_path} is not a DIADesigner tag file (Symbolconfiguration)")
    out: list[ProjectTag] = []
    # NodeList > device (Controller_1) > tag table (INPUTS, GVL_HMI, ...) > tags
    for device in nodes.findall("Node"):
        for table in device.findall("Node"):
            for n in table.iter("Node"):
                if n.get("type") is None:
                    continue
                c = n.find("Comment")
                out.append(ProjectTag(n.get("name", ""), table.get("name", ""), _norm_addr(n.get("directaddress")),
                                      _norm_type(n.get("type")), (c.text or "").strip() if c is not None else ""))
    return out


def compare_tags(project_path: str | Path, folder: str | Path) -> dict:
    """Compare a saved project's global tags with the global CSVs (INPUTS*, OUTPUTS*, IO_*, GVL_*) of an import folder."""
    xml, diade = find_tag_file(project_path)
    ptags = {t.name.upper(): t for t in read_tags(xml)}

    prj = project.scan(folder)
    ctags: dict = {}
    for f in prj.global_tables:
        for v in read_table(f)[0]:
            ctags.setdefault(v.name.upper(), v)

    out: dict = {"tag_file": str(xml), "tag_file_written": _iso(xml.stat().st_mtime)}
    if diade is not None:
        out["project_saved"] = _iso(diade.stat().st_mtime)
        if diade.stat().st_mtime - xml.stat().st_mtime > STALE_SECONDS:
            out["note"] = ("The tag file is older than the last project save, so tags added since "
                           f"{out['tag_file_written']} may not be in it yet.")
    out["project_tables"] = sorted({t.table for t in ptags.values()})
    out["csv_tables"] = [f.name for f in prj.global_tables]

    only_csv = [k for k in ctags if k not in ptags]
    only_prj = [k for k in ptags if k not in ctags]

    # same address, different name: most likely a rename (e.g. a spare input given a real name)
    renamed = []
    by_addr = {ptags[k].address: k for k in only_prj if _fixed(ptags[k].address)}
    for k in list(only_csv):
        a = _norm_addr(ctags[k].address)
        if a and a in by_addr:
            pk = by_addr.pop(a)
            renamed.append({"csv_name": ctags[k].name, "project_name": ptags[pk].name, "address": a,
                            "csv_file": Path(ctags[k].file).name, "project_table": ptags[pk].table})
            only_csv.remove(k)
            only_prj.remove(pk)

    not_in_project, unaddressed = {}, []
    for k in only_csv:
        v = ctags[k]
        if not v.address:
            unaddressed.append(v.name)
            continue
        not_in_project.setdefault(Path(v.file).name, []).append(
            {"name": v.name, "address": _norm_addr(v.address), "type": v.type.upper()})

    not_in_csvs = [{"name": ptags[k].name, "table": ptags[k].table, "address": _show(ptags[k].address),
                    "type": ptags[k].type} for k in only_prj]

    addr_diff, type_diff, comment_diff = [], [], []
    for k in ctags.keys() & ptags.keys():
        v, t = ctags[k], ptags[k]
        f = Path(v.file).name
        if _norm_addr(v.address) != _fixed(t.address):
            addr_diff.append({"name": t.name, "project": _show(t.address), "csv": _show(_norm_addr(v.address)),
                              "csv_file": f})
        if v.type.strip().upper() != t.type:
            type_diff.append({"name": t.name, "project": t.type, "csv": v.type.strip().upper(), "csv_file": f})
        if v.comment.strip() != t.comment:
            comment_diff.append({"name": t.name, "project": t.comment, "csv": v.comment.strip(), "csv_file": f})

    out["summary"] = {
        "project_tags": len(ptags), "csv_global_tags": len(ctags),
        "matched": len(ctags.keys() & ptags.keys()),
        "not_in_project": sum(len(x) for x in not_in_project.values()),
        "not_in_csvs": len(not_in_csvs), "renamed": len(renamed),
        "address_differs": len(addr_diff), "type_differs": len(type_diff), "comment_differs": len(comment_diff),
    }
    out["not_in_project"] = not_in_project
    out["not_in_csvs"] = sorted(not_in_csvs, key=lambda x: (x["table"], x["name"].upper()))
    out["renamed"] = renamed
    out["address_differs"] = sorted(addr_diff, key=lambda x: x["name"].upper())
    out["type_differs"] = sorted(type_diff, key=lambda x: x["name"].upper())
    out["comment_differs"] = sorted(comment_diff, key=lambda x: x["name"].upper())
    if unaddressed:
        out["not_compared"] = {"reason": "CSV tags without an address; the tag file may list only addressed tags",
                               "names": sorted(unaddressed, key=str.upper)}
    return out
