"""Put Home v5 into a COPY of the DIAScreen project, by file: move screen 1's elements to their v5 boxes and add
START LINE1 (M250), STOP LINE1 (M252) and the Line 1 lamp (Y0.5). Run home_v5_build.py first.

    python home_v5_dpa.py IN.dpa OUT.dpa [--dry-run]

Each element of screen 1 is matched to a page id by its box on the OLD Home (build_home_v5/boxes_old.json),
then given that id's box on Home v5 with the same rules the bag maker build used (lamps at least 14 px round
their centre, legend rows Y+2 / 18 high and ending before their lamps, device markers 30x30, nothing past
x 1024: smaller or wider Goto buttons give compile warnings). The background and the selector
highlight keep their old pictures: swap them afterwards in DIAScreen (bank HOMEV5, see build_home_v5/).
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto")
from dpa_cli import Project, el_type, key, replace_in_block, save, set_key, wtext  # noqa: E402
from dpa_file import Dpa  # noqa: E402

B = pathlib.Path(__file__).resolve().parent
OLD = json.loads((B / "build_home_v5" / "boxes_old.json").read_text())
NEW = json.loads((B / "build_home_v5" / "boxes_new.json").read_text())
MIN_LAMP = 14
FIX = {"X1.12": "X0.13"}        # X-ray ready moved to X0.13 (V11, 2026-12-07); Home's lamp still read X1.12


def kind(i):
    if i.startswith("lamp-"):
        return "State Graphic"
    if i.startswith("nav-"):
        return "Goto Screen"
    if i.startswith("btn-"):
        return "Momentary"
    if i == "clock-time":
        return "Time Display"
    return "State Graphic"      # ind-mode, ind-selector, ind-estop, ind-selector-btns


def geometry(i, b, boxes, keep_size=None):
    """The element box for page box b, as the bag maker build made it."""
    x, y, w, h = b
    if i.startswith("lamp-"):
        cx, cy = x + w / 2, y + h / 2
        if keep_size:                                    # e.g. the 20 px E-stop lamp: same size, new centre
            w, h = keep_size
        else:
            w, h = max(w, MIN_LAMP), max(h, MIN_LAMP)
        return [round(cx - w / 2), round(cy - h / 2), round(w), round(h)]
    if i == "clock-time":
        return [round(x), round(y), 103, 32]
    g = [round(x), round(y), round(w), round(h)]
    if i.startswith("nav-dev-") and not i.endswith("-row"):   # markers: 30 px touch area round the 26 px mark
        cx, cy = x + w / 2, y + h / 2                            # (smaller -> compile warning "smaller than
        g = [round(cx - 15), round(cy - 15), 30, 30]             #  the suggested value")
    if i.startswith("nav-") and i.endswith("-row"):
        g[1], g[3] = g[1] + 2, 18                                # 18 px: DIAScreen's minimum for Goto buttons
    g[2] = min(g[2], 1024 - g[0])                                # never past the screen edge
    if i.startswith("nav-") or i.startswith("btn-"):  # end before any lamp inside it
        lamps = [geometry(j, bb, boxes) for j, bb in boxes.items() if j.startswith("lamp-") and bb]
        inside = [l for l in lamps if l[0] < g[0] + g[2] and l[0] + l[2] > g[0] and l[1] < g[1] + g[3] and l[1] + l[3] > g[1]]
        if inside:
            g[2] = min(l[0] for l in inside) - 2 - g[0]
    return g


def match(blocks):
    """{element start: page id}: each element to the old-Home id of the same kind whose box is closest."""
    cand = {i: geometry(i, b, OLD) for i, b in OLD.items() if b and i != "nav-recipes"}
    out, used = {}, set()
    for es, b in blocks:
        tp = el_type(b)
        g = [int(key(b, k)) for k in ("X", "Y", "Width", "Height")]
        if g == [0, 0, 1024, 600]:
            continue                                     # the background
        best = None
        for i, c in cand.items():
            if kind(i) != tp or i in used:
                continue
            d = abs(c[0] + c[2] / 2 - g[0] - g[2] / 2) + abs(c[1] + c[3] / 2 - g[1] - g[3] / 2)
            if best is None or d < best[0]:
                best = (d, i)
        if best is None or best[0] > 12:
            raise SystemExit(f"no old-Home id for {tp} #{key(b, 'nPartsID')} at {g} (closest {best})")
        out[es] = best[1]
        used.add(best[1])
    return out


def set_desc(b, name):
    """The element's name as DIAScreen's Properties dropdown lists it."""
    m = re.search(r"\r\nwDescTextLen0=(\d+)\r\n", b)
    nt = wtext(name)
    return b[:m.start()] + f"\r\nwDescTextLen0={len(nt)}\r\n" + nt + b[m.end() + int(m.group(1)):]


def new_element(template, pid, name, g, addr_pairs):
    b, _ = replace_in_block(template, addr_pairs)
    b = re.sub(r"\r\nnPartsID=\d+\r\n", f"\r\nnPartsID={pid}\r\n", b, count=1)
    b = set_desc(b, name)
    for k, v in zip(("X", "Y", "Width", "Height"), g):
        b = set_key(b, k, v)
    return b


def main(src, dst, dry=False):
    d = Dpa.load(src)
    p = Project(d)
    s = p.screen(1)
    blocks = [(es, d.text[es:ee]) for es, ee in s["elements"]]
    ids = match(blocks)
    new_blocks, log = [], []
    for es, b in blocks:
        i = ids.get(es)
        if i:
            if not NEW.get(i):
                raise SystemExit(f"{i} is not on Home v5")
            old = [int(key(b, k)) for k in ("X", "Y", "Width", "Height")]
            keep = old[2:] if i.startswith("lamp-") and old[2] > MIN_LAMP else None
            g = geometry(i, NEW[i], NEW, keep)
            for k, v in zip(("X", "Y", "Width", "Height"), g):
                if str(v) != key(b, k):
                    b = set_key(b, k, v)
            b, ch = replace_in_block(b, FIX, {"ReadVar"})
            if i == "ind-selector-btns":      # under the selector buttons, and its old name was shared:
                b = set_desc(b, "State Graphic_SELV5")      # select it by this name to swap its pictures
            log.append(f"  #{key(b, 'nPartsID'):>3} {el_type(b):<13} {i:<26} {old} -> {g}"
                       + (f"  {ch[0][1]} -> {ch[0][2]}" if ch else ""))
        new_blocks.append(b)
    by_id = {v: k for k, v in ids.items()}
    tmpl_btn = dict(blocks)[by_id["btn-line-start"]]
    tmpl_lamp = dict(blocks)[by_id["lamp-main"]]
    pid = max(int(key(b, "nPartsID")) for _, b in blocks)
    adds = [("btn-line1-start", tmpl_btn, "Momentary_START_LINE1", {"M203": "M250"}),
            ("btn-line1-stop", tmpl_btn, "Momentary_STOP_LINE1", {"M203": "M252"}),
            ("lamp-line1", tmpl_lamp, "State Graphic_LINE1", {})]
    for i, tm, name, pairs in adds:
        pid += 1
        g = geometry(i, NEW[i], NEW)
        new_blocks.append(new_element(tm, pid, name, g, pairs))
        log.append(f"  #{pid:>3} {el_type(tm):<13} {i:<26} NEW {g} {pairs or 'ReadVar Y0.5'}")
    first, last = s["elements"][0][0], s["elements"][-1][1]
    d.text = d.text[:first] + "".join(new_blocks) + d.text[last:]
    print("\n".join(log))
    print(f"{len(ids)} elements moved, {len(adds)} added on screen 1"
          + (" (dry run)" if dry else f" -> {dst}"))
    if not dry:
        save(d, src, dst)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--dry-run"]
    main(a[0], a[1], "--dry-run" in sys.argv)
