"""Build a screen's elements in a .dpa file from a StitchtoDIA slim table, with NO mouse (DIAScreen closed).

Each table row becomes a copy of a template element that already sits on a template screen (built once by hand or
by build_screen.py): Time Display, Momentary, Goto Screen, Numeric Display, Numeric Entry, State Graphic lamp
(grey/green and grey/red). The copy gets the row's position, size, address or DIA tag, id and description.

    python clone_from_table.py in.dpa out.dpa --tpl-screen 1 --tpl-ids time=1,mom=2,goto=7,nd=8,ne=10,lg=5,lr=6 \
        --keep 1,11 --link EtherLink1 --tags <DiaTag.xml or folder> \
        --screen 1=home/home_slim.xlsx:home/home_addresses.csv  --screen 8=...  [--skip-time-rows] [--dry-run]

--keep: element ids on the template screen that stay (the other ids on it are template copies and are deleted
after use). Tag names come from the Variable column of <screen>_addresses.csv (matched on Source); the DIA tag's
table is looked up in --tags. REAL tags (rSilo*Weight, Setpoint*) get 2-word float format.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dpa_file import Dpa                                       # noqa: E402
from dpa_cli import Project, key, set_key, wtext, load_dia_tags   # noqa: E402

NAV = {"nav-home": 1, "nav-material": 8, "nav-setpoint": 9, "nav-valves": 10, "nav-alarms": 11,
       "btn-alarm-history": 12, "nav-alarms-back": 11}
NAMES = {1: "Silo_Home", 8: "Silo_Material", 9: "Silo_Setpoints", 10: "Silo_Valves", 11: "Silo_Alarms",
         12: "Silo_History"}
REAL = {"weight": dict(MemLen=2, MemFmt=5, IntNum=3, DotNum=1),
        "setpoint": dict(MemLen=2, MemFmt=5, IntNum=5, DotNum=2, MinValue="0.00", MaxValue="95.00")}


def rows(xlsx):
    import openpyxl
    ws = openpyxl.load_workbook(xlsx).worksheets[0]
    h = [c.value for c in ws[1]]
    for r in list(ws.iter_rows(min_row=2, values_only=True)):
        if r[0]:
            yield dict(zip(h, r))


def tag_by_source(csv_path):
    out = {}
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("Variable") and r.get("Source"):
                out[r["Source"]] = r["Variable"]
    return out


def put(block, k, v):
    """Set Key=value on a block that has it (no X/Y picture shift)."""
    return re.sub(r"\r\n%s=[^\r\n]*\r\n" % re.escape(k), f"\r\n{k}={v}\r\n", block, count=1)


def describe(block, nid):
    m = re.search(r"\r\nwDescTextLen0=(\d+)\r\n", block)
    n = int(m.group(1))
    old = block[m.end():m.end() + n].encode("latin-1").decode("utf-16-le").rstrip("\0")
    nd = wtext(re.sub(r"_\d+$", "", old) + f"_{nid:03d}")
    return block[:m.start()] + f"\r\nwDescTextLen0={len(nd)}\r\n" + nd + block[m.end() + n:]


def build(tpl, nid, r, link, tags_by_name, tag):
    x, y, w, h = (int(r[k]) for k in ("X", "Y", "Width", "Height"))
    b = tpl
    b = set_key(b, "X", x)
    b = set_key(b, "Y", y)
    b = put(b, "Width", w)
    b = put(b, "Height", h)
    b = re.sub(r"\r\nPictureWidth=\d+\r\n", f"\r\nPictureWidth={w}\r\n", b)
    b = re.sub(r"\r\nPictureHeight=\d+\r\n", f"\r\nPictureHeight={h}\r\n", b)
    b = re.sub(r"\r\nnPartsID=\d+\r\n", f"\r\nnPartsID={nid}\r\n", b, count=1)
    b = describe(b, nid)

    def adr(a):
        if tag:
            return f"DIA_TAG@{{{link}}}1.{tags_by_name[tag]}.{tag}"
        a = str(a).strip()
        return a if a.startswith("$") else f"{{{link}}}1@{a}"

    for k, col in (("ReadVar", "Read Address"), ("WriteVar", "Write Address")):
        if key(b, k) is not None:
            a = r.get(col) or r.get("Read Address") or r.get("Write Address")
            if a:
                b = put(b, k, adr(a))
    if tag and re.search(r"(?i)weight", tag):
        for k, v in REAL["weight"].items():
            b = put(b, k, v) if key(b, k) is not None else b
    if tag and re.match(r"(?i)setpoint", tag):
        for k, v in REAL["setpoint"].items():
            b = put(b, k, v) if key(b, k) is not None else b
    return b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--tpl-screen", type=int, default=1)
    ap.add_argument("--tpl-ids", default="time=1,mom=2,goto=7,nd=8,ne=10,lg=5,lr=6")
    ap.add_argument("--keep", default="1,11")
    ap.add_argument("--link", required=True)
    ap.add_argument("--tags", required=True)
    ap.add_argument("--screen", action="append", required=True, help="N=slim.xlsx:addresses.csv")
    ap.add_argument("--skip-sources", default="", help="comma list of Source prefixes to skip (e.g. T10,T14)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    tags_by_name = {n: t for t, n, _ in load_dia_tags(a.tags)}
    d = Dpa.load(a.inp)
    p = Project(d)
    t = d.text
    ids = {k: v for k, v in (x.split("=") for x in a.tpl_ids.split(","))}
    tb = {key(t[x:y], "nPartsID"): t[x:y] for x, y in p.screen(a.tpl_screen)["elements"]}
    tpl = {k: tb[v] for k, v in ids.items()}
    keep = set(a.keep.split(","))
    skip = tuple(s for s in a.skip_sources.split(",") if s)

    # 1. drop the template copies from the template screen (their text is already saved)
    s = p.screen(a.tpl_screen)
    cut = [(x, y) for x, y in s["elements"] if key(t[x:y], "nPartsID") not in keep]
    for x, y in sorted(cut, reverse=True):
        t = t[:x] + t[y:]
    d.text = t
    print(f"screen {a.tpl_screen}: removed {len(cut)} template elements")

    # 2. one screen at a time: re-parse, append the clones after the last element
    for spec in a.screen:
        sid_s, files = spec.split("=", 1)
        sid = int(sid_s)
        xlsx, csvp = files.split(":", 1) if files.count(":") == 1 else (files.rsplit(":", 1))
        tag_of = tag_by_source(csvp)
        p = Project(d)
        sc = p.screen(sid)
        t = d.text
        used = [int(key(t[x:y], "nPartsID")) for x, y in sc["elements"]]
        nid = max(used, default=0)
        out = []
        for r in rows(xlsx):
            src = str(r.get("Source") or "")
            if src.startswith(skip):
                print(f"  screen {sid}: skipped {src}")
                continue
            typ = str(r["Type"]).split(">")[-1].split(":")[-1].strip()
            if sid == a.tpl_screen and typ == "Time Display":
                continue                      # the kept Time Display already sits on the template screen
            if typ == "Time Display":
                k = "time"
            elif typ == "Momentary":
                k = "mom"
            elif typ == "Goto Screen":
                k = "goto"
            elif typ == "Numeric Display":
                k = "nd"
            elif typ == "Numeric Entry":
                k = "ne"
            elif typ == "State Graphic":
                k = "lr" if "red" in str(r.get("Picture 1") or "") else "lg"
            else:
                sys.exit(f"screen {sid}: no template for type {r['Type']!r}")
            nid += 1
            tag = tag_of.get(src)
            if tag and tag not in tags_by_name:
                print(f"  screen {sid}: tag {tag} not in the DIA Tag file: using its address")
                tag = None
            b = build(tpl[k], nid, r, a.link, tags_by_name, tag)
            if k == "goto":
                name = next((v for n, v in NAV.items() if n in src), None)
                if name is None:
                    sys.exit(f"screen {sid}: no target for {src!r}")
                b = put(b, "GoToScreenName", NAMES[name])
                b = put(b, "GoToScreenID", name)
            out.append(b)
            print(f"  screen {sid}: #{nid} {k:5} {src[:28]:28} at {r['X']},{r['Y']} {tag or r.get('Write Address') or r.get('Read Address') or ''}")
        end = max(e for _, e in sc["elements"])
        d.text = t[:end] + "".join(out) + t[end:]

    # 3. screen names
    for sid, name in NAMES.items():
        p = Project(d)
        sc = p.screen(sid)
        seg = d.text[sc["start"]:sc["end"]]
        m = re.search(r"\r\nID=%d\r\nwTextLen=(\d+)\r\n" % sid, seg)
        n = int(m.group(1))
        nw = wtext(name)
        seg = seg[:m.start()] + f"\r\nID={sid}\r\nwTextLen={len(nw)}\r\n" + nw + seg[m.end() + n:]
        m = re.search(r"\r\nwScreenDESCTextLen000=(\d+)\r\n", seg)      # the name DIAScreen's tree and Properties show
        seg = seg[:m.start()] + f"\r\nwScreenDESCTextLen000={len(nw)}\r\n" + nw + seg[m.end() + int(m.group(1)):]
        d.text = d.text[:sc["start"]] + seg + d.text[sc["end"]:]
    print("screens renamed:", NAMES)

    if a.dry_run:
        print("dry run: nothing written")
        return
    d.save(a.out)
    print("written", a.out)


if __name__ == "__main__":
    main()
