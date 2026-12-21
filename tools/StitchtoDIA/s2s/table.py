"""Turn a converted Stitch screen (elements.csv + text.csv) into a table for DIAScreenAuto's build_screen.py:
one row per thing DIAScreen should draw as a live element (buttons, lamps, values, clock), at its box on the
1024x600 page. Panels, icons and plain text are left out: they are part of the background picture.

Choices (each in one place below, easy to change):
- buttons: the Button type from s2s.diascreen.button_type (nav/tab -> Goto Screen, plus -> Increment, minus ->
  Decrement, else Momentary), placed at the touch box, labelled with the button's text
- keypad keys (id key-*): skipped; a DIAScreen Numeric Entry pops up its own keypad
- lamps -> Simple Indicator; indicator tiles and text that look like values -> Numeric/Time/Date Display
- with pictures=True (pipeline step 5): buttons and lamps sit at their picture box and name their picture
  files (Picture 0 = state 0, Picture 1 = state 1). A lamp is a 2-state State Graphic; which state Stitch drew
  is read from the data (a glow makes the picture box bigger than the hit box = drawn on). Missing state
  pictures are never made here: they are listed (missing_pictures) for the user to draw, and picked up from
  the elements folder once they are there.
- anything a later part of the page is painted over (Stitch designs can overflow, e.g. under the footer) is
  skipped, and so is an element that overlaps one drawn after it (build_screen refuses overlapping rows)
"""
import csv
from pathlib import Path

from .diascreen import _DATE_RE, _TIME_RE, button_type, is_value

COLUMNS = ["Type", "Label", "X", "Y", "Width", "Height", "Picture 0", "Picture 1", "Style", "Data Type",
           "State Counts", "Write Address", "Read Address", "Source", "Notes"]
TEXT_PAD = 2                 # a value's text box is tight around the digits: give the display a little room
COVERED = 0.5                # skip a part more than half covered by something painted after it
# DIAScreen 1.9 raises smaller W/H to these (seen 2026-11-24), growing right/down from X/Y; 0 = no minimum.
DECORATION = 12             # a lamp under 12x12 px (e.g. a footer dot) is part of the background picture
SCALE_GAP = 40               # value text this far below a slider, in its panel, is the slider's scale
USER_EXT = (".svg", ".png")  # picture files the user may add for a missing state
MIN_SIZE = {"Numeric Display": (55, 32), "Time Display": (103, 32), "Simple Indicator": (0, 18)}


def _grow(row, align, page):
    """Raise the box to the DIAScreen minimum, growing on the side the design anchors it (right-aligned values
    grow leftwards, tiles and lamps around their centre), then keep it inside the page."""
    mw, mh = MIN_SIZE.get(row["Type"], (0, 0))
    x, y, w, h = row["X"], row["Y"], row["Width"], row["Height"]
    if w >= mw and h >= mh:
        return
    nw, nh = max(w, mw), max(h, mh)
    if align == "right":
        x = x + w - nw
    elif align != "start":
        x = x + (w - nw) // 2
    y = y + (h - nh) // 2
    x = min(max(x, 0), page[0] - nw)
    y = min(max(y, 0), page[1] - nh)
    row.update(X=x, Y=y, Width=nw, Height=nh)
    note = f"grown to DIAScreen's minimum {nw}x{nh} (design {w}x{h})"
    row["Notes"] = f"{row['Notes']}; {note}" if row.get("Notes") else note


def _box(d, prefix=""):
    return tuple(int(round(float(d[prefix + k]))) for k in ("x", "y", "w", "h"))


def _inter(a, b):
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0


def _inside(inner, outer):
    return (inner[0] >= outer[0] and inner[1] >= outer[1]
            and inner[0] + inner[2] <= outer[0] + outer[2] and inner[1] + inner[3] <= outer[1] + outer[3])


def _display_type(text):
    t = (text or "").strip()
    if _TIME_RE.match(t):
        return "Time Display"
    if _DATE_RE.match(t):
        return "Date Display"
    if is_value(t):
        return "Numeric Display"
    return None


def _files(e):
    return [f for f in (e.get("files") or "").split("|") if f]


def _stem(name):
    return name.rsplit(".", 1)[0]


def _added(stem, have):
    return next((stem + x for x in USER_EXT if stem + x in have), "")


def state_pictures(e, have=None):
    """[(file or "", file to make)] for state 0 and 1 of a button or lamp. Nothing is generated: a state Stitch
    did not draw is taken from the elements folder (`have`) if the user put it there, else left empty."""
    files = _files(e)
    have = set(files) if have is None else set(have)
    if not files:
        return []
    base, stem = files[0], _stem(files[0])
    if e["kind"] == "button":
        return [(base, ""), (_added(stem + "_pressed", have), stem + "_pressed.svg")]
    pic, hit = _box(e), _box(e, "hit_")
    if pic[2] > hit[2] or pic[3] > hit[3]:                    # glow: drawn lit
        return [(_added(stem + "_off", have), stem + "_off.svg"), (base, "")]
    return [(base, ""), (_added(stem + "_on", have), stem + "_on.svg")]


def missing_pictures(rows, elements, have=None):
    """The state pictures the table's buttons and lamps still need: Source, State, File (the name to give it),
    Size (its picture box), Like (the Stitch picture of the other state)."""
    by_id = {e["id"]: e for e in elements}
    out = []
    for r in rows:
        e = by_id.get(r["Source"].split()[0])
        if e is None or e["kind"] not in ("button", "lamp") or not (r.get("Picture 0") or r.get("Picture 1")):
            continue
        states = state_pictures(e, have)
        _, _, w, h = _box(e)
        for n, (f, make) in enumerate(states):
            if not f:
                out.append(dict(Source=r["Source"], State=n, File=make, Size=f"{w}x{h}",
                                Like=next(g for g, _ in states if g)))
    return out


def picture_files(rows, screen):
    """Every picture the table uses plus the screen's background picture: the bank's import list, sorted."""
    return sorted({r[c] for r in rows for c in ("Picture 0", "Picture 1") if r.get(c)} | {f"{screen}.svg"})


def read_outputs(folder: Path):
    """(elements, texts) as dicts, from a stitch2svg output folder of one screen."""
    def rows(name):
        p = Path(folder) / name
        if not p.exists():
            return []
        with open(p, encoding="utf-8-sig", newline="") as fh:
            return list(csv.DictReader(fh))
    return rows("elements.csv"), rows("text.csv")


def _to_touch_box(r, neighbour):
    """Move a picture-placed row to its touch box (its picture is squeezed into it), saying why."""
    hit = tuple(r["_hit"])
    if (r["X"], r["Y"], r["Width"], r["Height"]) == hit:
        return
    r.update(X=hit[0], Y=hit[1], Width=hit[2], Height=hit[3])
    note = f"placed at its touch box: its picture box overlaps {neighbour['Source']}"
    r["Notes"] = "; ".join(([r["Notes"]] if r["Notes"] else []) + [note])


def make_rows(elements, texts, page=(1024, 600), keep_keypad=False, pictures=False, have=None):
    """(table rows, skipped [(source, reason)]). Rows keep the page's paint order. pictures=True: buttons and
    lamps wear their Stitch pictures (see the module notes); `have` = file names in the elements folder."""
    skipped = []
    order = []                                    # (paint order, picture box, row or None)
    boxes = [_box(e) for e in elements]

    for i, e in enumerate(elements):
        kind, html_id, text = e["kind"], e.get("html_id", ""), (e.get("text") or "").strip()
        source = f"{e['id']} {html_id}".strip()
        hit = _box(e, "hit_")
        row = None
        states = state_pictures(e, have) if pictures and kind in ("button", "lamp") else []
        pics = bool(states)                       # no picture file at all: a plain, visible element
        if kind == "button":
            if html_id.startswith("key-") and not keep_keypad:
                skipped.append((source, "keypad key: a DIAScreen Numeric Entry pops up its own keypad "
                                        "(--keep-keypad draws them as buttons)"))
            else:
                bt = button_type(html_id, text)
                row = dict(Type=bt, Label=text, Notes="set the target screen by hand (a dropdown cell)"
                           if bt == "Goto Screen" else "")
                if pics:
                    row.update(Label="", Style="Invisible")
        elif kind == "lamp" and pictures and hit[2] < DECORATION and hit[3] < DECORATION:
            skipped.append((source, f"decoration (under {DECORATION} px): part of the background picture"))
        elif kind == "lamp" and pics:
            row = {"Type": "Graphic:State Graphic", "Label": "", "Data Type": "Bit", "State Counts": "2",
                   "Notes": "bit address in Read Address"}
        elif kind == "lamp":
            row = dict(Type="Simple Indicator", Label="", Notes="bit address in Read Address")
        elif kind == "slider":
            row = dict(Type="Slider", Label="", Notes=f"sample {text}" if text else "")
        elif kind == "indicator" and _display_type(text):
            row = dict(Type=_display_type(text), Label="", Notes=f"sample {text}")
        if row is not None and pics:
            pic = _box(e)
            row.update(X=pic[0], Y=pic[1], Width=pic[2], Height=pic[3], Source=source, _hit=hit)
            row.update({f"Picture {n}": f for n, (f, _) in enumerate(states)})
            gaps = [f"state {n} picture missing: make {make}" for n, (f, make) in enumerate(states) if not f]
            row["Notes"] = "; ".join(([row["Notes"]] if row["Notes"] else []) + gaps)
        elif row is not None:
            row.update(X=hit[0], Y=hit[1], Width=hit[2], Height=hit[3], Source=source)
        order.append((i, boxes[i], row))

    sliders = [boxes[i] for i, e in enumerate(elements) if e["kind"] == "slider"]
    panels = [boxes[i] for i, e in enumerate(elements) if e["kind"] == "panel"]
    for n, t in enumerate(texts, 1):
        dt = _display_type(t.get("text"))
        if not dt:
            continue                                  # plain words: drawn in the background picture
        x, y, w, h = _box(t)
        if pictures and any(0 <= y - (s[1] + s[3]) <= SCALE_GAP and _inside(s, p) and _inside((x, y, w, h), p)
                            for s in sliders for p in panels):
            skipped.append((f"T{n} {t['text'].strip()}", "slider scale label: part of the background picture"))
            continue
        box = (x - TEXT_PAD, y - TEXT_PAD, w + 2 * TEXT_PAD, h + 2 * TEXT_PAD)
        # A text is painted with the smallest element around it (its parent in the page).
        parents = [i for i, b in enumerate(boxes) if _inside((x, y, w, h), b)]
        at = min(parents, key=lambda i: boxes[i][2] * boxes[i][3]) + 0.5 if parents else -0.5
        order.append((at, box, dict(Type=dt, Label="", X=box[0], Y=box[1], Width=box[2], Height=box[3],
                                    Source=f"T{n} {t['text'].strip()}", Notes=f"sample {t['text'].strip()}",
                                    _align=(t.get("align") or "start").lower())))
    order.sort(key=lambda o: o[0])

    kept = []
    for k, (at, pic, row) in enumerate(order):
        if row is None:
            continue
        box = (row["X"], row["Y"], row["Width"], row["Height"])
        area = max(1, box[2] * box[3])
        cover = [(_inter(box, b), elements[int(a)]) for a, b, _ in order[k + 1:]
                 if a > at and not _inside(b, pic)]           # drawn later, and not drawn inside it
        worst = max(cover, key=lambda c: c[0], default=(0, None))
        if worst[0] / area > COVERED:
            skipped.append((row["Source"], f"covered by {worst[1]['id']} ({worst[1]['kind']}) in the Stitch "
                                           "design, so not visible there"))
            continue
        _grow(row, row.pop("_align", "center"), page)          # after the design check, before the page/overlaps
        box = (row["X"], row["Y"], row["Width"], row["Height"])
        if box[0] < 0 or box[1] < 0 or box[0] + box[2] > page[0] or box[1] + box[3] > page[1]:
            skipped.append((row["Source"], f"outside the {page[0]}x{page[1]} page"))
            continue
        for other in [r for r in kept if _inter(box, (r["X"], r["Y"], r["Width"], r["Height"]))]:
            if row.get("_hit") and other.get("_hit") and not _inter(row["_hit"], other["_hit"]):
                for r in (row, other):            # only their shadows/glows touch: both fit at their touch box
                    _to_touch_box(r, other if r is row else row)
                box = (row["X"], row["Y"], row["Width"], row["Height"])
                if not _inter(box, (other["X"], other["Y"], other["Width"], other["Height"])):
                    continue
            kept.remove(other)
            skipped.append((other["Source"], f"overlaps {row['Source']}, which is drawn on top of it"))
        kept.append(row)
    return [{c: r.get(c, "") for c in COLUMNS} for r in kept], skipped


def write_table(path: Path, rows, skipped, screen: str, missing=None) -> None:
    """The table for build_screen.py: .xlsx (sheets Screen + Skipped [+ Missing pictures]) or .csv (Screen
    only)."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=COLUMNS)
            w.writeheader()
            w.writerows(rows)
        return
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = "Screen"
    ws.append(COLUMNS)
    for r in rows:
        ws.append([r[c] for c in COLUMNS])
    head, fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A5F")
    addr = PatternFill("solid", fgColor="FFF2CC")              # the cells the user fills in
    for i, (c, width) in enumerate(zip(COLUMNS, [18, 18, 6, 6, 8, 8, 34, 34, 10, 10, 8, 16, 16, 26, 48]), 1):
        ws.cell(1, i).font, ws.cell(1, i).fill = head, fill
        ws.column_dimensions[get_column_letter(i)].width = width
        if c in ("Write Address", "Read Address"):
            for row in range(2, len(rows) + 2):
                ws.cell(row, i).fill = addr
    ws.freeze_panes = "A2"
    sk = wb.create_sheet("Skipped")
    sk.append(["Source", "Why it is not in the Screen sheet"])
    for s in skipped:
        sk.append(list(s))
    for i, width in ((1, 30), (2, 90)):
        sk.cell(1, i).font, sk.cell(1, i).fill = head, fill
        sk.column_dimensions[get_column_letter(i)].width = width
    if missing:
        mp = wb.create_sheet("Missing pictures")
        cols = ["Source", "State", "File", "Size", "Like"]
        mp.append(cols + ["What to do"])
        for m in missing:
            mp.append([m[c] for c in cols] + [f"draw state {m['State']} ({m['Size']} px, same canvas as "
                                              f"{m['Like']}), save it as {m['File']} in elements/, run "
                                              "stitch2table.py again"])
        for i, width in enumerate((22, 7, 36, 9, 34, 90), 1):
            mp.cell(1, i).font, mp.cell(1, i).fill = head, fill
            mp.column_dimensions[get_column_letter(i)].width = width
    wb.properties.title = f"{screen}: build_screen.py table"
    wb.save(path)
