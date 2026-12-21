"""Static checks for DIADesigner Structured Text bodies.

The body has no VAR headers (DIADesigner keeps variables in its tables), so
every identifier must come from a variable table, a DUT, a Delta device
(X1.6, M216, D800.3, T0), a keyword or an instruction.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from importlib import resources

from . import addresses as A
from .csvtable import Issue

KEYWORDS = {
    "IF", "THEN", "ELSIF", "ELSE", "END_IF", "CASE", "OF", "END_CASE", "FOR", "TO", "BY", "DO", "END_FOR",
    "WHILE", "END_WHILE", "REPEAT", "UNTIL", "END_REPEAT", "EXIT", "RETURN", "AND", "OR", "XOR", "NOT", "MOD",
    "TRUE", "FALSE", "AND_THEN", "OR_ELSE", "CONTINUE", "JMP",
}
IEC_FUNCS = {
    "ABS", "SQRT", "LN", "LOG", "EXP", "SIN", "COS", "TAN", "ASIN", "ACOS", "ATAN", "EXPT", "MIN", "MAX", "LIMIT",
    "SEL", "MUX", "SHL", "SHR", "ROL", "ROR", "TRUNC", "LEN", "LEFT", "RIGHT", "MID", "CONCAT", "INSERT", "DELETE",
    "REPLACE", "FIND", "MOVE", "ADD", "SUB", "MUL", "DIV", "GT", "GE", "EQ", "LE", "LT", "NE",
    "R_TRIG", "F_TRIG", "TON", "TOF", "TP", "CTU", "CTD", "CTUD", "SR", "RS",
}
BLOCK_OPEN = {"IF", "CASE", "FOR", "WHILE", "REPEAT"}
BLOCK_CLOSE = {"END_IF", "END_CASE", "END_FOR", "END_WHILE", "END_REPEAT"}
CLOCK_SM = {"SM404", "SM405", "SM406", "SM407"}
LAMP = re.compile(r"LAMP|LIGHT|INDICATOR", re.I)


def _load_instructions() -> set[str]:
    try:
        txt = resources.files("delta_mcp").joinpath("data/delta_instructions.txt").read_text()
    except (FileNotFoundError, ModuleNotFoundError):
        return set()
    return {ln.strip().upper() for ln in txt.splitlines() if ln.strip() and not ln.startswith("#")}


INSTRUCTIONS = _load_instructions()


@dataclass
class Tok:
    kind: str   # id num op lit
    text: str
    line: int


_TOKEN = re.compile(
    r"(?P<ws>[ \t\r\f\v]+)|(?P<nl>\n)|(?P<lc>//[^\n]*)|(?P<str>'[^'\n]*'|\"[^\"\n]*\")"
    r"|(?P<lit>[A-Za-z_]+#[A-Za-z0-9_.:+\-]+)"
    r"|(?P<num>\d+#[0-9A-Fa-f_]+|\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)"
    r"|(?P<id>[A-Za-z_][A-Za-z0-9_]*)"
    r"|(?P<op>:=|=>|<=|>=|<>|\*\*|[-+*/=<>().,;:\[\]^&])"
    r"|(?P<bad>.)"
)


def tokenize(src: str) -> tuple[list[Tok], list[Issue]]:
    toks: list[Tok] = []
    issues: list[Issue] = []
    i, line, n = 0, 1, len(src)
    while i < n:
        if src.startswith("(*", i):            # block comment, nesting allowed
            depth, j, start = 1, i + 2, line
            while j < n and depth:
                if src.startswith("(*", j):
                    depth, j = depth + 1, j + 2
                elif src.startswith("*)", j):
                    depth, j = depth - 1, j + 2
                else:
                    if src[j] == "\n":
                        line += 1
                    j += 1
            if depth:
                issues.append(Issue("error", "ST-COMMENT", "Comment '(*' never closed with '*)'", line=start))
            i = j
            continue
        m = _TOKEN.match(src, i)
        kind = m.lastgroup
        text = m.group()
        if kind == "nl":
            line += 1
        elif kind in ("id", "num", "op", "lit"):
            toks.append(Tok(kind, text, line))
        elif kind == "bad":
            issues.append(Issue("warning", "ST-CHAR", f"Unexpected character {text!r}", line=line))
        i = m.end()
    return toks, issues


@dataclass
class DutInfo:
    types: set[str] = field(default_factory=set)
    values: set[str] = field(default_factory=set)


def parse_dut(src: str) -> DutInfo | None:
    """TYPE Name : ( A := 0, B := 1 ); END_TYPE  -> names and enum values. None if not a DUT."""
    toks, _ = tokenize(src)
    if not toks or toks[0].text.upper() != "TYPE":
        return None
    info = DutInfo()
    i = 1
    while i < len(toks):
        t = toks[i]
        if t.kind == "id" and i + 1 < len(toks) and toks[i + 1].text == ":" and t.text.upper() != "END_TYPE":
            info.types.add(t.text)
            if i + 2 < len(toks) and toks[i + 2].text == "(":
                j = i + 3
                while j < len(toks) and toks[j].text != ")":
                    if toks[j].kind == "id" and toks[j - 1].text in ("(", ","):
                        info.values.add(toks[j].text)
                    j += 1
                i = j
        i += 1
    return info


@dataclass
class StResult:
    issues: list[Issue] = field(default_factory=list)
    used: set[str] = field(default_factory=set)          # declared names referenced (upper)
    assigned: dict[str, int] = field(default_factory=dict)  # name(upper) -> first line written
    t_devices: dict[str, int] = field(default_factory=dict)  # T devices used literally -> line
    offblock: tuple[int, int] | None = None


def check_body(src: str, declared: dict[str, object], dut: DutInfo | None = None, *,
               file: str = "", y_outputs: set[str] | None = None, is_fb: bool = False) -> StResult:
    """declared: NAME(upper) -> Var (or anything). y_outputs: upper names of tags on Y addresses."""
    dut = dut or DutInfo()
    res = StResult()
    toks, res.issues = tokenize(src)
    for iss in res.issues:
        iss.file = file
    dtypes = {t.upper() for t in dut.types}
    dvalues = {v.upper() for v in dut.values}
    names_for_hint = [str(getattr(v, "name", k)) for k, v in declared.items()]
    reported: set[str] = set()
    paren = 0
    block = 0
    stack: list[tuple[str, int, int]] = []      # (keyword, line, token index)
    off_start = None

    def issue(sev, code, msg, line):
        res.issues.append(Issue(sev, code, msg, file, line))

    for k, t in enumerate(toks):
        prev = toks[k - 1] if k else None
        nxt = toks[k + 1] if k + 1 < len(toks) else None
        if t.kind == "op":
            if t.text == "(":
                paren += 1
            elif t.text == ")":
                paren = max(0, paren - 1)
            continue
        if t.kind != "id":
            continue
        up = t.text.upper()

        if up in BLOCK_OPEN and not (prev and prev.text == "."):
            # off-block: IF <...AllOutputsOff> THEN
            if up == "IF" and nxt and nxt.kind == "id" and "ALLOUTPUTSOFF" in nxt.text.upper() \
                    and k + 2 < len(toks) and toks[k + 2].text.upper() == "THEN":
                off_start = (len(stack), t.line)
            stack.append((up, t.line, k))
            block += 1
            continue
        if up in BLOCK_CLOSE:
            if stack:
                stack.pop()
            block = max(0, block - 1)
            if off_start and len(stack) == off_start[0] and up == "END_IF" and res.offblock is None:
                res.offblock = (off_start[1], t.line)
            continue
        if up in KEYWORDS:
            continue
        if prev and prev.text == ".":          # member: FB.q_x, E_mode.MODE_AUTO
            continue
        if paren and nxt and nxt.text in (":=", "=>"):   # named FB argument
            continue

        # Delta devices: X1.6, D800.3, M216, T0, SM402
        if A.is_device_name(t.text):
            dev = t.text.upper()
            text = dev
            if nxt and nxt.text == "." and k + 2 < len(toks) and toks[k + 2].kind == "num":
                text = f"{dev}.{toks[k + 2].text}"
            if dev[0] in "XY" and "." not in text:
                issue("error", "ST-DEVICE", f"{dev} needs a bit number ({dev}.0 ~ {dev}.15)", t.line)
            else:
                try:
                    A.parse(text)
                except A.AddressError as e:
                    issue("error", "ST-DEVICE", str(e), t.line)
            if dev in CLOCK_SM:
                issue("warning", "ST-SM-CLOCK", f"{dev} is a clock pulse on the AS series - never use it as a reset", t.line)
            if re.fullmatch(r"T\d+", dev):
                res.t_devices.setdefault(dev, t.line)
            if dev.startswith("X") and nxt and nxt.text == "." and k + 3 < len(toks) and toks[k + 3].text == ":=" and not paren:
                issue("warning", "ST-WRITE-X", f"{text} is a physical input - writing it does nothing useful", t.line)
            continue

        if up in declared:
            res.used.add(up)
            target = (nxt and nxt.text == ":=" and not paren) or (prev and prev.text == "=>")
            if target:
                res.assigned.setdefault(up, t.line)
            continue
        if up in dtypes or up in dvalues:
            continue

        is_call = nxt is not None and nxt.text == "("
        if is_call and (up in INSTRUCTIONS or up in IEC_FUNCS or re.fullmatch(r"\w+_TO_\w+", up)
                        or (up.startswith("D") and up[1:] in INSTRUCTIONS)):   # 32-bit form, e.g. DPLSVC, DMOV
            if up == "TMR" and block == 0:
                issue("warning", "ST-TMR-UNCOND", "TMR called on every scan - it times all the time. Put it inside an IF that runs only while timing", t.line)
            continue
        if up in reported:
            continue
        reported.add(up)
        close = difflib.get_close_matches(t.text, names_for_hint, n=1, cutoff=0.8)
        hint = f" - did you mean '{close[0]}'?" if close else " - add it to a variable table (CSV) and import it"
        what = "Unknown function / FB instance" if is_call else "Undeclared"
        issue("error", "ST-UNDECLARED", f"{what} '{t.text}'{hint}", t.line)

    if stack:
        kw, line, _ = stack[-1]
        issue("error", "ST-BLOCK", f"{kw} opened here is never closed (END_{kw} missing)", line)

    # all-outputs-off block: every Y output written in the program must be switched off in it
    # Exempt: outputs only ever set FALSE (held off), and indicator lamps,
    # which must keep showing state (e.g. the tripped lamp during an E-stop).
    if y_outputs and res.offblock:
        a, b = res.offblock
        in_block = {n for n, _, _ in _assignments(toks, a, b)}
        written: dict[str, int] = {}
        live: set[str] = set()
        for n, ln, const_off in _assignments(toks, 0, 10**9):
            written.setdefault(n, ln)
            if not const_off:
                live.add(n)
        for name, ln in sorted(written.items()):
            if name in y_outputs and name not in in_block and name in live and not LAMP.search(name):
                issue("warning", "ST-OFFBLOCK", f"Output '{_orig(declared, name)}' is written (line {ln}) but not switched off in the all-outputs-off block (lines {a}-{b})", a)
        seen_after: set[tuple[str, int]] = set()
        for name, ln, const_off in _assignments(toks, b + 1, 10**9):
            if name in y_outputs and not const_off and (name, ln) not in seen_after and not LAMP.search(name):
                seen_after.add((name, ln))
                issue("warning", "ST-AFTER-OFFBLOCK", f"Output '{_orig(declared, name)}' is written after the all-outputs-off block (line {b}) - make sure it can't switch on while outputs are meant to be off", ln)
    return res


def _orig(declared, up):
    v = declared.get(up)
    return getattr(v, "name", up)


def _assignments(toks: list[Tok], from_line: int, to_line: int):
    paren = 0
    for k, t in enumerate(toks):
        if t.text == "(":
            paren += 1
        elif t.text == ")":
            paren = max(0, paren - 1)
        if not (from_line <= t.line <= to_line) or t.kind != "id":
            continue
        nxt = toks[k + 1] if k + 1 < len(toks) else None
        prev = toks[k - 1] if k else None
        if nxt and nxt.text == ":=" and paren == 0 and not (prev and prev.text == "."):
            const_off = (k + 3 < len(toks) and toks[k + 2].text.upper() == "FALSE" and toks[k + 3].text == ";")
            yield t.text.upper(), t.line, const_off
        elif prev and prev.text == "=>":
            yield t.text.upper(), t.line, False
