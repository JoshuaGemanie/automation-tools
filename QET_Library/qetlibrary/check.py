"""Element rules for QElectroTech 0.90 (a port of QET_Automation's src/check_elements.py, same messages).

check(defn) -> [(level, message)] with level FAIL or WARN; an empty list is a clean element.
"""


def num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def version_tuple(v):
    try:
        return tuple(int(p) for p in v.split("+")[0].split("-")[0].split("."))
    except ValueError:
        return ()


def element_info(defn):
    """Summarise an element <definition> node."""
    names = {n.get("lang"): (n.text or "").strip() for n in defn.findall("names/name")}
    kinds = {k.get("name"): (k.text or "").strip() for k in defn.findall("kindInformations/kindInformation")}
    terms = [{"name": t.get("name", ""), "uuid": t.get("uuid", ""), "x": num(t.get("x")), "y": num(t.get("y")),
              "orientation": t.get("orientation", "n")} for t in defn.iter("terminal")]
    u = defn.find("uuid")
    return {
        "version": defn.get("version", ""),
        "width": int(num(defn.get("width"))),
        "height": int(num(defn.get("height"))),
        "hotspot_x": int(num(defn.get("hotspot_x"))),
        "hotspot_y": int(num(defn.get("hotspot_y"))),
        "link_type": defn.get("link_type", "simple"),
        "kind": kinds.get("type", ""),
        "kinds": kinds,
        "names": names,
        "uuid": u.get("uuid") if u is not None else "",
        "terminals": terms,
        "has_label_text": any(
            (d.findtext("info_name") or "") == "label" or d.get("text_from") == "ElementInfo"
            for d in defn.iter("dynamic_text")
        ) or any(i.get("tagg") == "label" for i in defn.iter("input")),
    }


def graphics_extent(defn):
    """Extent of the drawn shapes (no texts) relative to the hotspot: (x0, y0, x1, y1) or None."""
    xs, ys = [], []
    for e in defn.iter("line", "rect", "ellipse", "arc", "circle", "polygon"):
        a = e.attrib
        if e.tag == "line":
            xs += [num(a.get("x1")), num(a.get("x2"))]
            ys += [num(a.get("y1")), num(a.get("y2"))]
        elif e.tag == "polygon":
            i = 1
            while "x%d" % i in a:
                xs.append(num(a["x%d" % i]))
                ys.append(num(a["y%d" % i]))
                i += 1
        else:
            x, y = num(a.get("x")), num(a.get("y"))
            xs += [x, x + num(a.get("width", a.get("diameter")))]
            ys += [y, y + num(a.get("height", a.get("diameter")))]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def bbox(info):
    x0, y0 = -info["hotspot_x"], -info["hotspot_y"]
    return x0, y0, x0 + info["width"], y0 + info["height"]


def check(defn, qet_version="0.90"):
    """Return a list of (level, message) for one <definition>."""
    out = []
    info = element_info(defn)
    if defn.tag != "definition" or defn.get("type") != "element":
        out.append(("FAIL", "root is not <definition type=\"element\">"))
    v = version_tuple(info["version"])
    if not v:
        out.append(("WARN", "no version attribute"))
    elif v > version_tuple(qet_version):
        out.append(("FAIL", "version %s is newer than QET %s" % (info["version"], qet_version)))
    for k in ("width", "height"):
        if info[k] % 10:
            out.append(("FAIL", "%s %d is not a multiple of 10" % (k, info[k])))
    for k in ("hotspot_x", "hotspot_y"):
        if info[k] % 10:
            out.append(("WARN", "%s %d is off the 10 grid (placement snaps the hotspot, so the box sits off-grid)" % (k, info[k])))
    if not info["uuid"]:
        out.append(("FAIL", "no <uuid>"))
    missing = [l for l in ("en", "fr", "de") if not info["names"].get(l)]
    if missing:
        out.append(("WARN", "names missing for " + ",".join(missing)))
    lt = info["link_type"]
    if lt == "master" and info["kind"] not in ("coil", "protection", "commutator"):
        out.append(("WARN", "master without kind coil/protection/commutator"))
    if lt == "slave":
        k = info["kinds"]
        if k.get("type") not in ("simple", "power", "delayOn", "delayOff", "delayOnOff", "delay"):
            out.append(("WARN", "slave without kind type"))
        if k.get("state") not in ("NO", "NC", "SW"):
            out.append(("WARN", "slave without state NO/NC/SW"))
    if defn.find("elementInformations") is None:
        out.append(("WARN", "no <elementInformations>"))
    if not info["has_label_text"]:
        out.append(("WARN", "no dynamic text showing the label"))
    x0, y0, x1, y1 = graphics_extent(defn) or bbox(info)
    seen = {}
    for t in info["terminals"]:
        nm = t["name"]
        where = "%s(%g,%g)" % (nm or "?", t["x"], t["y"])
        if not nm:
            out.append(("WARN", "unnamed terminal at (%g,%g)" % (t["x"], t["y"])))
        elif nm in seen:
            out.append(("FAIL", "duplicate terminal name " + nm))
        seen[nm] = 1
        if not t["uuid"]:
            out.append(("WARN", "terminal %s has no uuid (old format; conductors use numeric ids)" % where))
        if t["x"] % 10 or t["y"] % 10:
            out.append(("WARN", "terminal %s off the 10 grid" % where))
        o = t["orientation"]
        tol = 1
        edge_ok = {"n": t["y"] <= y0 + tol, "s": t["y"] >= y1 - tol,
                   "w": t["x"] <= x0 + tol, "e": t["x"] >= x1 - tol}.get(o, True)
        if not edge_ok:
            out.append(("WARN", "terminal %s facing %s is inside the drawing, not on its outside edge" % (where, o)))
    if not info["terminals"]:
        out.append(("WARN", "no terminals"))
    return out
