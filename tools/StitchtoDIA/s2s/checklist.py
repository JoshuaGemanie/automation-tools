"""Excel build checklist: one row per element and text run, in Stitch (document) order."""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .diascreen import BUTTON, DATE, LAMP, NUMERIC, PICTURE, SLIDER, TEXT, TIME, map_element, map_text
from .elements import Element, TextRun

EMPTY, DONE = "☐", "☑"
HEADERS = ["Done", "ID", "Element name", "DIAScreen object", "DIAScreen settings", "SVG files", "SVG states",
           "X", "Y", "W", "H", "Touch box", "Notes"]
WIDTHS = [7, 7, 26, 28, 70, 42, 22, 7, 7, 7, 7, 14, 36]
HEAD_ROW = 4
THIN = Side(style="thin", color="D0D4DA")


def _short(s: str, n: int = 48) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def _nearest_text(el: Element, texts: list[TextRun]) -> str:
    """Closest text run to a nameless piece (a lamp or icon is named after the label beside it)."""
    if not texts:
        return ""
    cx, cy = el.box[0] + el.box[2] / 2, el.box[1] + el.box[3] / 2
    def dist(t):
        x, y, w, h = t.box
        dx = max(x - cx, 0, cx - (x + w)); dy = max(y - cy, 0, cy - (y + h))
        return dx * dx + dy * dy
    return min(texts, key=dist).text


def _name(el: Element, row: dict, texts: list[TextRun]) -> str:
    label = row.get("text") or el.text or ""
    if el.kind == "slider":                          # its "text" is just the current value
        return el.html_id or "Slider"
    if el.kind == "icon" and (el.box[2] > 100 or el.box[3] > 100):
        return f"Diagram ({el.html_id})" if el.html_id else f"Diagram {el.id}"
    if el.kind == "panel":
        return _short(el.html_id or label or _nearest_text(el, texts) or "panel")
    if label:
        base = _short(label)
        return base + (f"  ({el.html_id})" if el.html_id and el.html_id.lower() != label.lower() else "")
    if el.html_id:
        return el.html_id
    near = _nearest_text(el, texts)
    return f"{el.kind.capitalize()} by “{_short(near, 28)}”" if near else el.kind.capitalize()


def _states(row: dict) -> str:
    states = [s for s in (row.get("states") or "").split("|") if s]
    out = []
    for s in states:
        if s == "pressed" and row.get("generated_pressed") == "yes":
            out.append("pressed (generated)")
        else:
            out.append(s)
    return " + ".join(out)


def _notes(row: dict) -> str:
    notes = []
    if row.get("problems"):
        notes.append(row["problems"])
    try:
        if float(row.get("qt5_mismatch") or 0) > 3:
            notes.append(f"Qt5 preview differs {row['qt5_mismatch']}%: check the _states.png")
    except ValueError:
        pass
    return "; ".join(notes)


def write_checklist(path: Path, screen: str, els: list[Element], rows: list[dict], texts: list[TextRun]) -> None:
    by_id = {r["id"]: r for r in rows}
    entries = []                                   # (order, is_text, [cells])
    for el in els:
        r = by_id.get(el.id)
        if not r:
            continue
        files = [f for f in (r.get("files") or "").split("|") if f]
        differs = (r.get("hit_x"), r.get("hit_y"), r.get("hit_w"), r.get("hit_h")) != (r["x"], r["y"], r["w"], r["h"])
        obj, settings = map_element(el.kind, el.html_id, r.get("text") or el.text, files,
                                    {"yes": True, "no": False}.get(r.get("generated_pressed")), bool(differs and r.get("hit_w") != ""))
        if not files:
            settings = "Export failed: no SVG written. " + settings
        touch = f'{r.get("hit_x")},{r.get("hit_y")} {r.get("hit_w")}x{r.get("hit_h")}' if differs else "same as picture"
        entries.append((el.order, False, [EMPTY, el.id, _name(el, r, texts), obj, settings, "\n".join(files) or "(none)", _states(r),
                                   r["x"], r["y"], r["w"], r["h"], touch, _notes(r)]))
    for t in texts:
        obj, settings = map_text(t.text, t.font_family, t.font_px, t.font_weight, t.color, t.align)
        x, y, w, h = t.box
        entries.append((t.order, True, ["", "", t.text, obj, settings, "(none: native object)", "-", x, y, w, h,
                                        "same as picture", ""]))
    entries.sort(key=lambda e: e[0])
    n_text = 0
    for _, is_text, cells in entries:               # text rows are numbered in document order
        cells[0] = EMPTY
        if is_text:
            n_text += 1
            cells[1] = f"T{n_text:02d}"

    wb = Workbook()
    ws = wb.active
    ws.title = "Checklist"
    first, last = HEAD_ROW + 1, HEAD_ROW + max(1, len(entries))
    ws["A1"] = f"DIAScreen build checklist: {screen}"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "Progress"
    ws["A2"].font = Font(bold=True)
    ws["B2"] = f'=COUNTIF(A{first}:A{last},"{DONE}")&" of "&COUNTA(B{first}:B{last})&" done"'
    ws["A3"] = ("Tick the Done column (dropdown) as you build each object. Order = Stitch document order. "
                "Place everything over the full-screen picture at 0,0; X/Y/W/H are panel pixels.")
    ws["A3"].font = Font(italic=True, color="555555")
    for c, h in enumerate(HEADERS, 1):
        cell = ws.cell(HEAD_ROW, c, h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3A5F")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r, (_, _t, cells) in enumerate(entries, first):
        for c, v in enumerate(cells, 1):
            cell = ws.cell(r, c, v)
            cell.alignment = Alignment(vertical="top", wrap_text=c in (3, 5, 6, 7, 13),
                                       horizontal="center" if c in (1, 2, 8, 9, 10, 11) else "left")
            cell.border = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
        ws.cell(r, 1).font = Font(size=14)
        ws.cell(r, 4).font = Font(bold=True)
    for c, w in enumerate(WIDTHS, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.row_dimensions[HEAD_ROW].height = 22
    dv = DataValidation(type="list", formula1=f'"{EMPTY},{DONE}"', allow_blank=False)
    dv.add(f"A{first}:A{last}")
    ws.add_data_validation(dv)
    ws.conditional_formatting.add(f"A{first}:M{last}", FormulaRule(
        formula=[f'$A{first}="{DONE}"'], fill=PatternFill("solid", bgColor="E6F4EA"), font=Font(color="7A8B7E", strike=True)))
    ws.freeze_panes = f"D{first}"
    ws.auto_filter.ref = f"A{HEAD_ROW}:M{last}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = f"{HEAD_ROW}:{HEAD_ROW}"

    nt = wb.create_sheet("Notes")
    lines = [
        ("How to use", ""),
        ("1", "Import <screen>.svg and every SVG listed in the checklist into DIAScreen's Picture Bank."),
        ("2", "Place <screen>.svg as the first picture at X=0, Y=0 (the reference layer)."),
        ("3", "Work down the list: add the DIAScreen object named in column D at X/Y/W/H and apply the settings in column E."),
        ("4", "Tick the Done box. Hide the reference picture at the end."),
        ("", ""),
        ("Object", "Used for"),
        (BUTTON, "buttons: Button Type is a suggestion from the name (Goto Screen, Increment, Decrement, otherwise Momentary)"),
        (LAMP, "small round status dots; only one look is exported (ON)"),
        (SLIDER, "range sliders; the SVG is the track, the thumb is set in DIAScreen"),
        (PICTURE, "status pills, cards/panels and icons: static artwork, single state"),
        (NUMERIC, "labels whose text looks like a live value (number + optional unit)"),
        (TIME, "labels that look like a clock time (e.g. 14:28:09 UTC): link to the RTC or a PLC time register"),
        (DATE, "labels that look like a date"),
        (TEXT, "all other labels, with the font, size, weight and colour from Stitch"),
        ("", ""),
        ("Names", "DIAScreen 1.9 Element menu names. If your version labels an element differently, the choice per kind lives in s2s/diascreen.py."),
    ]
    for i, (a, b) in enumerate(lines, 1):
        nt.cell(i, 1, a).font = Font(bold=a in ("How to use", "Object"))
        nt.cell(i, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
    nt.column_dimensions["A"].width = 30
    nt.column_dimensions["B"].width = 110
    wb.save(path)
