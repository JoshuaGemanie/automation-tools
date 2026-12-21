"""delta-mcp: MCP server for Delta AS PLCs and DIADesigner projects."""
from __future__ import annotations

from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from . import diaproject, errors, project
from .plc import Plc, PlcError, load_config, load_targets

INSTRUCTIONS = """\
Tools for Delta AS-series PLCs programmed in DIADesigner (Structured Text bodies
plus CSV variable tables imported by hand).

Programming: the user's project folders hold the .st bodies and the CSVs they
import. Before handing over new or changed files run check_project (or
check_file) and fix every error. When the user pastes a DIADesigner compile
error, call explain_compile_error with the message (and the .st file + line if
known). When a new error gets solved, call remember_compile_error so the fix is
known next time. The saved DIADesigner project is encrypted, but its global tags
can be read: compare_project_tags shows which CSV tags were never imported or
differ from the project.

Live PLC: plc_status first - it lists the targets ("sim" = DIADesigner's AS200
simulator on this PC, "plc" = the real machine). Addresses use Delta names
(X1.6, Y2.4, M216, D800, D800.3, D6:DINT, T4:WORD). plc_read_tags reads tags
by name from a project folder. Writes are limited to each target's allow-list;
only write when the user asked for it, and never to "plc" without an explicit
request for that exact change.
"""

mcp = MCPServer("delta", instructions=INSTRUCTIONS)
RO = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


def _folder(p: str) -> Path:
    path = Path(p).expanduser()
    if not path.exists():
        raise FileNotFoundError(f"{p} does not exist")
    return path


# ------------------------------------------------------------------ programming

@mcp.tool(annotations=RO)
def check_project(folder: str) -> dict:
    """Check every .st body and .csv table in a DIADesigner project folder before import.

    Finds: CSV format errors (header, column count, unquoted commas, non-ASCII,
    LF endings), bad addresses and address/type mismatches, the same address
    used by two tags, undeclared identifiers and typos in ST (with the closest
    declared name), TIMER/recursion in FBs, shared T timers, outputs missing
    from the all-outputs-off block, hmi_ tags in a local table, global CSVs
    not yet in the one global table (GVL_ALL.csv), naming-standard
    prefixes. Errors would fail import/compile; warnings are likely bugs; info
    is style."""
    return project.check(_folder(folder))


@mcp.tool(annotations=RO)
def check_file(path: str) -> dict:
    """Check one .st or .csv file (its folder supplies the other variable tables)."""
    return project.check_file(_folder(path))


@mcp.tool(annotations=RO)
def import_order(folder: str) -> list[str]:
    """The order to import a project folder's files into DIADesigner (DUT, FBs, the one global table, locals, bodies)."""
    return project.import_order(_folder(folder))


@mcp.tool(annotations=RO)
def explain_compile_error(message: str, st_file: str | None = None, line: int | None = None) -> dict:
    """Explain a DIADesigner compile error and how to fix it.

    message: the error text as shown (e.g. "0500.0203 Unknown error").
    st_file/line: the body and line it points at, to show the code there and
    any checker findings on nearby lines."""
    out: dict = {"matches": errors.match(message)}
    if not out["matches"]:
        out["note"] = ("Not a known error yet. Look at the code at the line, run check_file, and once solved "
                       "call remember_compile_error.")
    if st_file:
        p = _folder(st_file)
        if line:
            out["code"] = errors.context(p, line)
        res = project.check_file(p)
        if line:
            out["checker_near_line"] = [i for i in res["issues"] if abs(i.get("line", 0) - line) <= 3]
        out["checker_summary"] = res["summary"]
    return out


@mcp.tool()
def remember_compile_error(code: str, pattern: str, title: str, cause: str, fix: str) -> dict:
    """Save a solved DIADesigner compile error so explain_compile_error knows it next time.

    code: error number like "0500.0203" ("" if none). pattern: regex matching the
    message text. cause/fix: plain sentences."""
    return errors.remember(code, pattern, title, cause, fix)


@mcp.tool(annotations=RO)
def find_tags(folder: str, query: str) -> list[dict]:
    """Search a project's variable tables by name, address or comment (e.g. "M216", "X1.6", "IndexStep", "bag maker")."""
    return project.find_tags(_folder(folder), query)


@mcp.tool(annotations=RO)
def free_addresses(folder: str, area: str, start: int = 0, end: int | None = None, count: int = 10) -> list[str]:
    """Next unused M or D addresses in a project (counts CSV tags, 2-word DINT/REAL, and devices used in bodies)."""
    return project.free_addresses(_folder(folder), area, start, end, count)


@mcp.tool(annotations=RO)
def compare_fb_copies(root: str) -> list[dict]:
    """Find FB/DUT files (FB_*.st, FB_*_Vars.csv, E_*.st) that exist in several folders with different content.

    A stale FB copy imported into DIADesigner is the usual cause of 0500.0203."""
    return project.compare_copies(_folder(root))


@mcp.tool(annotations=RO)
def compare_project_tags(project_path: str, folder: str) -> dict:
    """Compare the tags inside a saved DIADesigner project with the global CSVs of an import folder.

    project_path: the DIADesigner project folder (holding the .diade), the .diade file, or its
    DiaTag\\<id>.xml. folder: the folder with the INPUTS/OUTPUTS/IO_/GVL_ CSVs.
    Reports CSV tags not imported yet (grouped by CSV file, so an un-imported _Added change set
    stands out), project tags missing from the CSVs, likely renames (same address, new name), and
    address/type/comment differences. Read only. The project code itself is encrypted on disk, so
    only global tags can be compared, not program bodies or local variables."""
    return diaproject.compare_tags(_folder(project_path), _folder(folder))


# ------------------------------------------------------------------ live PLC

def _plc(target: str | None = None) -> Plc:
    return Plc(load_config(target=target))


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
def plc_status(target: str | None = None) -> list[dict]:
    """Configured PLC targets (e.g. "sim" = DIADesigner AS200 simulator, "plc" = the real PLC), their
    write allow-lists, and a live test of each (SM400 should read ON, SM401 OFF). target: just that one."""
    names = [target] if target else list(load_targets())
    out = []
    for n in names:
        try:
            out.append(_plc(n).status())
        except PlcError as e:
            out.append({"target": n, "error": str(e)})
    return out


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
def plc_read(addresses: list[str], target: str | None = None) -> list[dict]:
    """Read Delta addresses from a PLC: X1.6, Y2.4, M216, SM402, D800, D800.3,
    D6:DINT, D10:REAL, D4:WORD, T4 (done bit), T4:WORD (current value). D defaults to INT.
    target: "sim" or "plc" (see plc_status); default = the first configured."""
    try:
        return _plc(target).read([(a, None) for a in addresses])
    except PlcError as e:
        return [{"error": str(e)}]


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
def plc_read_tags(folder: str, names: list[str], target: str | None = None) -> list[dict]:
    """Read tags by name (hmi_iCV06_IndexStep, m_xBM_Healthy, ...) using the address and type in the project's CSVs.
    Tags without an address (internal) can't be read over Modbus. target: "sim" or "plc"."""
    tags = {v.name.upper(): v for v in project.all_tags(_folder(folder))}
    items, out_meta = [], []
    for n in names:
        v = tags.get(n.upper())
        if v is None:
            out_meta.append({"name": n, "error": "not found in the project's CSVs"})
        elif not v.address:
            out_meta.append({"name": v.name, "error": "no address - internal variable, not reachable over Modbus"})
        else:
            t = v.type.upper()
            dtype = t if t in ("INT", "WORD", "DINT", "DWORD", "REAL") else None
            items.append((v, dtype))
    if items:
        try:
            res = _plc(target).read([(v.address, dt) for v, dt in items])
        except PlcError as e:
            return out_meta + [{"error": str(e)}]
        for (v, _), r in zip(items, res):
            out_meta.append({"name": v.name, **r, "comment": v.comment})
    return out_meta


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=True))
def plc_write(address: str, value: str, target: str | None = None) -> dict:
    """Write one M bit or D register - only addresses in that target's write allow-list.

    value: TRUE/FALSE/1/0 for M; a number for D (D6:DINT, D10:REAL for 32-bit).
    target: "sim" or "plc". Only call this when the user asked for this write; on "plc" it moves a real machine."""
    try:
        v = value.strip()
        num = None
        try:
            num = float(v) if any(c in v for c in ".eE") else int(v)
        except ValueError:
            pass
        return _plc(target).write(address, num if (num is not None and not address.upper().startswith("M")) else v)
    except (PlcError, ValueError) as e:
        return {"address": address, "error": str(e)}


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
