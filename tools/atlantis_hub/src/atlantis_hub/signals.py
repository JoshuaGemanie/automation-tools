"""The signal list: every source joined into one row per PLC tag, with the problems found."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from delta_mcp.addresses import WORD_TYPES
from delta_mcp.diaproject import _fixed, _norm_type

from . import sources
from .sources import HmiRef, QetRow

PROBLEMS = ("csv_only", "project_only", "address_differs", "type_differs", "hmi_unknown_address",
            "hmi_unknown_tag", "hmi_writes_non_hmi", "hmi_tag_unused", "shared_address")
TYPE_ALIAS = {"UINT": "WORD", "UDINT": "DWORD"}


@dataclass
class Signal:
    tag: str
    address: str
    type: str
    comment: str
    table: str
    in_project: bool
    csv_file: str | None
    hmi: list[HmiRef] = field(default_factory=list)
    qet: QetRow | None = None
    live: object = None
    problems: list[str] = field(default_factory=list)


@dataclass
class SignalList:
    rows: list[Signal]
    hmi_orphans: list[HmiRef]
    sources: list[dict]
    notes: list[str]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _flag(r: Signal, code: str) -> None:
    if code not in r.problems:
        r.problems.append(code)


def build(project=None, folder=None, hmi=None, qet=None) -> SignalList:
    """project: DIADesigner folder/.diade/tag XML. folder: import CSV folder. hmi: .dpa path or list[HmiRef].
    qet: I/O CSV path or list[QetRow]. At least one source."""
    if not any(x is not None for x in (project, folder, hmi, qet)):
        raise ValueError("give at least one source: project, folder, hmi or qet")
    rows: dict[str, Signal] = {}
    srcs: list[dict] = []
    notes: list[str] = []

    if project is not None:
        tags, note = sources.read_project(project)
        srcs.append({"name": "project", "path": str(project), "read_at": _now()})
        if note:
            notes.append(note)
        for t in tags:
            rows.setdefault(t.name.upper(), Signal(t.name, _fixed(t.address), t.type, t.comment, t.table, True, None))

    if folder is not None:
        srcs.append({"name": "csv", "path": str(folder), "read_at": _now()})
        for v in sources.read_csvs(folder):
            k = v.name.upper()
            addr = _fixed((v.address or "").strip().lstrip("%").upper())
            typ = _norm_type(v.type)
            r = rows.get(k)
            if r is None:
                rows[k] = r = Signal(v.name, addr, typ, v.comment, "", False, Path(v.file).name)
                if project is not None:
                    _flag(r, "csv_only")
                continue
            if r.csv_file is not None:      # same tag in two CSVs: the first one counts
                continue
            r.csv_file = Path(v.file).name
            if r.in_project:
                if addr != r.address:
                    _flag(r, "address_differs")
                if TYPE_ALIAS.get(typ, typ) != TYPE_ALIAS.get(r.type, r.type):
                    _flag(r, "type_differs")
        if project is not None:
            for r in rows.values():
                if r.in_project and r.csv_file is None:
                    _flag(r, "project_only")

    by_addr: dict[str, list[Signal]] = defaultdict(list)
    for r in rows.values():
        if r.address:
            by_addr[r.address].append(r)
    for same in by_addr.values():
        if len(same) > 1:
            for r in same:
                _flag(r, "shared_address")

    orphans: list[HmiRef] = []
    if hmi is not None:
        refs = hmi if isinstance(hmi, list) else sources.read_hmi(hmi)
        srcs.append({"name": "hmi", "path": "(given)" if isinstance(hmi, list) else str(hmi), "read_at": _now()})
        for h in refs:
            hits = [rows[h.ref.upper()]] if h.by == "name" and h.ref.upper() in rows else \
                by_addr.get(h.ref.upper(), []) if h.by == "address" else []
            if not hits and h.by == "address" and "." in h.ref and h.ref[:1].upper() == "D":
                hits = by_addr.get(h.ref.upper().split(".")[0], [])   # a bit of a word tag (D25.2 of D25)
            if not hits:
                orphans.append(h)
                continue
            for r in hits:
                r.hmi.append(h)
                if h.key.lower().startswith("write") and not r.tag.lower().startswith("hmi_"):
                    _flag(r, "hmi_writes_non_hmi")
        for r in rows.values():
            if r.tag.lower().startswith("hmi_") and not r.hmi:
                _flag(r, "hmi_tag_unused")

    if qet is not None:
        qrows = qet if isinstance(qet, list) else sources.read_qet_io(qet)
        srcs.append({"name": "qet", "path": "(given)" if isinstance(qet, list) else str(qet), "read_at": _now()})
        unmatched = 0
        for q in qrows:
            hits = by_addr.get(q.address.upper(), [])
            for r in hits:
                r.qet = q
            unmatched += not hits
        if unmatched:
            notes.append(f"{unmatched} drawing I/O address(es) have no PLC tag.")

    return SignalList(list(rows.values()), orphans, srcs, notes)


def _live_address(r: Signal) -> str:
    t = TYPE_ALIAS.get(r.type, r.type)
    if t == "BOOL" or "." in r.address or r.address[:1] in "XYMS":
        return r.address
    return f"{r.address}:{t}" if t in WORD_TYPES else r.address


def live_items(sl: SignalList) -> list[tuple[str, str]]:
    """(tag, address as delta_mcp reads it) for every row with a fixed address."""
    return [(r.tag, _live_address(r)) for r in sl.rows if r.address]


def apply_live(sl: SignalList, values: dict | None) -> None:
    """values: {address text from live_items: value}, or None when the simulator isn't reachable."""
    addr = dict(live_items(sl))
    for r in sl.rows:
        r.live = None if values is None or r.tag not in addr else values.get(addr[r.tag])


def to_dict(sl: SignalList) -> dict:
    return {"rows": [asdict(r) for r in sl.rows], "hmi_orphans": [{**asdict(h), "problem": "hmi_unknown_tag" if h.by == "name" else "hmi_unknown_address"}
                                                                          for h in sl.hmi_orphans],
            "sources": sl.sources, "notes": sl.notes, "problem_codes": list(PROBLEMS)}
