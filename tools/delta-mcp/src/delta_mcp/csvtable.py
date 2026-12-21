"""Read and check DIADesigner variable-import CSVs.

Format (from the user's working imports):
    Class,Identifiers,Address,Type,Initial Value,Comment
    VAR,i_xStart,X0.1,BOOL,,Start PB
ASCII, CRLF, header exactly as above, comments with a comma quoted.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, asdict
from pathlib import Path

from . import addresses as A

HEADER = ["Class", "Identifiers", "Address", "Type", "Initial Value", "Comment"]
CLASSES = {"VAR", "VAR_INPUT", "VAR_OUTPUT", "VAR_IN_OUT", "VAR_GLOBAL"}
ELEMENTARY = {"BOOL", "INT", "WORD", "DINT", "DWORD", "REAL", "TIMER", "COUNTER", "TIME", "STRING", "UINT", "UDINT", "LREAL", "BYTE", "SINT", "USINT"}
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# Hungarian prefixes (PLC_Hungarian_Notation_Combined_Standard) + the user's TIMER convention
SCOPES = ("hmi_", "i_", "q_", "m_", "G_", "c_")
# file names of global tables; since 2026-12-07 they all go into ONE DIADesigner table, Default_Tag_Table
GLOBAL_PREFIXES = ("INPUTS", "OUTPUTS", "IO_", "GVL_")
GLOBAL_TABLE, GLOBAL_FILE = "Default_Tag_Table", "GVL_ALL.csv"
TYPE_PREFIX = {"BOOL": "x", "INT": "i", "WORD": "w", "DINT": "di", "DWORD": "dw", "REAL": "r",
               "TIME": "tim", "TIMER": "tmr", "STRING": "s", "BYTE": "by", "UINT": "ui", "UDINT": "udi"}


@dataclass
class Issue:
    severity: str      # error | warning | info
    code: str
    message: str
    file: str = ""
    line: int = 0

    def as_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v not in ("", 0)}


@dataclass
class Var:
    cls: str
    name: str
    address: str
    type: str
    init: str
    comment: str
    file: str
    line: int

    @property
    def scope(self) -> str:
        return next((s for s in SCOPES if self.name.startswith(s)), "")


def naming_issue(name: str, vtype: str) -> str | None:
    """Return a message if the type prefix doesn't match the type, else None."""
    t = vtype.upper()
    if t not in TYPE_PREFIX:
        if t.startswith("E_"):
            expected = "et"
        else:
            return None      # FB instances, structs: no rule
    else:
        expected = TYPE_PREFIX[t]
    body = name
    for s in SCOPES:
        if name.startswith(s):
            body = name[len(s):]
            break
    if body.startswith(expected) and len(body) > len(expected) and (body[len(expected)].isupper() or body[len(expected)].isdigit() or body[len(expected)] == "_"):
        # "i" must not really be "di"/"dw" etc.
        return None
    if t == "BOOL" and body[:1] == "b" and body[1:2].isupper():
        return f"'{name}': BOOL prefix is 'x', not 'b' (naming standard)"
    return f"'{name}': type {vtype} expects prefix '{expected}' after the scope (naming standard)"


def check_address(var: Var) -> list[Issue]:
    out: list[Issue] = []
    t = var.type.upper()
    if not var.address:
        if t == "TIMER":
            out.append(Issue("info", "CSV-TIMER-ADDR", f"'{var.name}': no T address - DIADesigner picks one. Pin it (e.g. T4) if any code uses T devices directly, so they can't clash", var.file, var.line))
        return out
    if var.cls in ("VAR_INPUT", "VAR_OUTPUT", "VAR_IN_OUT"):
        out.append(Issue("warning", "CSV-FB-ADDR", f"'{var.name}': {var.cls} should have no address", var.file, var.line))
    try:
        if t == "TIMER":
            a = A.parse(var.address, "BOOL")
            if a.area != "T":
                out.append(Issue("error", "CSV-TYPE-ADDR", f"'{var.name}': TIMER must be on a T device, not {var.address}", var.file, var.line))
        elif t == "COUNTER":
            a = A.parse(var.address, "BOOL")
            if a.area != "C":
                out.append(Issue("error", "CSV-TYPE-ADDR", f"'{var.name}': COUNTER must be on a C device, not {var.address}", var.file, var.line))
        elif t == "BOOL":
            a = A.parse(var.address)
            if not a.is_bit:
                out.append(Issue("error", "CSV-TYPE-ADDR", f"'{var.name}': BOOL on word address {var.address}", var.file, var.line))
        elif t in A.WORD_TYPES:
            a = A.parse(var.address)
            if a.is_bit:
                out.append(Issue("error", "CSV-TYPE-ADDR", f"'{var.name}': {t} needs a D register, not bit address {var.address}", var.file, var.line))
            else:
                A.parse(var.address, t)
        else:
            out.append(Issue("warning", "CSV-TYPE-ADDR", f"'{var.name}': a {var.type} normally has no address ({var.address})", var.file, var.line))
    except A.AddressError as e:
        out.append(Issue("error", "CSV-ADDR", f"'{var.name}': {e}", var.file, var.line))
    return out


def check_init(var: Var) -> Issue | None:
    v, t = var.init.strip(), var.type.upper()
    if not v:
        return None
    bad = False
    if t == "BOOL":
        bad = v.upper() not in ("TRUE", "FALSE", "0", "1")
    elif t in ("INT", "WORD", "DINT", "DWORD"):
        try:
            m = re.fullmatch(r"(?:(\d+)#)?(-?[0-9A-Fa-f_]+)", v)
            num = int(m.group(2).replace("_", ""), int(m.group(1) or 10))
            A.encode(num, t)
        except (ValueError, AttributeError, A.AddressError):
            bad = True
    elif t == "REAL":
        try:
            float(v)
        except ValueError:
            bad = True
    if bad:
        return Issue("error", "CSV-INIT", f"'{var.name}': initial value '{v}' is not valid for {var.type}", var.file, var.line)
    return None


def read_table(path: str | Path) -> tuple[list[Var], list[Issue]]:
    p = Path(path)
    f = str(p)
    issues: list[Issue] = []
    data = p.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        issues.append(Issue("error", "CSV-BOM", "File starts with a UTF-8 BOM - save as plain ASCII", f, 1))
        data = data[3:]
    for i, raw in enumerate(data.split(b"\n"), 1):
        bad = [c for c in raw if c > 127]
        if bad:
            snippet = raw.decode("utf-8", "replace").strip()[:80]
            issues.append(Issue("error", "CSV-ASCII", f"Non-ASCII character in: {snippet}", f, i))
    if b"\n" in data and re.search(rb"(?<!\r)\n", data):
        issues.append(Issue("warning", "CSV-CRLF", "Line endings are LF - DIADesigner imports expect CRLF", f))
    text = data.decode("ascii", "replace")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    vars_: list[Var] = []
    if not rows:
        issues.append(Issue("error", "CSV-EMPTY", "File is empty", f))
        return vars_, issues
    if [c.strip() for c in rows[0]] != HEADER or rows[0] != HEADER:
        issues.append(Issue("error", "CSV-HEADER", f"Header must be exactly: {','.join(HEADER)}", f, 1))
    seen: dict[str, int] = {}
    for n, row in enumerate(rows[1:], 2):
        if not any(c.strip() for c in row):
            continue
        if len(row) != 6:
            hint = " - a comment with a comma must be in double quotes" if len(row) > 6 else ""
            issues.append(Issue("error", "CSV-COLUMNS", f"{len(row)} columns, need 6{hint}", f, n))
            row = (row + [""] * 6)[:6] if len(row) < 6 else row[:5] + [",".join(row[5:])]
        cls, name, addr, vtype, init, comment = (c.strip() for c in row)
        var = Var(cls, name, addr, vtype, init, comment, f, n)
        if cls not in CLASSES:
            issues.append(Issue("warning", "CSV-CLASS", f"Class '{cls}' unknown (VAR, VAR_INPUT, VAR_OUTPUT, VAR_IN_OUT)", f, n))
        if not IDENT.match(name):
            issues.append(Issue("error", "CSV-NAME", f"'{name}' is not a valid identifier", f, n))
            continue
        if name.upper() in seen:
            issues.append(Issue("error", "CSV-DUP", f"'{name}' declared twice in this file (line {seen[name.upper()]})", f, n))
        seen[name.upper()] = n
        if not vtype:
            issues.append(Issue("error", "CSV-TYPE", f"'{name}': no type", f, n))
        issues += check_address(var)
        if (ii := check_init(var)):
            issues.append(ii)
        if vtype and (msg := naming_issue(name, vtype)):
            issues.append(Issue("info", "NAME", msg, f, n))
        vars_.append(var)
    if not p.stem.upper().startswith(GLOBAL_PREFIXES):
        for v in vars_:
            if v.name.startswith("hmi_"):
                issues.append(Issue("warning", "HMI-GVL", f"'{v.name}': hmi_ tags belong in the global table "
                                    f"({GLOBAL_FILE}), not in a local table", f, v.line))
    return vars_, issues


def write_table(path: str | Path, vars_: list[Var]) -> None:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(HEADER)
    for v in vars_:
        w.writerow([v.cls, v.name, v.address, v.type, v.init, v.comment])
    Path(path).write_bytes(buf.getvalue().encode("ascii"))
