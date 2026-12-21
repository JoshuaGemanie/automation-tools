"""A DIADesigner project folder: the .st bodies and .csv tables made for import.

Folder conventions (Template/CLAUDE.md):
  INPUTS*.csv, OUTPUTS*.csv, IO_*.csv, GVL_*.csv  -> global tables
  FB_Name.st + FB_Name_Vars*.csv                    -> function block
  Name.st + Name_*.csv (e.g. Main_BagMaker_Local)   -> program
  a .st starting with TYPE                          -> DUT (enum / struct)
Files with "backup" or " - Copy" in the name are skipped.
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import addresses as A
from .csvtable import ELEMENTARY, GLOBAL_FILE, GLOBAL_PREFIXES, GLOBAL_TABLE, Issue, Var, read_table
from .stcheck import DutInfo, check_body, parse_dut

SKIP = re.compile(r"backup| - copy|\(\d+\)$", re.I)
DELTA = re.compile(r"_Added\d*$|_Renamed$", re.I)


@dataclass
class Pou:
    name: str
    kind: str                     # program | fb | dut
    st: Path
    tables: list[Path] = field(default_factory=list)


@dataclass
class Project:
    folder: Path
    pous: dict[str, Pou] = field(default_factory=dict)
    global_tables: list[Path] = field(default_factory=list)
    orphan_tables: list[Path] = field(default_factory=list)
    skipped: list[Path] = field(default_factory=list)
    dut: DutInfo = field(default_factory=DutInfo)


def _is_csv(p: Path) -> bool:
    return p.suffix.lower() == ".csv"


def scan(folder: str | Path) -> Project:
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"Not a folder: {folder}")
    prj = Project(folder)
    files = sorted(p for p in folder.iterdir() if p.is_file())
    sts = [p for p in files if p.suffix.lower() == ".st"]
    csvs = [p for p in files if _is_csv(p)]
    for p in sts:
        if SKIP.search(p.stem):
            prj.skipped.append(p)
            continue
        src = p.read_text(encoding="ascii", errors="replace")
        d = parse_dut(src)
        if d is not None:
            prj.dut.types |= d.types
            prj.dut.values |= d.values
            prj.pous[p.stem] = Pou(p.stem, "dut", p)
        elif p.stem.upper().startswith("FB_"):
            prj.pous[p.stem] = Pou(p.stem, "fb", p)
        else:
            prj.pous[p.stem] = Pou(p.stem, "program", p)
    owners = sorted((n for n, pou in prj.pous.items() if pou.kind != "dut"), key=len, reverse=True)
    for c in csvs:
        if SKIP.search(c.stem):
            prj.skipped.append(c)
            continue
        up = c.stem.upper()
        if up.startswith(GLOBAL_PREFIXES):
            prj.global_tables.append(c)
            continue
        owner = next((n for n in owners if up.startswith(n.upper() + "_")), None)
        if owner:
            prj.pous[owner].tables.append(c)
        else:
            prj.orphan_tables.append(c)
    # one program in the folder: its local table may have any name (Main_Local_Variables.csv)
    programs = [p for p in prj.pous.values() if p.kind == "program"]
    if len(programs) == 1 and prj.orphan_tables:
        programs[0].tables += prj.orphan_tables
        prj.orphan_tables = []
    return prj


def _rel(prj: Project, p: Path | str) -> str:
    try:
        return str(Path(p).relative_to(prj.folder))
    except ValueError:
        return str(p)


def _load_tables(paths, issues, prj):
    out: list[Var] = []
    for t in paths:
        vs, iss = read_table(t)
        for i in iss:
            i.file = _rel(prj, i.file)
        issues += iss
        out += vs
    return out


def _merge(vars_: list[Var]) -> dict[str, Var]:
    """Later "_Added" files repeat rows of the base table; keep the first."""
    d: dict[str, Var] = {}
    for v in vars_:
        d.setdefault(v.name.upper(), v)
    return d


def _occupied(v: Var) -> list[str]:
    """Device units a variable uses: ["M216"], ["D6", "D7"], ["X1.6"], ["T4"]."""
    if not v.address:
        return []
    t = v.type.upper()
    try:
        a = A.parse(v.address, "BOOL" if t in ("TIMER", "COUNTER") else (t if t in A.WORD_TYPES else None))
    except A.AddressError:
        return []
    if a.area == "D" and not a.word_bit:
        return [f"D{a.index + i}" for i in range(a.registers)]
    return [a.text]


def check(folder: str | Path) -> dict:
    prj = scan(folder)
    issues: list[Issue] = []
    globals_ = _load_tables(prj.global_tables, issues, prj)
    gmap = _merge(globals_)
    user_types = {n.upper() for n, p in prj.pous.items() if p.kind == "fb"} | {t.upper() for t in prj.dut.types}

    all_vars: list[tuple[str, Var]] = [("global", v) for v in globals_]
    pou_scopes: dict[str, dict[str, Var]] = {}
    for name, pou in prj.pous.items():
        if pou.kind == "dut":
            continue
        local = _load_tables(pou.tables, issues, prj)
        all_vars += [(name, v) for v in local]
        lmap = _merge(local)
        for k, v in lmap.items():
            if k in gmap and pou.kind == "program":
                issues.append(Issue("warning", "SHADOW", f"'{v.name}' is declared in {_rel(prj, v.file)} and also globally in {_rel(prj, gmap[k].file)}", _rel(prj, v.file), v.line))
        pou_scopes[name] = {**gmap, **lmap}
        if pou.kind == "fb" and not pou.tables:
            issues.append(Issue("error", "FB-NO-VARS", f"No variable table for {name} - expected {name}_Vars.csv", _rel(prj, pou.st)))
        if pou.kind == "fb":
            for v in local:
                if v.type.upper() == "TIMER":
                    issues.append(Issue("error", "FB-TIMER", f"'{v.name}': a TIMER can't be declared in a function block (DIADesigner 0500.1001). Let the calling program own the timer, or use a T device directly", _rel(prj, v.file), v.line))
                if v.type.upper() == name.upper():
                    issues.append(Issue("error", "FB-RECURSION", f"'{v.name}': {name} contains an instance of itself (0500.1101 Object recursion). FB instances go in the calling program's table", _rel(prj, v.file), v.line))

    # unknown types
    for owner, v in all_vars:
        t = v.type.upper()
        if t and t not in ELEMENTARY and t not in user_types:
            issues.append(Issue("warning", "TYPE-UNKNOWN", f"'{v.name}': type {v.type} has no {v.type}.st (FB/DUT) in this folder - make sure it is already in the DIADesigner project (imported before this table), or fix the name", _rel(prj, v.file), v.line))

    # address clashes: same device used by two different names
    by_dev: dict[str, dict[str, Var]] = {}
    by_name: dict[str, list[Var]] = {}
    for owner, v in all_vars:
        for dev in _occupied(v):
            by_dev.setdefault(dev, {}).setdefault(v.name.upper(), v)
        if v.address:
            by_name.setdefault(v.name.upper(), []).append(v)
    for dev, names in sorted(by_dev.items()):
        if len(names) > 1:
            vs = list(names.values())
            where = ", ".join(f"{x.name} ({_rel(prj, x.file)}:{x.line})" for x in vs)
            issues.append(Issue("error", "ADDR-CLASH", f"{dev} is used by more than one tag: {where}", _rel(prj, vs[1].file), vs[1].line))
    for n, vs in by_name.items():
        addrs = {v.address.upper() for v in vs}
        if len(addrs) > 1:
            where = ", ".join(f"{v.address} in {_rel(prj, v.file)}" for v in vs)
            issues.append(Issue("warning", "ADDR-MISMATCH", f"'{vs[0].name}' has different addresses: {where} - an old _Added file?", _rel(prj, vs[-1].file), vs[-1].line))

    # bodies
    t_use: dict[str, list[str]] = {}
    for owner, v in all_vars:
        if v.type.upper() == "TIMER" and v.address:
            t_use.setdefault(v.address.upper(), []).append(f"tag {v.name}")
    fb_types = {n.upper() for n, p in prj.pous.items() if p.kind == "fb"}
    fb_inst_names: dict[str, set[str]] = {}
    for owner, v in all_vars:
        if v.type.upper() in fb_types:
            fb_inst_names.setdefault(v.type.upper(), set()).add(f"{owner}.{v.name.upper()}")
    fb_instances = {k: len(v) for k, v in fb_inst_names.items()}
    # types named in tables but defined elsewhere (already warned above) are known names in bodies
    types_seen = DutInfo(set(prj.dut.types) | {v.type for _, v in all_vars if v.type.upper() not in ELEMENTARY},
                         set(prj.dut.values))
    unused: list[str] = []
    for name, pou in prj.pous.items():
        if pou.kind == "dut":
            continue
        scope = pou_scopes[name]
        y_out = {k for k, v in scope.items() if v.address.upper().startswith("Y")}
        src = pou.st.read_text(encoding="ascii", errors="replace")
        r = check_body(src, scope, types_seen, file=_rel(prj, pou.st), y_outputs=y_out, is_fb=pou.kind == "fb")
        issues += r.issues
        for dev, line in r.t_devices.items():
            t_use.setdefault(dev, []).append(f"{name}.st line {line}")
            n_inst = fb_instances.get(name.upper(), 0)
            if pou.kind == "fb" and n_inst > 1:
                issues.append(Issue("error", "FB-T-MULTI", f"{name} uses {dev} directly but has {n_inst} instances - they share one timer", _rel(prj, pou.st), line))
        if pou.kind == "program":
            for t in pou.tables:
                if DELTA.search(t.stem):
                    continue
                for v in read_table(t)[0]:
                    if v.name.upper() not in r.used and v.cls == "VAR":
                        unused.append(f"{v.name} ({_rel(prj, t)})")
    for dev, users in sorted(t_use.items()):
        if len(set(users)) > 1:
            issues.append(Issue("warning", "T-SHARED", f"Timer {dev} used in more than one place: {'; '.join(sorted(set(users)))}"))
    others = [t.name for t in prj.global_tables if not t.stem.upper().startswith(Path(GLOBAL_FILE).stem.upper())]
    if others:
        issues.append(Issue("info", "GLOBAL-ONE", f"One global table ({GLOBAL_TABLE}, file {GLOBAL_FILE}) is the rule "
                            f"since 2026-12-07: move these rows into {GLOBAL_FILE}: {', '.join(others)}"))
    for c in prj.orphan_tables:
        issues.append(Issue("info", "CSV-ORPHAN", f"{c.name} doesn't belong to any .st here (name it <Program>_Local.csv or FB_x_Vars.csv) - not checked", c.name))

    # "_Added"/"_Renamed" files are change sets already merged into the main
    # tables: their scope warnings are history, not problems.
    for i in issues:
        if i.code in ("HMI-GVL", "SHADOW") and DELTA.search(Path(i.file).stem):
            i.severity = "info"
            i.message += " (change-set file)"

    order = {"error": 0, "warning": 1, "info": 2}
    issues.sort(key=lambda i: (order[i.severity], i.file, i.line))
    counts = {s: sum(1 for i in issues if i.severity == s) for s in order}
    return {
        "folder": str(prj.folder),
        "summary": counts,
        "issues": [i.as_dict() for i in issues],
        "unused_locals": unused,
        "pous": {n: {"kind": p.kind, "tables": [t.name for t in p.tables]} for n, p in prj.pous.items()},
        "global_tables": [t.name for t in prj.global_tables],
        "skipped": [p.name for p in prj.skipped],
    }


def check_file(path: str | Path) -> dict:
    """Check one .csv or .st, using its folder for the other tables."""
    p = Path(path)
    full = check(p.parent)
    name = p.name
    mine = [i for i in full["issues"] if Path(i.get("file", "")).name == name]
    return {"file": str(p), "summary": {s: sum(1 for i in mine if i["severity"] == s) for s in ("error", "warning", "info")},
            "issues": mine}


def import_order(folder: str | Path) -> list[str]:
    """DUT -> FB bodies + their tables -> global table (IO lists first) -> program tables -> program bodies."""
    prj = scan(folder)
    steps: list[str] = []
    for n, p in prj.pous.items():
        if p.kind == "dut":
            steps.append(f"DUT: add '{n}' (Data Unit Type) and paste {p.st.name}")
    for n, p in prj.pous.items():
        if p.kind == "fb":
            tabs = ", ".join(t.name for t in p.tables) or "(no table!)"
            steps.append(f"FB {n}: create the function block, import {tabs}, paste {p.st.name}")
    io = [t for t in prj.global_tables if not t.stem.upper().startswith("GVL_")]
    gvl = [t for t in prj.global_tables if t.stem.upper().startswith("GVL_")]
    for t in io + gvl:
        steps.append(f"Global table {GLOBAL_TABLE}: import {t.name}")
    for n, p in prj.pous.items():
        if p.kind == "program":
            tabs = ", ".join(t.name for t in p.tables) or "(no local table)"
            steps.append(f"Program {n}: import {tabs}, then paste {p.st.name}")
    steps.append("Compile. Paste any error here and call explain_compile_error.")
    return steps


def all_tags(folder: str | Path) -> list[Var]:
    prj = scan(folder)
    out: list[Var] = []
    for t in prj.global_tables + [t for p in prj.pous.values() for t in p.tables]:
        out += read_table(t)[0]
    return list(_merge(out).values())


def find_tags(folder: str | Path, query: str) -> list[dict]:
    q = query.strip().upper()
    res = []
    for v in all_tags(folder):
        hay = (v.name.upper(), v.address.upper(), v.comment.upper())
        if q == v.address.upper() or any(q in h for h in hay):
            res.append({"name": v.name, "address": v.address, "type": v.type, "init": v.init,
                        "comment": v.comment, "file": Path(v.file).name, "class": v.cls})
    return res


def free_addresses(folder: str | Path, area: str, start: int = 0, end: int | None = None, count: int = 10) -> list[str]:
    area = area.upper()
    if area not in ("M", "D"):
        raise ValueError("area must be M or D")
    used = set()
    for v in all_tags(folder):
        used.update(_occupied(v))
    # D-bits and literal devices in bodies also count
    prj = scan(folder)
    for p in prj.pous.values():
        src = p.st.read_text(encoding="ascii", errors="replace")
        for m in re.finditer(rf"\b{area}(\d+)", src):
            used.add(f"{area}{m.group(1)}")
    limit = 8191 if area == "M" else 29999
    end = limit if end is None else min(end, limit)
    out = []
    for n in range(start, end + 1):
        if f"{area}{n}" not in used:
            out.append(f"{area}{n}")
            if len(out) >= count:
                break
    return out


SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".remember"}


def compare_copies(root: str | Path, pattern: str = r"^(FB_.*\.st|FB_.*_Vars.*\.csv|E_.*\.st)$") -> list[dict]:
    """Find files with the same name in different folders whose content differs (stale FB copies)."""
    rx = re.compile(pattern, re.I)
    groups: dict[str, list[Path]] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not SKIP.search(d)]
        for fn in filenames:
            if rx.match(fn) and not SKIP.search(Path(fn).stem):
                groups.setdefault(fn.lower(), []).append(Path(dirpath) / fn)
    out = []
    for fn, paths in sorted(groups.items()):
        if len(paths) < 2:
            continue
        versions: dict[str, list[Path]] = {}
        for p in paths:
            norm = b"\n".join(l.rstrip() for l in p.read_bytes().replace(b"\r\n", b"\n").split(b"\n")).strip()
            versions.setdefault(hashlib.sha1(norm).hexdigest()[:8], []).append(p)
        if len(versions) > 1:
            vs = []
            for h, ps in versions.items():
                newest = max(ps, key=lambda q: q.stat().st_mtime)
                vs.append({"version": h, "newest_change": datetime.fromtimestamp(newest.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                           "files": [str(p.relative_to(root)) for p in ps]})
            vs.sort(key=lambda x: x["newest_change"], reverse=True)
            out.append({"file": paths[0].name, "versions": vs})
    return out
