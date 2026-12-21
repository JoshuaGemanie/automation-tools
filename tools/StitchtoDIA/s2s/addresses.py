"""The tracking CSV <screen>_addresses.csv: one row per table row, saying which address rows the element uses,
the placeholder internal address it is built with, and (filled by the user and DIAScreenAuto's set_addresses.py)
the DIADesigner variable, its address and whether that address is in the screen. See docs/design-addresses.md.
"""
import csv
import io
import math
from pathlib import Path

from s2s.table import _box, _display_type, _inside

TRACK_COLUMNS = ["Row", "Element", "Type", "What", "Source", "Uses", "Kind", "Placeholder", "Variable", "Address",
                 "From", "In screen", "Status"]
USES = {"Momentary": ("Write", "bit"), "Toggle": ("Write", "bit"), "Set": ("Write", "bit"),
        "Reset": ("Write", "bit"), "Maintained": ("Write", "bit"),
        "State Graphic": ("Read", "bit"), "Simple Indicator": ("Read", "bit"),
        "Numeric Display": ("Read", "word"), "Slider": ("Write+Read", "word")}
KEEP = ("Element", "Variable", "Address", "From", "In screen", "Status")
# From: the variable an Address was resolved from (set_addresses.py), so clearing the Variable can revert it   # cells a rerun of stitch2table keeps
BIT_WORD, WORD = 1000, 2000                                         # placeholders: $1000.0 ..., $2000 ...


def uses(type_):
    """(Uses, Kind) for a table Type: which address rows the program sets, and bit or word."""
    return USES.get(type_.split(":")[-1].strip(), ("-", "-"))


def place_holders(rows, bit_word=BIT_WORD, word=WORD):
    """One internal address per row, in table order: bits $1000.0 .. $1000.15, $1001.0 ...; words $2000 ..."""
    out, bits, words = [], 0, 0
    for r in rows:
        kind = uses(r["Type"])[1]
        if kind == "bit":
            out.append(f"${bit_word + bits // 16}.{bits % 16}")
            bits += 1
        elif kind == "word":
            out.append(f"${word + words}")
            words += 1
        else:
            out.append("")
    return out


def add_placeholders(rows, track=None):
    """Put each row's address into its Write Address and/or Read Address cells (the build types them): the
    tracking CSV's Address when it has one (`track`, by Source), else the placeholder."""
    have = {t["Source"]: (t.get("Address") or "").strip() for t in (track or [])}
    for r, ph in zip(rows, place_holders(rows)):
        ph = have.get(r.get("Source", "")) or ph
        u = uses(r["Type"])[0]
        if "Write" in u:
            r["Write Address"] = ph
        if "Read" in u:
            r["Read Address"] = ph


def _gap(a, b):
    dx = max(0, a[0] - (b[0] + b[2]), b[0] - (a[0] + a[2]))
    dy = max(0, a[1] - (b[1] + b[3]), b[1] - (a[1] + a[3]))
    return math.hypot(dx, dy)


def what(row, elements, texts):
    """What the user sees: a button's own text, else the nearest plain label (no number, %, clock or date) in
    the smallest panel holding the element; "" if none."""
    sid = row["Source"].split()[0]
    e = next((e for e in elements if e["id"] == sid), None)
    if e is not None and e["kind"] == "button" and (e.get("text") or "").strip():
        return e["text"].strip()
    box = (int(row["X"]), int(row["Y"]), int(row["Width"]), int(row["Height"]))
    panels = [_box(p) for p in elements if p["kind"] == "panel" and _inside(box, _box(p))]
    panel = min(panels, key=lambda p: p[2] * p[3], default=None)
    labels = [t for t in texts if (t.get("text") or "").strip() and not _display_type(t["text"])
              and (panel is None or _inside(_box(t), panel))]
    best = min(labels, key=lambda t: _gap(box, _box(t)), default=None)
    return best["text"].strip() if best else ""


def tracking_rows(rows, elements, texts, old=None):
    """The tracking CSV rows for a table. `old` (a previous CSV, any row order) keeps its KEEP cells by Source."""
    before = {o["Source"]: o for o in (old or [])}
    out = []
    for n, (r, ph) in enumerate(zip(rows, place_holders(rows)), start=2):   # n = the row number in Excel
        u, kind = uses(r["Type"])
        t = dict.fromkeys(TRACK_COLUMNS, "")
        t.update(Row=n, Type=r["Type"].split(":")[-1], What=what(r, elements, texts), Source=r["Source"],
                 Uses=u, Kind=kind, Placeholder=ph, Status="placeholder" if u != "-" else "-")
        if r["Source"] in before:
            t.update({k: before[r["Source"]].get(k, "") or t[k] for k in KEEP})
        out.append(t)
    return out


def read_tracking(path: Path):
    """The tracking CSV, also as Excel saves it (cp1252, ';' separators on comma-decimal locales)."""
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    head = text.splitlines()[0] if text else ""
    return list(csv.DictReader(io.StringIO(text), delimiter=";" if head.count(";") > head.count(",") else ","))


def write_tracking(path: Path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=TRACK_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
