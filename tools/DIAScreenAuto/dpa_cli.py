"""Work on DIAScreen projects (.dpa) without the DIAScreen GUI. Built on dpa_file.py.

Always write to a NEW file and open it in DIAScreen once (then compile) before using it.

    python dpa_cli.py list        project.dpa [--screen 6]
    python dpa_cli.py check       project.dpa PLC_FOLDER [-o report.md] [--hmi-prefix hmi_]
    python dpa_cli.py replace     in.dpa out.dpa M400=X0.0 [D2=D41 ...] [--screens 6-19] [--key ReadVar]
                                  [--type 7/1] [--at 830,550] [--dry-run]
    python dpa_cli.py copy-screen in.dpa out.dpa --from 6 --to 15 --name "Checkweigher Feed"
                                  [--replace Y0.11=Y1.0 ...] [--delete 9,18] [--set 1:X=443 ...] [--dry-run]
    python dpa_cli.py compare     a.dpa b.dpa [--screens 15-19]
    python dpa_cli.py set-addresses in.dpa out.dpa <screen>_addresses.csv --screen 2 --link EtherLink2_1
                                  [--variables GVL_HMI.csv OUTPUTS.CSV ...] [--dry-run]

Addresses are written without the link prefix (M400, X0.0, D41); the element's own link/station prefix
({EtherLink2_1}1@) is kept. Exit code 1 = `check` found problems or `compare` found differences.

    python dpa_cli.py pictures    project.dpa
    python dpa_cli.py set-picture in.dpa out.dpa --screen 10 --element 22 --state 1 --png pic.png [--transparent]
    python dpa_cli.py prune-pictures in.dpa out.dpa
    python dpa_cli.py set-level   in.dpa out.dpa --screen 1 --elements 21,22 --level 3

Pictures (dpa_pictures.py): PNGs can be added as raw DIB records and set on a state (2026-12-17). SVG backgrounds
are still encoded: copy-screen reuses pictures already in the project; swap an SVG background with set_pictures.py.
"""
import argparse
import csv
import difflib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dpa_file import Dpa  # noqa: E402
import dpa_pictures  # noqa: E402

TYPE_NAMES = {("1", "3"): "Momentary", ("1", "10"): "Goto Screen", ("5", "4"): "Time Display",
              ("6", "1"): "Numeric Entry", ("7", "1"): "State Graphic"}
SCREEN_PARTS = ("Screen", "AuxKeyElement", "Element", "State")
HDR = re.compile(r"\r\n\[([A-Za-z ]+)\](?=\r\n)")  # lookahead: headers can share a CRLF


# ------------------------------------------------------------------ project model
class Project:
    """Screens and elements of a decoded .dpa body, as (start, end) ranges into d.text."""

    def __init__(self, d: Dpa):
        self.d = d
        self.parse()

    def parse(self):
        t = self.d.text
        heads = [(m.start(), m.group(1)) for m in HDR.finditer(t)]
        scr = [p for p, n in heads if n == "Screen"]
        if not scr:
            raise ValueError("no [Screen] sections")
        after = [p for p, n in heads if p > scr[-1] and n not in SCREEN_PARTS]
        self.region_end = after[0] if after else len(t)
        self.screens = []   # dicts: id, name, start, end, elements [(start, end)]
        for i, s in enumerate(scr):
            e = scr[i + 1] if i + 1 < len(scr) else self.region_end
            chunk = t[s:e]
            sid = int(re.search(r"\r\nID=(\d+)\r\n", chunk).group(1))
            els = [s + m.start() for m in re.finditer(r"\r\n\[Element\](?=\r\n)", chunk)]
            ranges = [(a, els[j + 1] if j + 1 < len(els) else e) for j, a in enumerate(els)]
            self.screens.append({"id": sid, "name": self.d.get_wtext("wTextLen", s, e), "start": s, "end": e,
                                 "elements": ranges})

    def screen(self, sid):
        for s in self.screens:
            if s["id"] == sid:
                return s
        raise SystemExit(f"screen {sid} not found (have {[s['id'] for s in self.screens]})")


def key(block, k):
    m = re.search(r"\r\n%s=([^\r\n]*)" % re.escape(k), block)
    return m.group(1) if m else None


def el_type(block):
    tp = (key(block, "Type"), key(block, "SubType"))
    return TYPE_NAMES.get(tp, f"type {tp[0]}/{tp[1]}")


def el_desc(d, block):
    m = re.search(r"\r\nwDescTextLen0=(\d+)\r\n", block)
    if not m:
        return ""
    return block[m.end():m.end() + int(m.group(1))].encode("latin-1").decode("utf-16-le").rstrip("\0")


def short(addr):
    """'{EtherLink2_1}1@M400' -> 'M400'; 'DIA_TAG@{EtherLink2_1}1.Table.hmi_x' -> 'tag:hmi_x'; '$300' stays."""
    if addr and addr.startswith("DIA_TAG@"):
        return "tag:" + addr.rsplit(".", 1)[1]
    return addr.split("@", 1)[1] if addr and "@" in addr else addr


def addresses(block):
    """[(key, full value)] for every PLC address or DIA Tag reference in an element (ReadVar, WriteVar, ...)."""
    return re.findall(r"\r\n(\w+)=(\{[^}\r\n]+\}\d+@[^\r\n]+|DIA_TAG@\{[^}\r\n]+\}[^\r\n]+)", block)


def parse_range(text):
    """'6-13,15' -> {6..13, 15}; None -> None."""
    if not text:
        return None
    out = set()
    for part in text.split(","):
        a, _, b = part.partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


def parse_pairs(items):
    pairs = {}
    for it in items or []:
        if "=" not in it:
            raise SystemExit(f"expected OLD=NEW, got {it!r}")
        a, b = it.split("=", 1)
        pairs[a.strip()] = b.strip()
    return pairs


def wtext(s):
    return (s + "\0").encode("utf-16-le").decode("latin-1")


def where(scr, block):
    return (f"screen {scr['id']} '{scr['name']}' | {el_type(block)} #{key(block, 'nPartsID')} "
            f"at {key(block, 'X')},{key(block, 'Y')}")


# ------------------------------------------------------------------ list
def cmd_list(a):
    p = Project(Dpa.load(a.project))
    t = p.d.text
    for s in p.screens:
        if a.screen and s["id"] != a.screen:
            continue
        print(f"Screen {s['id']}  {s['name']}  ({len(s['elements'])} elements)")
        for es, ee in s["elements"]:
            b = t[es:ee]
            adr = " ".join(f"{k}={short(v)}" for k, v in addresses(b))
            extra = f" -> {key(b, 'GoToScreenID')} {key(b, 'GoToScreenName')}" if key(b, "GoToScreenID") else ""
            print(f"  #{key(b, 'nPartsID'):<3} {el_type(b):<14} at {key(b, 'X')},{key(b, 'Y')} "
                  f"{key(b, 'Width')}x{key(b, 'Height')}  {el_desc(p.d, b)}  {adr}{extra}")
    return 0


# ------------------------------------------------------------------ check
def load_tags(folder):
    """address -> (name, type, comment, file) from every top-level CSV with an Address column."""
    tags = {}
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith(".csv"):
            continue
        with open(os.path.join(folder, f), encoding="utf-8-sig", errors="replace", newline="") as fh:
            for r in csv.DictReader(fh):
                adr = (r.get("Address") or "").strip().upper()
                if adr and r.get("Identifiers"):
                    tags.setdefault(adr, (r["Identifiers"].strip(), (r.get("Type") or "").strip(),
                                          (r.get("Comment") or "").strip(), f))
    return tags


def lookup(tags, adr):
    if adr.startswith("tag:"):      # bound by DIA Tag name: find the tag by name
        name = adr[4:].upper()
        return next((v for v in tags.values() if v[0].upper() == name), None)
    adr = adr.upper()
    if adr in tags:
        return tags[adr]
    m = re.match(r"^(D\d+)\.\d+$", adr)
    return tags.get(m.group(1)) if m else None


def cmd_check(a):
    p = Project(Dpa.load(a.project))
    t = p.d.text
    tags = load_tags(a.plc_folder)
    if not tags:
        raise SystemExit(f"no CSV tables with an Address column in {a.plc_folder}")
    names = {s["id"]: s["name"] for s in p.screens}
    problems, rows, used = [], [], set()
    for s in p.screens:
        for es, ee in s["elements"]:
            b = t[es:ee]
            w = where(s, b)
            for k, v in addresses(b):
                adr = short(v)
                if k not in ("ReadVar", "WriteVar"):
                    continue
                tag = lookup(tags, adr)
                if adr.startswith("tag:"):
                    used.update(a2 for a2, v2 in tags.items() if tag and v2[0] == tag[0])
                else:
                    used.add(adr.upper())
                rows.append((s, b, k, adr, tag[0] if tag else "-"))
                if not tag:
                    problems.append(("UNKNOWN", f"{k} {adr} is not in any PLC table", w))
                elif k == "WriteVar" and not tag[0].startswith(a.hmi_prefix):
                    problems.append(("WRITE-NON-HMI", f"writes {adr} = {tag[0]} ({tag[3]}); the HMI should only "
                                                      f"write {a.hmi_prefix} tags", w))
                elif k == "WriteVar" and "(lamp)" in tag[2].lower():
                    problems.append(("WRITE-LAMP", f"writes {adr} = {tag[0]}: '{tag[2]}'", w))
            rv, wv = key(b, "ReadVar"), key(b, "WriteVar")
            if (key(b, "Type"), key(b, "SubType")) == ("6", "1") and rv and wv and "@" in rv and "@" in wv \
                    and short(rv) != short(wv):
                problems.append(("READ!=WRITE", f"entry reads {short(rv)} but writes {short(wv)}: it shows a "
                                                f"different register than it sets", w))
            gid = key(b, "GoToScreenID")
            if gid and gid != "0" and names.get(int(gid)) != key(b, "GoToScreenName"):
                problems.append(("GOTO", f"goes to '{key(b, 'GoToScreenName')}' id {gid}, but screen {gid} is "
                                         f"'{names.get(int(gid))}'", w))
    # alarm table
    alarm = [m for m in re.finditer(r"\r\n\[Alarm\](?=\r\n)", t)]
    alarm_line = ""
    if alarm:
        blk = t[alarm[0].start():alarm[0].start() + 3000]
        av = key(blk, "ReadAlarmVar")
        if av and "@" in av:
            adr = short(av)
            alarm_line = f"Alarm table reads {adr}" + (" (continuous)" if key(blk, "ContinueAddr") == "1" else "")
            if not lookup(tags, adr):
                m = re.match(r"^D(\d+)$", adr)
                st = "".join(open(os.path.join(a.plc_folder, f), encoding="utf-8", errors="replace").read()
                             for f in os.listdir(a.plc_folder) if f.lower().endswith(".st"))
                bits = sorted(set(re.findall(r"\bD(\d+)\.(\d+)\b", st)), key=lambda x: (int(x[0]), int(x[1])))
                if m:
                    bits = [x for x in bits if int(x[0]) >= int(m.group(1))]
                alarm_line += "; the .st files use alarm bits " + (", ".join(f"D{w}.{bt}" for w, bt in bits) or "none")
    unused = [(adr, v[0], v[2]) for adr, v in sorted(tags.items())
              if v[0].startswith(a.hmi_prefix) and adr not in used]

    out = [f"# HMI address check: {os.path.basename(a.project)}", "",
           f"PLC tables: {a.plc_folder}", "",
           f"{len(p.screens)} screens, {sum(len(s['elements']) for s in p.screens)} elements, {len(rows)} PLC address "
           f"uses, {len(used)} distinct addresses. {alarm_line}", "", f"## Problems ({len(problems)})", ""]
    out += [f"- **{k}** {m}  \n  at: {w}" for k, m, w in problems] or ["None."]
    out += ["", f"## {a.hmi_prefix} tags with no screen element ({len(unused)})", ""]
    out += [f"- {adr} {n} - {c}" for adr, n, c in unused] or ["None."]
    out += ["", "## Every use", "", "| Screen | Element | Key | Address | PLC tag |", "|---|---|---|---|---|"]
    out += [f"| {s['id']} {s['name']} | {el_type(b)} #{key(b, 'nPartsID')} at {key(b, 'X')},{key(b, 'Y')} | {k} | "
            f"{adr} | {n} |" for s, b, k, adr, n in rows]
    text = "\n".join(out) + "\n"
    if a.output:
        open(a.output, "w", encoding="utf-8").write(text)
        print(f"{len(problems)} problems, {len(unused)} unused {a.hmi_prefix} tags -> {a.output}")
    else:
        sys.stdout.write(text)
    return 1 if problems else 0


# ------------------------------------------------------------------ replace
def replace_in_block(block, pairs, keys=None):
    """Swap addresses in one element; returns (new block, [(key, old, new)])."""
    changes = []

    def sub(m):
        k, prefix, adr = m.group(1), m.group(2), m.group(3)
        if adr in pairs and (keys is None or k in keys):
            changes.append((k, adr, pairs[adr]))
            return f"\r\n{k}={prefix}{pairs[adr]}"
        return m.group(0)
    new = re.sub(r"\r\n(\w+)=(\{[^}\r\n]+\}\d+@)([^\r\n]+)(?=\r\n)", sub, block)
    return new, changes


def cmd_replace(a):
    d = Dpa.load(a.input)
    p = Project(d)
    pairs = parse_pairs(a.pairs)
    screens = parse_range(a.screens)
    keys = set(a.key.split(",")) if a.key else None
    at = tuple(a.at.split(",")) if a.at else None
    edits = []
    for s in p.screens:
        if screens and s["id"] not in screens:
            continue
        for es, ee in s["elements"]:
            b = d.text[es:ee]
            if a.type and f"{key(b, 'Type')}/{key(b, 'SubType')}" != a.type:
                continue
            if at and (key(b, "X"), key(b, "Y")) != at:
                continue
            new, ch = replace_in_block(b, pairs, keys)
            if ch:
                edits.append((es, ee, new, where(s, b), ch))
    for es, ee, new, w, ch in sorted(edits, reverse=True):
        d.text = d.text[:es] + new + d.text[ee:]
    for *_, w, ch in edits:
        for k, o, n in ch:
            print(f"{w}: {k} {o} -> {n}")
    print(f"{sum(len(e[4]) for e in edits)} address changes in {len(edits)} elements"
          + (" (dry run, nothing written)" if a.dry_run else f" -> {a.output}"))
    if not a.dry_run:
        save(d, a.input, a.output)
    return 0


# ------------------------------------------------------------------ copy-screen
def set_name(chunk, name):
    for k in ("wTextLen", "wScreenDESCTextLen000"):
        m = re.search(r"\r\n%s=(\d+)\r\n" % k, chunk)
        if m:
            new = wtext(name)
            chunk = chunk[:m.start()] + f"\r\n{k}={len(new)}\r\n" + new + chunk[m.end() + int(m.group(1)):]
    return chunk


def set_key(block, k, value):
    """Set Key=value in an element; X/Y also shift every PictureCoordX/Y by the same amount."""
    old = key(block, k)
    if old is None:
        raise SystemExit(f"element has no {k}=")
    block = re.sub(r"\r\n%s=[^\r\n]*\r\n" % re.escape(k), f"\r\n{k}={value}\r\n", block, count=1)
    if k in ("X", "Y") and old.lstrip("-").isdigit():
        delta = int(value) - int(old)
        block = re.sub(r"\r\nPictureCoord%s=(-?\d+)\r\n" % k,
                       lambda m: f"\r\nPictureCoord{k}={int(m.group(1)) + delta}\r\n", block)
    return block


def cmd_copy_screen(a):
    d = Dpa.load(a.input)
    p = Project(d)
    if a.to in [s["id"] for s in p.screens]:
        raise SystemExit(f"screen {a.to} already exists")
    src = p.screen(a.source)
    chunk = d.text[src["start"]:src["end"]]
    first_el = src["elements"][0][0] - src["start"] if src["elements"] else len(chunk)
    head, body = chunk[:first_el], chunk[first_el:]
    head = re.sub(r"(\[Screen\]\r\nVER=\d+\r\nID=)\d+", lambda m: m.group(1) + str(a.to), head, count=1)
    head = set_name(head, a.name)
    pairs, delete = parse_pairs(a.replace), parse_range(a.delete) or set()
    sets = []
    for it in a.set or []:
        pid, _, kv = it.partition(":")
        k, _, v = kv.partition("=")
        sets.append((pid, k, v))
    pos = [m.start() for m in re.finditer(r"\r\n\[Element\](?=\r\n)", body)]
    blocks = [body[pos[i]: pos[i + 1] if i + 1 < len(pos) else len(body)] for i in range(len(pos))]
    out, log = [], []
    for b in blocks:
        pid = key(b, "nPartsID")
        if pid and int(pid) in delete:
            log.append(f"  deleted #{pid} {el_type(b)} at {key(b, 'X')},{key(b, 'Y')}")
            continue
        b, ch = replace_in_block(b, pairs)
        log += [f"  #{pid} {el_type(b)}: {k} {o} -> {n}" for k, o, n in ch]
        for spid, k, v in sets:
            if spid == pid:
                b = set_key(b, k, v)
                log.append(f"  #{pid} {el_type(b)}: {k} = {v}")
        out.append(b)
    found = {int(key(b, "nPartsID")) for b in blocks if key(b, "nPartsID")}
    missing = (delete | {int(x[0]) for x in sets}) - found
    if missing:
        raise SystemExit(f"element ids {sorted(missing)} are not on screen {a.source}")
    new_chunk = head + "".join(out)
    later = [s for s in p.screens if s["id"] > a.to]
    ins = later[0]["start"] if later else p.region_end
    d.text = d.text[:ins] + new_chunk + d.text[ins:]
    print(f"screen {a.source} '{src['name']}' -> screen {a.to} '{a.name}': {len(out)} elements")
    print("\n".join(log))
    if a.dry_run:
        print("(dry run, nothing written)")
    else:
        save(d, a.input, a.output)
        print(f"-> {a.output}")
    return 0


# ------------------------------------------------------------------ compare
IGNORE = ("nPartsID", "PictureOffset", "Picture Name", "PIB Name", "ScreenAction")


def cmd_compare(a):
    pa, pb = Project(Dpa.load(a.a)), Project(Dpa.load(a.b))
    want = parse_range(a.screens)
    ids = sorted({s["id"] for s in pa.screens} & {s["id"] for s in pb.screens})
    ids = [i for i in ids if not want or i in want]
    total = 0

    def lines(txt): return [x for x in txt.split("\r\n") if not x.startswith(IGNORE)]

    def els(p, s):
        res = {}
        for es, ee in s["elements"]:
            b = p.d.text[es:ee]
            res[tuple(key(b, k) for k in ("Type", "SubType", "X", "Y", "Width", "Height"))] = lines(b)
        return res

    def diff(x, y): return [z for z in difflib.unified_diff(x, y, lineterm="", n=0)
                            if z[:1] in "+-" and not z.startswith(("---", "+++"))]
    for i in ids:
        sa, sb = pa.screen(i), pb.screen(i)
        ha = pa.d.text[sa["start"]:sa["elements"][0][0] if sa["elements"] else sa["end"]]
        hb = pb.d.text[sb["start"]:sb["elements"][0][0] if sb["elements"] else sb["end"]]
        hd = diff(lines(ha), lines(hb))
        ea, eb = els(pa, sa), els(pb, sb)
        unmatched = sorted(set(ea) ^ set(eb), key=str)
        dd = {k: diff(ea[k], eb[k]) for k in set(ea) & set(eb)}
        dd = {k: v for k, v in dd.items() if v}
        n = len(hd) + len(unmatched) + len(dd)
        total += n
        print(f"screen {i} '{sa['name']}': {len(ea)} vs {len(eb)} elements, {n} differences")
        for z in hd[:10]:
            print(f"   screen block: {z[:100]!r}")
        for k in unmatched:
            print(f"   only in {'A' if k in ea else 'B'}: type {k[0]}/{k[1]} at {k[2]},{k[3]} {k[4]}x{k[5]}")
        for k, v in dd.items():
            print(f"   type {k[0]}/{k[1]} at {k[2]},{k[3]}: {[z[:80] for z in v[:6]]}")
    only = sorted({s["id"] for s in pa.screens} ^ {s["id"] for s in pb.screens})
    if only and not want:
        print(f"screens only in one file: {only}")
        total += len(only)
    print(f"TOTAL differences: {total} (ignored keys: {', '.join(IGNORE)})")
    return 1 if total else 0


# ------------------------------------------------------------------ set-addresses
def set_var(block, k, value):
    return re.sub(r"\r\n%s=[^\r\n]*(?=\r\n)" % re.escape(k), lambda m: f"\r\n{k}={value}", block, count=1)


def cmd_set_addresses(a):
    """The file version of set_addresses.py: the same <screen>_addresses.csv, no mouse. Each row's element is
    found on --screen by the address it has now (its 'In screen' value, else its Placeholder)."""
    from addresses import (DEFAULT_SIZE, data_size, done_status, is_problem, read_tracking, read_variables,
                           resolve, save_tracking, screen_value, target, update_table)
    from build_screen import full_address
    from set_addresses import table_of
    from pathlib import Path
    rows = read_tracking(a.track)
    if not rows:
        raise SystemExit(f"{a.track}: no rows")
    if not a.variables and any((r.get("Variable") or "").strip() for r in rows):
        raise SystemExit("Rows name DIADesigner variables: give the exports with --variables A.CSV B.CSV ...")
    variables, vproblems = read_variables(a.variables or [])
    for pr in vproblems:
        print(f"  ! variables: {pr}")
    rows = resolve(rows, variables)
    d = Dpa.load(a.input)
    p = Project(d)
    scr = p.screen(a.screen)
    blocks = {es: d.text[es:ee] for es, ee in scr["elements"]}

    def now(r):
        v = (r.get("In screen") or "").split(" (")[0].strip()
        return v or (r.get("Placeholder") or "").strip()

    changed, counts = {}, {"set": 0, "already": 0, "problem": 0, "not found": 0}
    for r in rows:
        label = f"row {r['Row']:>3} {r.get('What') or r.get('Source', '')}"
        if r["Uses"] == "-":
            continue
        if is_problem(r["Status"]):
            counts["problem"] += 1
            print(f"  ! {label}: {r['Status']}")
            continue
        tgt = target(r)
        if not tgt.startswith(("$", "{")) and not a.link:
            raise SystemExit(f"{label}: {tgt} is a PLC address: give --link with the PLC link's name as DIAScreen's "
                             "Project > Communication shows it (e.g. --link EtherLink2_1)")
        want = full_address(tgt, a.link or "", a.station)
        keys = [f"{part}Var" for part in r["Uses"].split("+")]
        cur = now(r)
        hits = [es for es, b in {**blocks, **changed}.items()
                if all(short(key(b, k) or "") in (short(cur), short(want)) for k in keys)]
        if len(hits) != 1:
            r["Status"] = (f"not found in the .dpa: no element on screen {a.screen} has {'/'.join(keys)} = {cur}"
                           if not hits else f"{len(hits)} elements on screen {a.screen} have {cur}: set it by hand")
            counts["not found"] += 1
            print(f"  ! {label}: {r['Status']}")
            continue
        es = hits[0]
        b = changed.get(es, blocks[es])
        if all(key(b, k) == want for k in keys):
            counts["already"] += 1
        else:
            for k in keys:
                b = set_var(b, k, want)
            changed[es] = b
            counts["set"] += 1
            print(f"  {label}: {el_desc(d, b) or el_type(b)} at {key(b, 'X')},{key(b, 'Y')}: "
                  f"{'/'.join(keys)} {cur} -> {want}")
        if not (r.get("Element") or "").strip():
            r["Element"] = el_desc(d, b)
        v = variables.get((r.get("Variable") or "").strip().lower())
        size = data_size(v["type"]) if v else None
        r["Status"] = done_status(r, variables)
        if size and size != DEFAULT_SIZE and r.get("Type") == "Numeric Display":
            r["Status"] = f"set; set its Data Type by hand (Detail..): {size[0]}, {size[1]}"
        r["In screen"] = target(r)       # the data size is not in it: the mouse tool still checks that
    for es in sorted(changed, reverse=True):
        ee = dict(scr["elements"])[es]
        d.text = d.text[:es] + changed[es] + d.text[ee:]
    print(f"screen {a.screen} '{scr['name']}': {counts['set']} set, {counts['already']} already right, "
          f"{counts['problem']} problems, {counts['not found']} not found"
          + (" (dry run, nothing written)" if a.dry_run else f" -> {a.output}"))
    if not a.dry_run:
        if changed:
            save(d, a.input, a.output)
        save_tracking(a.track, rows)
        table = table_of(Path(a.track))
        if table.suffix.lower() == ".xlsx" and table.exists():
            update_table(table, rows)
    return 1 if counts["problem"] or counts["not found"] else 0


# ------------------------------------------------------------------ bind-tags
TAG_RAW = re.compile(r"\r\n(\w+)=\{([^}\r\n]+)\}(\d+)@([^\r\n]+)(?=\r\n)")
TAG_NAMED = re.compile(r"\r\n(\w+)=DIA_TAG@\{([^}\r\n]+)\}(\d+)\.([^.\r\n]+)\.([^\r\n]+)(?=\r\n)")


def dia_tag_file(path):
    """The DIA Tag XML: the file itself, or the newest DiaTag\\<id>.xml of a DIADesigner project folder."""
    p = os.path.abspath(path)
    if os.path.isdir(p):
        d = os.path.join(p, "DiaTag") if os.path.isdir(os.path.join(p, "DiaTag")) else p
        cands = [os.path.join(d, f) for f in os.listdir(d)
                 if f.lower().endswith(".xml") and f.lower() != "devicelist.xml"]
        if not cands:
            raise SystemExit(f"no DiaTag\\<id>.xml in {path}: compile the project in DIADesigner once")
        p = max(cands, key=os.path.getmtime)
    return p


def dia_tag_warnings(text, tags_path, links):
    """Reasons bound names may not resolve in DIAScreen: the .dpa has no DIA Tag source, reads another tag
    file than --tags, or links DIA Tags through another PLC link than the elements use."""
    res = key(text, "DIATagResource")
    if res in (None, "0"):
        return ["this .dpa has no DIA Tag source (DIATagResource=0): in DIAScreen add the DIADesigner project "
                "under All tags > DIA Tag first, or the bound names will not resolve"]
    w = []
    xml = key(text, "DiaTagXmlPath")
    want = dia_tag_file(tags_path)
    if xml and os.path.normcase(os.path.abspath(xml)) != os.path.normcase(os.path.abspath(want)):
        w.append(f"the .dpa reads its DIA Tags from {xml}, but --tags gave {want}: names from another list "
                 "may not resolve")
    link = key(text, "DIATagLinkName")
    other = sorted(x for x in links if x != link) if link else []
    if other:
        w.append(f"DIA Tags are linked through {link}, but bound elements use {', '.join(other)}")
    return w


def load_dia_tags(path):
    """[(table, name, address)] from DIADesigner's DIA Tag file (DiaTag\\<id>.xml) or the project folder holding it.
    Tags without a fixed address (internal W...) get address ''."""
    import xml.etree.ElementTree as ET
    p = dia_tag_file(path)
    root = ET.parse(p).getroot()
    nodes = root.find("NodeList")
    if root.tag != "Symbolconfiguration" or nodes is None:
        raise SystemExit(f"{path} is not a DIADesigner tag file")
    out = []
    for device in nodes.findall("Node"):
        for table in device.findall("Node"):
            for n in table.iter("Node"):
                if n.get("type") is None:
                    continue
                adr = (n.get("directaddress") or "").strip().lstrip("%").upper()
                out.append((table.get("name", ""), n.get("name", ""), "" if adr.startswith("W") else adr))
    return out


def bind_text(text, tags, to_address=False, screens=None):
    """Element addresses -> DIA_TAG@{link}station.table.name where exactly one tag has the address
    (or back with to_address). Only inside [Screen] sections. Returns (new text, report)."""
    import types
    from collections import defaultdict
    p = Project(types.SimpleNamespace(text=text, get_wtext=lambda *a, **k: ""))
    by_addr, by_name = defaultdict(list), {}
    for table, name, adr in tags:
        if adr:
            by_addr[adr].append((table, name))
        by_name[name] = (table, adr)
    rep = {"bound": 0, "already": 0, "no_tag": defaultdict(int), "several": {}, "unknown_name": defaultdict(int),
           "links": set()}

    def fwd(m):
        k, link, st, adr = m.groups()
        hits = by_addr.get(adr.strip().upper(), [])
        if len(hits) == 1:
            rep["bound"] += 1
            rep["links"].add(link)
            return f"\r\n{k}=DIA_TAG@{{{link}}}{st}.{hits[0][0]}.{hits[0][1]}"
        if hits:
            rep["several"][adr] = sorted(n for _, n in hits)
        else:
            rep["no_tag"][adr] += 1
        return m.group(0)

    def back(m):
        k, link, st, table, name = m.groups()
        adr = by_name.get(name, ("", ""))[1]
        if not adr:
            rep["unknown_name"][name] += 1
            return m.group(0)
        rep["bound"] += 1
        return f"\r\n{k}={{{link}}}{st}@{adr}"

    pieces, last = [], 0
    for s in p.screens:
        if screens and s["id"] not in screens:
            continue
        chunk = text[s["start"]:s["end"]]
        if to_address:
            rep["already"] += len(TAG_RAW.findall(chunk))
            chunk = TAG_NAMED.sub(back, chunk)
        else:
            rep["already"] += len(TAG_NAMED.findall(chunk))
            chunk = TAG_RAW.sub(fwd, chunk)
        pieces += [text[last:s["start"]], chunk]
        last = s["end"]
    pieces.append(text[last:])
    rep["no_tag"], rep["unknown_name"] = dict(rep["no_tag"]), dict(rep["unknown_name"])
    rep["links"] = sorted(rep["links"])
    return "".join(pieces), rep


def cmd_bind_tags(a):
    d = Dpa.load(a.input)
    new, rep = bind_text(d.text, load_dia_tags(a.tags), to_address=a.to_address, screens=parse_range(a.screens))
    what = "back to addresses" if a.to_address else "bound"
    print(f"{rep['bound']} {what}, {rep['already']} already {'raw' if a.to_address else 'by name'}")
    for adr, n in sorted(rep["no_tag"].items()):
        print(f"  no tag on {adr} ({n} use{'s' * (n > 1)}): left as an address")
    for adr, names in sorted(rep["several"].items()):
        print(f"  {adr} has several tags {', '.join(names)}: left as an address")
    for name, n in sorted(rep["unknown_name"].items()):
        print(f"  tag {name} not in the list (or no fixed address): left by name")
    if not a.to_address:
        for w in dia_tag_warnings(d.text, a.tags, set(rep["links"])):
            print(f"WARNING: {w}")
    if a.dry_run:
        print("dry run: nothing written")
        return 0
    if os.path.exists(a.output) and not a.force:
        raise SystemExit(f"{a.output} already exists: give a new file name (or --force to replace it)")
    d.text = new
    save(d, a.input, a.output)
    print(f"-> {a.output}")
    return 0


# ------------------------------------------------------------------ pictures and security level
def element_range(d, sid, eid):
    for a, b in Project(d).screen(sid)["elements"]:
        if key(d.text[a:b], "nPartsID") == str(eid):
            return a, b
    raise SystemExit(f"element {eid} is not on screen {sid}")


def cmd_pictures(a):
    t = Dpa.load(a.project).text
    used = dpa_pictures.uses(t)
    for off, n, kind in dpa_pictures.records(t):
        print(f"{off:>9}  {n:>8} bytes  {kind:<12} used by {used.get(off, 0)}")
    return 0


def cmd_set_picture(a):
    d = Dpa.load(a.input)
    bank = a.bank or dpa_pictures.any_bank(d.text)
    if not bank:
        raise SystemExit("no picture bank name in the project: give --bank")
    name = a.name or os.path.basename(a.png)
    d.text, off, w, h = dpa_pictures.add_picture(d.text, a.png)
    x0, x1 = element_range(d, a.screen, a.element)
    head, *states = d.text[x0:x1].split("[State]")
    hits = [i for i, s in enumerate(states) if key("[State]" + s, "Value") == str(a.state)]
    if len(hits) != 1:
        raise SystemExit(f"element {a.element} has no state {a.state}")
    i = hits[0]
    states[i] = dpa_pictures.set_state_picture("[State]" + states[i], off, w, h, bank, name, key(head, "X"),
                                               key(head, "Y"), a.transparent)[len("[State]"):]
    d.text = d.text[:x0] + head + "".join("[State]" + s for s in states) + d.text[x1:]
    d.text, kept, dropped = dpa_pictures.prune(d.text)
    print(f"screen {a.screen} #{a.element} state {a.state} -> {bank}/{name} {w}x{h} "
          f"(pictures: {kept} kept, {dropped} unused dropped)")
    save(d, a.input, a.output)
    return 0


def cmd_prune_pictures(a):
    d = Dpa.load(a.input)
    d.text, kept, dropped = dpa_pictures.prune(d.text)
    print(f"pictures: {kept} kept, {dropped} unused dropped")
    save(d, a.input, a.output)
    return 0


def cmd_set_level(a):
    if not 0 <= a.level <= 9:
        raise SystemExit("--level must be 0-9")
    d = Dpa.load(a.input)
    for eid in a.elements.split(","):
        x0, x1 = element_range(d, a.screen, eid.strip())
        block = d.text[x0:x1]
        head, sep, rest = block.partition("[State]")
        head, k = re.subn(r"\r\nLevel=\d+\r\n", f"\r\nLevel={a.level}\r\n", head, count=1)
        if k != 1:
            raise SystemExit(f"element {eid} has no Level= key")
        d.text = d.text[:x0] + head + sep + rest + d.text[x1:]
        print(f"screen {a.screen} #{eid.strip()} User Security Level = {a.level}")
    save(d, a.input, a.output)
    return 0


# ------------------------------------------------------------------ main
def save(d, src, dst):
    if os.path.abspath(src) == os.path.abspath(dst):
        raise SystemExit("refusing to overwrite the input: give a new output file")
    d.save(dst)
    Project(Dpa.load(dst))   # re-read: the file parses


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("list", help="screens and elements with addresses")
    x.add_argument("project"); x.add_argument("--screen", type=int)
    x = sp.add_parser("check", help="every PLC address vs the PLC CSV tables")
    x.add_argument("project"); x.add_argument("plc_folder")
    x.add_argument("-o", "--output"); x.add_argument("--hmi-prefix", default="hmi_")
    x = sp.add_parser("replace", help="swap PLC addresses")
    x.add_argument("input"); x.add_argument("output"); x.add_argument("pairs", nargs="+", metavar="OLD=NEW")
    x.add_argument("--screens", help="e.g. 6-13,15"); x.add_argument("--key", help="ReadVar,WriteVar")
    x.add_argument("--type", help="Type/SubType, e.g. 7/1 State Graphic, 6/1 Numeric Entry")
    x.add_argument("--at", help="X,Y of one element"); x.add_argument("--dry-run", action="store_true")
    x = sp.add_parser("copy-screen", help="copy a screen inside the same project")
    x.add_argument("input"); x.add_argument("output")
    x.add_argument("--from", dest="source", type=int, required=True); x.add_argument("--to", type=int, required=True)
    x.add_argument("--name", required=True); x.add_argument("--replace", nargs="*", metavar="OLD=NEW")
    x.add_argument("--delete", help="element ids (nPartsID), e.g. 9,18")
    x.add_argument("--set", nargs="*", metavar="ID:KEY=VALUE", help="e.g. 1:X=443")
    x.add_argument("--dry-run", action="store_true")
    x = sp.add_parser("compare", help="compare screens of two projects key by key")
    x.add_argument("a"); x.add_argument("b"); x.add_argument("--screens")
    x = sp.add_parser("set-addresses", help="bind a built screen's PLC addresses from <screen>_addresses.csv")
    x.add_argument("input"); x.add_argument("output"); x.add_argument("track", help="<screen>_addresses.csv")
    x.add_argument("--screen", type=int, required=True, help="the screen's number in the project")
    x.add_argument("--variables", nargs="+", metavar="CSV", help="DIADesigner variable exports")
    x.add_argument("--link", help="PLC link name, e.g. EtherLink2_1"); x.add_argument("--station", default="1")
    x.add_argument("--dry-run", action="store_true")
    x = sp.add_parser("bind-tags", help="bind element addresses to DIADesigner DIA Tag names (or back)")
    x.add_argument("input"); x.add_argument("output")
    x.add_argument("--tags", required=True, help="DiaTag\\<id>.xml or the DIADesigner project folder")
    x.add_argument("--screens", help="e.g. 1-19"); x.add_argument("--to-address", action="store_true")
    x.add_argument("--dry-run", action="store_true")
    x.add_argument("--force", action="store_true", help="replace the output file if it exists")
    x = sp.add_parser("pictures", help="picture records: offset, size, kind, how many states use each")
    x.add_argument("project")
    x = sp.add_parser("set-picture", help="add a PNG to the project and show it in one element state")
    x.add_argument("input"); x.add_argument("output")
    x.add_argument("--screen", type=int, required=True); x.add_argument("--element", type=int, required=True)
    x.add_argument("--state", type=int, required=True); x.add_argument("--png", required=True)
    x.add_argument("--transparent", action="store_true", help="black pixels see-through (TransEffect=1)")
    x.add_argument("--bank", help="picture bank name (default: one already in the project)")
    x.add_argument("--name", help="picture name (default: the PNG file name)")
    x = sp.add_parser("prune-pictures", help="drop picture records no element uses")
    x.add_argument("input"); x.add_argument("output")
    x = sp.add_parser("set-level", help="element User Security Level (0-9)")
    x.add_argument("input"); x.add_argument("output")
    x.add_argument("--screen", type=int, required=True); x.add_argument("--elements", required=True, help="e.g. 21,22")
    x.add_argument("--level", type=int, required=True)
    a = ap.parse_args(argv)
    return {"list": cmd_list, "check": cmd_check, "replace": cmd_replace, "copy-screen": cmd_copy_screen,
            "compare": cmd_compare, "set-addresses": cmd_set_addresses,
            "bind-tags": cmd_bind_tags, "pictures": cmd_pictures, "set-picture": cmd_set_picture,
            "prune-pictures": cmd_prune_pictures, "set-level": cmd_set_level}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
