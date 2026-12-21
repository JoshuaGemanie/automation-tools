"""atlantis: MCP server for the joined signal list (DIADesigner tags, import CSVs, DIAScreen HMI, live values,
drawing I/O). Read only: no tool writes a file or a PLC."""
from __future__ import annotations

from collections import Counter

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from . import paths  # noqa: F401
from . import signals, sources

INSTRUCTIONS = """\
One signal list for a machine: the DIADesigner project's global tags (DIA Tag file, written when the
project compiles), the import CSVs, the DIAScreen .dpa (elements bound by address or by DIA Tag name),
live values from the AS200 simulator, and an I/O list from the drawings.

check_signals first: it counts the problems (csv_only, project_only, address_differs, type_differs,
hmi_unknown_address, hmi_unknown_tag, hmi_writes_non_hmi, hmi_tag_unused, shared_address) and lists the
rows that have them. signal_list gives every row. hmi_bind_preview shows what
`dpa_cli.py bind-tags` would change in a .dpa without writing anything. Live values come from the
simulator only (127.0.0.1:10002); to read the real PLC use the delta server's plc_read.
"""

mcp = MCPServer("atlantis", instructions=INSTRUCTIONS)
RO = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


def _build(project, folder, hmi, qet):
    return signals.build(project=project or None, folder=folder or None, hmi=hmi or None, qet=qet or None)


@mcp.tool(annotations=RO)
def signal_list(project: str | None = None, folder: str | None = None, hmi: str | None = None,
                qet: str | None = None, problems_only: bool = False, live: bool = False) -> dict:
    """Every signal joined across the sources given (at least one).

    project: DIADesigner project folder, .diade or DiaTag xml. folder: import CSV folder.
    hmi: DIAScreen .dpa. qet: I/O list CSV from the drawings. live: add simulator values."""
    sl = _build(project, folder, hmi, qet)
    if live:
        items = signals.live_items(sl)
        values = sources.read_live([(a, None) for _, a in items])
        if values is not None:
            signals.apply_live(sl, values)
        else:
            sl.notes.append("Simulator not reachable (127.0.0.1:10002): no live values.")
    d = signals.to_dict(sl)
    if problems_only:
        d["rows"] = [r for r in d["rows"] if r["problems"]]
    for r in d["rows"]:   # keep the answer small: HMI uses as short text
        r["hmi"] = [f"{h['screen']}:{h['screen_name']} #{h['element']} {h['key']}"
                    + (" (by name)" if h["by"] == "name" else "") for h in r["hmi"]]
    return d


@mcp.tool(annotations=RO)
def check_signals(project: str | None = None, folder: str | None = None, hmi: str | None = None,
                  qet: str | None = None) -> dict:
    """Problem counts and only the rows (and HMI elements) that have problems."""
    sl = _build(project, folder, hmi, qet)
    d = signals.to_dict(sl)
    counts = Counter(p for r in d["rows"] for p in r["problems"])
    counts.update(o["problem"] for o in d["hmi_orphans"])
    return {"signals": len(d["rows"]), "counts": dict(counts), "notes": d["notes"], "sources": d["sources"],
            "problems": [{k: r[k] for k in ("tag", "address", "type", "table", "csv_file", "problems")}
                         for r in d["rows"] if r["problems"]],
            "hmi_orphans": [{k: o[k] for k in ("screen", "screen_name", "element", "kind", "key", "ref", "problem")}
                            for o in d["hmi_orphans"]]}


@mcp.tool(annotations=RO)
def hmi_bind_preview(dpa: str, tags: str, to_address: bool = False) -> dict:
    """What `dpa_cli.py bind-tags` would do to a .dpa: elements bound to DIA Tag names (or back to addresses),
    addresses no tag has, addresses several tags share. Writes nothing.

    tags: DIADesigner project folder or DiaTag xml."""
    from dpa_cli import bind_text, dia_tag_warnings, load_dia_tags
    from dpa_file import Dpa
    try:
        tag_list = load_dia_tags(tags)
    except (SystemExit, ValueError, FileNotFoundError) as e:   # dpa_cli reports errors with SystemExit or ValueError
        raise ValueError(str(e)) from None
    text = Dpa.load(dpa).text
    _, rep = bind_text(text, tag_list, to_address=to_address)
    rep["warnings"] = [] if to_address else dia_tag_warnings(text, tags, set(rep["links"]))
    rep["command"] = (f'python dpa_cli.py bind-tags "{dpa}" "<new file>.dpa" --tags "{tags}"'
                      + (" --to-address" if to_address else ""))
    return rep


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
