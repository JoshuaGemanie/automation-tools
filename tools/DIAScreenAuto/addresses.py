"""DIADesigner variables -> DIAScreen addresses for a screen's tracking CSV (<screen>_addresses.csv, written by
StitchtoDIA's stitch2table.py). Pure: no DIAScreen needed. See StitchtoDIA docs/design-addresses.md.

The tracking CSV: Row, Element, Type, What, Source, Uses (Write / Read / Write+Read / -), Kind (bit / word / -),
Placeholder, Variable (the user's), Address, In screen, Status. Any header order is kept as read.
"""
import csv
import io
import re
from pathlib import Path

BIT_DEVICES = {"X", "Y", "M", "SM", "S"}
WORD_DEVICES = {"D", "SR", "W", "HC"}
_DEV = re.compile(r"^([A-Z]+)(\d+)(\.\d+)?$")


def _text(path: Path) -> str:
    raw = Path(path).read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")                 # saved by Excel on Windows


def read_variables(paths):
    """{identifier lower-cased: {name, address, type, file, problem}} from DIADesigner variable exports
    (Class, Identifiers, Address, Type, Initial Value, Comment), plus the list of problems (a name in two files
    with different addresses)."""
    out, problems = {}, []
    for p in paths:
        p = Path(p)
        text = _text(p)
        head = text.splitlines()[0] if text else ""
        rows = list(csv.DictReader(io.StringIO(text), delimiter=";" if head.count(";") > head.count(",") else ","))
        if not rows or "Identifiers" not in rows[0]:
            raise SystemExit(f"{p}: not a DIADesigner variables export (no Identifiers column)")
        for r in rows:
            name = (r.get("Identifiers") or "").strip()
            if not name:
                continue
            v = dict(name=name, address=(r.get("Address") or "").strip(), type=(r.get("Type") or "").strip(),
                     file=p.name, problem="")
            old = out.get(name.lower())
            if old and old["address"] != v["address"]:
                msg = f"{name}: {old['address'] or '(none)'} in {old['file']}, {v['address'] or '(none)'} in {p.name}"
                problems.append(msg)
                old["problem"] = f"{msg}: use one address"
                continue
            out.setdefault(name.lower(), v)
    return out, problems


def _split(addr):
    """('{Link}2@' or '2@' or '', device): the link/station part as typed, and the device after it."""
    a = (addr or "").strip()
    cut = a.rfind("@") + 1 or a.rfind("}") + 1
    return a[:cut], a[cut:].strip()


def delta_address(addr):
    """(address DIAScreen takes, problem). Delta form as is; IEC %IXa.b -> Xa.b, %QXa.b -> Ya.b. A typed
    {Link}station@ part keeps its case (DIAScreen's link names are case-sensitive)."""
    pre, a = _split(addr)
    a = a.upper()
    if not a:
        return "", "no address in DIADesigner: give the variable an address there"
    m = re.match(r"^%([IQ])X(\d+)\.(\d+)$", a)
    if m:
        return f"{pre}{'X' if m.group(1) == 'I' else 'Y'}{m.group(2)}.{m.group(3)}", ""
    if a.startswith("%"):
        return "", f"IEC address {a}: give the Delta address (X, Y, M, D ...)"
    return pre + a, ""


def kind_of(var_type):
    return "bit" if var_type.strip().upper() == "BOOL" else "word"


def address_kind(addr):
    """'bit', 'word' or 'either' (T/C, $n, unknown devices); a {Link}station@ part is skipped."""
    a = _split(addr)[1].upper()
    if a.startswith("$"):
        return "bit" if "." in a else "either"
    m = _DEV.match(a)
    if not m:
        return "either"
    if m.group(3):
        return "bit"
    if m.group(1) in BIT_DEVICES:
        return "bit"
    return "word" if m.group(1) in WORD_DEVICES else "either"


def target(row):
    """The address the element should have: Address, else its Placeholder."""
    return (row.get("Address") or "").strip() or (row.get("Placeholder") or "").strip()


def _check(row, addr, label):
    """Problem text for putting `addr` into this row, or ''."""
    kind, uses = row["Kind"], row["Uses"]
    ak = address_kind(addr)
    if ak not in (kind, "either"):
        return f"{label}{addr} is a {ak} address but this {row['Type']} needs a {kind}"
    if "Write" in uses and _split(addr)[1].upper().startswith("X"):
        return (f"{label}{addr} is a PLC input: an HMI button can't write it (give the HMI an M copy of it in "
                "DIADesigner)")
    return ""


PLACEHOLDER = re.compile(r"^\$\d+(\.\d{1,2})?$")


def screen_value(row, variables):
    """What 'In screen' must say once the row is done: the address, plus the Numeric Display's data size when
    its variable needs one other than DIAScreen's default (so a type change is typed again)."""
    v = variables.get((row.get("Variable") or "").strip().lower())
    size = data_size(v["type"]) if v and row.get("Type") == "Numeric Display" else None
    return target(row) + (f" ({size[0]}, {size[1]})" if size and size != DEFAULT_SIZE else "")


def is_problem(status):
    return (status or "").split(";")[0] not in ("set", "to set", "placeholder", "-")


def done_status(row, variables):
    """Status once the row's address is in the screen: 'set', plus the data size a Numeric Display got, or for
    another word element (a slider) the data type to check by hand."""
    v = variables.get((row.get("Variable") or "").strip().lower())
    size = data_size(v["type"]) if v else None
    if size and row.get("Type") == "Numeric Display":
        return f"set; {size[0]}, {size[1]}"
    if size and size != DEFAULT_SIZE:
        return f"set; check its data type by hand: {size[0]}, {size[1]} ({v['type']})"
    return "set"


def resolve(track, variables):
    """Copies of the rows, in the order given, with Address, From and Status filled from `variables`."""
    out = []
    for r in track:
        r = dict(r)
        r.setdefault("From", "")
        out.append(r)
        if r["Uses"] == "-":
            r["Status"] = "-"
            continue
        var = (r.get("Variable") or "").strip()
        if not var and r["From"]:            # the variable was cleared: its address goes, the placeholder is back
            r["Address"] = r["From"] = ""
        problem = ""
        ph = (r.get("Placeholder") or "").strip()
        if ph and not PLACEHOLDER.match(ph):
            problem = f"Placeholder '{ph}' was changed (by Excel?): rerun stitch2table.py to restore it"
        elif var:
            v = variables.get(var.lower())
            if v is None:
                problem = f"{var} is not in the variables files"
            elif v.get("problem"):
                problem = v["problem"]
            else:
                addr, problem = delta_address(v["address"])
                if not problem and kind_of(v["type"]) != r["Kind"]:
                    problem = f"{var} is a {v['type']} ({kind_of(v['type'])}) but this {r['Type']} needs a {r['Kind']}"
                problem = problem or _check(r, addr, f"{var}: ")
                r["Address"] = "" if problem else addr
                r["From"] = "" if problem else var
        elif (r.get("Address") or "").strip():
            addr, problem = delta_address(r["Address"])
            problem = problem or _check(r, addr, "")
            if not problem:
                r["Address"] = addr
        if problem:
            r["Address"] = "" if var else r["Address"]
            r["Status"] = problem
        else:
            r["Status"] = (done_status(r, variables) if screen_value(r, variables) == (r.get("In screen") or "").strip()
                           else "to set")
    return out


def read_tracking(path):
    """The tracking CSV, also as Excel saves it (cp1252, ';' separators on comma-decimal locales)."""
    text = _text(path)
    head = text.splitlines()[0] if text else ""
    return list(csv.DictReader(io.StringIO(text), delimiter=";" if head.count(";") > head.count(",") else ","))


def save_tracking(path, rows, note=""):
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    except PermissionError:
        raise SystemExit(f"{path} is open in Excel: close it and run again{note}") from None


def update_table(table, track):
    """Write each row's target address into the build table's Write/Read Address cells (per Uses)."""
    from openpyxl import load_workbook
    wb = load_workbook(table)
    ws = wb["Screen"] if "Screen" in wb.sheetnames else wb.active
    head = {str(c.value).strip().lower(): c.column for c in ws[1] if c.value}
    cols = {"Write": head.get("write address"), "Read": head.get("read address")}
    by_source = {}
    if head.get("source"):                   # rows found by Source: a row deleted by hand shifts the others
        for n in range(2, ws.max_row + 1):
            by_source[str(ws.cell(row=n, column=head["source"]).value or "").strip()] = n
    for r in track:
        if r["Uses"] == "-" or is_problem(r.get("Status")):   # a problem row: the screen keeps what it had
            continue
        n = by_source.get(r["Source"]) if by_source else (int(r["Row"]) if str(r.get("Row", "")).strip() else None)
        if n is None:
            continue
        for part in r["Uses"].split("+"):
            if cols.get(part):
                ws.cell(row=n, column=cols[part], value=target(r))
    try:
        wb.save(table)
    except PermissionError:
        raise SystemExit(f"{table} is open in Excel: close it and run again") from None


def tracking_path(table):
    """x_table.xlsx -> x_addresses.csv (stitch2table writes both side by side)."""
    table = Path(table)
    return table.with_name(table.name.replace("_table.xlsx", "").replace(table.suffix, "") + "_addresses.csv")


def record_element(table, source, sid):
    """Write DIAScreen's name of the element built for the table row with this Source into the tracking CSV,
    and empty its 'In screen' (the build typed the table's address; set_addresses checks it again). False if
    there is no tracking CSV or no such row; a CSV open in Excel only gives a warning (the build carries on)."""
    p = tracking_path(table)
    if not p.exists():
        return False
    rows = read_tracking(p)
    hit = [r for r in rows if r.get("Source", "").strip() == str(source).strip()]
    if not hit or not str(source).strip():
        return False
    hit[0]["Element"] = sid
    hit[0]["In screen"] = ""
    try:
        save_tracking(p, rows)
    except SystemExit as ex:
        print(f"  ! {ex} (element {sid} of {source} not recorded: run set_addresses.py --find later)")
        return False
    return True


DEFAULT_SIZE = ("Word", "Unsigned Decimal")          # a new Numeric Display's Detail dialog
DATA_SIZE = {"INT": ("Word", "Signed Decimal"), "UINT": ("Word", "Unsigned Decimal"),
             "WORD": ("Word", "Unsigned Decimal"), "DINT": ("Double Word", "Signed Decimal"),
             "UDINT": ("Double Word", "Unsigned Decimal"), "DWORD": ("Double Word", "Unsigned Decimal"),
             "REAL": ("Double Word", "Floating"), "LINT": ("Quad Word", "Signed Decimal"),
             "ULINT": ("Quad Word", "Unsigned Decimal"), "LWORD": ("Quad Word", "Unsigned Decimal"),
             "LREAL": ("Quad Word", "Floating")}


def data_size(var_type):
    """(Data Type, Data Format) of a Numeric Display's Detail dialog for a DIADesigner type; None for BOOL or an
    unknown type (left as DIAScreen has it). Floating is offered only for Double/Quad Word (probed 2026-11-26)."""
    return DATA_SIZE.get((var_type or "").strip().upper())
