"""Dump what a DIADesigner (AS series) project exposes into readable files.

    python dia_extract.py <project folder or .diade> [--text <Export Programs to Text .txt>] [--out <folder>]

Writes <out>/<project>/:
    globals/<table>.csv   one per global variable table, in the DIADesigner import format
                          (from DiaTag/<id>.xml, which DIADesigner writes when the project compiles)
    programs.st           all PROGRAM bodies as ST, run together (from --text)
    fb_compiled/Pn.il     each function block as compiled instruction list (from --text)
    summary.md            every table, tag and block

Not readable outside DIADesigner (stored encrypted): POU names, local variables, initial values,
data types, and the ST source of function blocks. See README_dia_extract.md.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from delta_mcp.csvtable import HEADER
from delta_mcp.diaproject import _fixed, _iso, _norm_addr, _norm_type, find_tag_file


def read_tables(xml: Path) -> dict[str, list[dict]]:
    """{table: [tag rows]} in file order, empty tables kept."""
    root = ET.parse(xml).getroot()
    nodes = root.find("NodeList")
    if root.tag != "Symbolconfiguration" or nodes is None:
        raise ValueError(f"{xml} is not a DIADesigner tag file (Symbolconfiguration)")
    tables: dict[str, list[dict]] = {}
    for device in nodes.findall("Node"):
        for table in device.findall("Node"):
            rows = tables.setdefault(table.get("name", ""), [])
            for n in table.iter("Node"):
                if n.get("type") is None:
                    continue
                c = n.find("Comment")
                rows.append({"name": n.get("name", ""), "address": _fixed(_norm_addr(n.get("directaddress"))),
                             "type": _norm_type(n.get("type")),
                             "comment": (c.text or "").strip() if c is not None else ""})
    return tables


def split_text_export(text: str) -> tuple[str, dict[str, str]]:
    """'Export Programs to Text' file -> (program ST, {Pn: FB instruction list}).
    Layout: 'TKS K0', the programs' ST, 'FEND', then per FB 'Pn' ... 'SRET', then 'END'."""
    lines = text.splitlines()
    if lines and lines[0].startswith("TKS"):
        lines = lines[1:]
    st: list[str] = []
    blocks: dict[str, list[str]] = {}
    cur = None
    in_st = True
    for ln in lines:
        s = ln.strip()
        if in_st:
            if s == "FEND":
                in_st = False
            else:
                st.append(ln)
        elif re.fullmatch(r"P\d+", s):
            cur = s
            blocks[cur] = []
        elif s == "END":
            break
        elif cur:
            blocks[cur].append(ln)
    return "\n".join(st).rstrip() + "\n", {k: "\n".join(v) + "\n" for k, v in blocks.items()}


def read_text(path: Path) -> str:
    b = path.read_bytes()
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252")  # DIADesigner writes ANSI when a comment has non-ASCII text


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(HEADER)
        for r in rows:
            w.writerow(["VAR_GLOBAL", r["name"], r["address"], r["type"], "", r["comment"]])


def md_cell(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def extract(project: Path, text: Path | None, out_root: Path) -> Path:
    xml, diade = find_tag_file(project)
    name = diade.stem if diade else Path(project).name
    out = out_root / name
    (out / "globals").mkdir(parents=True, exist_ok=True)

    tables = read_tables(xml)
    for t, rows in tables.items():
        write_csv(out / "globals" / f"{t}.csv", rows)

    md = [f"# {name}", "", f"- Tag file: `{xml}` (written {_iso(xml.stat().st_mtime)})"]
    if diade:
        md.append(f"- Project saved: {_iso(diade.stat().st_mtime)}")
    md += ["", "## Global variable tables", "", "| Table | Tags |", "|---|---|"]
    md += [f"| {t} | {len(r)} |" for t, r in tables.items()]

    if text:
        st, blocks = split_text_export(read_text(text))
        (out / "programs.st").write_text(st, encoding="utf-8")
        if blocks:
            (out / "fb_compiled").mkdir(exist_ok=True)
        for k, body in blocks.items():
            (out / "fb_compiled" / f"{k}.il").write_text(body, encoding="utf-8")
        md += ["", "## Programs and function blocks", "", f"From `{text}`.", "",
               f"- `programs.st`: every PROGRAM body in ST, run together, {st.count(chr(10))} lines",
               "- Function blocks, compiled instruction list (DIADesigner gives no names; numbered in compile order):"]
        md += [f"  - `fb_compiled/{k}.il`: {v.count(chr(10))} lines" for k, v in blocks.items()]
    else:
        md += ["", "## Programs and function blocks", "",
               "Not extracted: pass `--text` with DIADesigner's Programming > Export Programs to Text file."]

    md += ["", "## Global variables", ""]
    for t, rows in tables.items():
        md += [f"### {t}", ""]
        if not rows:
            md += ["(empty)", ""]
            continue
        md += ["| Name | Address | Type | Comment |", "|---|---|---|---|"]
        md += [f"| {r['name']} | {r['address']} | {r['type']} | {md_cell(r['comment'])} |" for r in rows] + [""]
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    return out


def _selftest() -> None:
    st, b = split_text_export("TKS K0\nIF a THEN\n b := 1;\nEND_IF;\nFEND \nP0\nLD X0.0\nSRET \nP1\nOUT Y0.0\nSRET \nEND \n")
    assert st == "IF a THEN\n b := 1;\nEND_IF;\n", st
    assert b == {"P0": "LD X0.0\nSRET \n", "P1": "OUT Y0.0\nSRET \n"}, b
    st, b = split_text_export("x := 1;\n")
    assert st == "x := 1;\n" and b == {}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?", help="DIADesigner project folder (holding the .diade) or the .diade file")
    ap.add_argument("--text", type=Path, help="file from Programming > right-click > Export Programs to Text")
    ap.add_argument("--out", type=Path, default=Path("dia_extract_out"), help="output folder (default ./dia_extract_out)")
    ap.add_argument("--selftest", action="store_true", help="run the parser self-check and exit")
    a = ap.parse_args(argv)
    if a.selftest:
        _selftest()
        print("selftest OK")
        return 0
    if not a.project:
        ap.error("project is required")
    try:
        out = extract(Path(a.project), a.text, a.out)
    except (FileNotFoundError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
