"""Bag maker test HMI -> DIAScreen build files (one shared picture bank, one table per screen).

    python gen.py      (the approved pages)
    python build.py    -> build/

What it makes:
  build/<screen>/code.html   build variant of each page: lamps OFF (grey), no sample values, no selected mode,
                             mode pill and line-selector chip left blank (State Graphics go there)
  build/svg_out/<screen>.svg the background (stitch2svg --no-elements)
  build/pictures/            the 14 pictures of bank BMTEST: 5 backgrounds, lamp_off/green/amber/red,
                             mode_0/1/2 (MANUAL/AUTO/WASH pill), sel_0/1 (line selector chip)
  build/pictures.txt         the import list (alphabetical = the bank's order)
  build/<n>_<screen>.xlsx    build_screen.py table: every element at its box, with its PLC address
Buttons are invisible touch areas over the background artwork; lamps share 4 pictures; values are live
Numeric Displays / Entries. Addresses come from GVL_HMI.csv, OUTPUTS.CSV and Sim_IO/INPUTS_SIM.CSV (sim build).
"""
import csv
import pathlib
import re
import shutil
import subprocess
import sys

from openpyxl import Workbook
from playwright.sync_api import sync_playwright

B = pathlib.Path(__file__).resolve().parent
OUT = B / ("build_conv" if "--conv" in sys.argv else "build")
PLC = pathlib.Path(r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\projects\Template\Conveyor_Ishida_BagMaker")
S2S = pathlib.Path(r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA")
SCREENS = {"home": (1, "Home"), "bm_infeed": (2, "BM Infeed"), "bagmaker": (3, "Bag Maker"),
           "alarms": (4, "Alarms"), "sim": (5, "Simulator"),
           "cv01": (6, "Incline Elevator"), "cv02": (7, "Reject Conveyor"), "cv04": (8, "4-Station Conveyor"),
           "cv08": (9, "Bagger Outfeed"), "cv09": (10, "S-Curve"), "cv10": (11, "Main Transfer"),
           "cv12": (12, "End Curve"), "cv15": (13, "X-ray Outfeed"),
           # Update 12 - vacuum sealer branch
           "cv16": (15, "Checkweigher Feed"), "cv18": (16, "Line 3 S-Curve"), "sg": (17, "Singulator"),
           "cw": (18, "Checkweigher"), "vs": (19, "Vacuum Sealer")}   # 14 = Recipes (made in DIAScreen)
ALL_SCREENS = dict(SCREENS)
CONV = [k for k in SCREENS if k.startswith("cv") and k not in ("cv16", "cv18")]   # the 8 of build_conv
U12 = ["cv16", "cv18", "sg", "cw", "vs"]                                          # python build.py --u12
# python build.py --conv: only the 8 conveyor screens (6-13) + the new Home Goto rows, into build_conv/,
# with their own bank BMTEST3 (8 backgrounds + lamps + mode pill + E-stop text = 17 pictures)
CONV_MODE = "--conv" in sys.argv
if CONV_MODE:
    SCREENS = {k: v for k, v in SCREENS.items() if k == "home" or k in CONV}
GOTO = {"nav-overview": "home", "nav-back-overview": "home", "nav-alarms": "alarms",
        "nav-dev-bm-infeed": "bm_infeed", "nav-dev-bm-infeed-row": "bm_infeed",
        "nav-dev-bagmaker": "bagmaker", "nav-dev-bagmaker-row": "bagmaker",
        "nav-sim": "sim", "nav-back-bagmaker": "bagmaker",
        **{f"nav-dev-{d}{r}": k for d, k in {"elevator": "cv01", "reject": "cv02", "4st-conv": "cv04",
                                              "outfeed": "cv08", "scurve": "cv09", "main": "cv10", "end": "cv12",
                                              "xray-outfeed": "cv15", "cw-feed": "cv16", "l3-scurve": "cv18",
                                              "singulator": "sg", "checkweigher": "cw", "vac": "vs"}.items()
           for r in ("", "-row")}}
NEW_HOME_GOTO = [i for i, k in GOTO.items() if i.startswith("nav-dev-") and k in CONV]
COLOUR = {"green": "#16A34A", "amber": "#F59E0B", "red": "#DC2626"}
OFF = "#C3C5D7"
MIN_LAMP = 14


def screen_name(s):
    n, name = ALL_SCREENS[s]
    return f"{n} - {name}"


# ------------------------------------------------------------------ PLC variables (sim build)
def variables():
    out = {}
    for f in [PLC / "GVL_HMI.csv", PLC / "OUTPUTS.CSV", PLC / "Sim_IO" / "INPUTS_SIM.CSV"]:
        with open(f, encoding="ascii") as fh:
            for r in csv.DictReader(fh):
                out[r["Identifiers"]] = (r["Address"], r["Type"])
    return out


# ------------------------------------------------------------------ build variant of each page
def variant(html, screen):
    # lamps OFF
    html = re.sub(r'(<span class="lamp"[^>]*?background:)#[0-9A-Fa-f]{6}', r"\1" + OFF, html)
    # no selected mode / line
    for i in ("btn-mode-auto", "btn-mode-manual", "btn-mode-wash", "btn-selector-bm", "btn-selector-vac"):
        html = html.replace(f'id="{i}" class="on"', f'id="{i}"')
    # values blank (the Numeric Display / Entry shows the live value)
    html = re.sub(r'(<span class="v" id="val-[^"]+">)[^<]*(</span>)', r"\1\2", html)
    html = re.sub(r'(<div class="ebox" id="val-[^"]+"[^>]*><span class="v"[^>]*>)[^<]*(</span>)', r"\1\2", html)
    # the DIAScreen elements show tenths (Fractional Digits 1), so every 0.1 s value is labelled plain "s"
    html = html.replace('<span class="u">x0.1 s</span>', '<span class="u">s</span>')
    html = html.replace('<span class="ms" style="font-size:18px">schedule</span>14:32:05',
                        '<span id="clock-time" style="display:inline-block;width:103px;height:32px"></span>')
    css = ("#ind-mode{width:96px;visibility:hidden}#ind-selector{visibility:hidden}"
           ".v:empty{display:inline-block;min-width:72px;height:30px;vertical-align:bottom}"
           ".ebox .v:empty{min-width:0;flex:1}")
    return html.replace("</style>", css + "</style>", 1)


def tags():
    rows = {}
    with open(B / "tags.csv", encoding="ascii") as fh:
        for r in csv.DictReader(fh):
            rows.setdefault(r["Screen"], []).append(r)
    return rows


# ------------------------------------------------------------------ pictures
LAMP_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20">'
            '<circle cx="10" cy="10" r="10" style="fill:{c}"/></svg>')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "pictures").mkdir(parents=True)
    var = variables()
    tg = tags()
    for s in SCREENS:
        d = OUT / s
        d.mkdir()
        (d / "code.html").write_text(variant((B / s / "code.html").read_text(encoding="utf-8"), s), encoding="utf-8")
    shutil.copy(B / "home" / "line_layout.png", OUT / "home" / "line_layout.png")

    # boxes of every element + state pictures of the mode pill and the selector chip
    boxes = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1024, "height": 600})
        for s in SCREENS:
            pg.goto((OUT / s / "code.html").as_uri())
            pg.wait_for_load_state("networkidle")       # web fonts: measuring before they load shifts boxes
            pg.evaluate("document.fonts.ready.then(() => 1)")
            pg.wait_for_timeout(1500)
            ids = [r["Element id"] for r in tg[s]] + ["clock-time"]
            boxes[s] = pg.evaluate("""ids => Object.fromEntries(ids.map(i => {
                const e = document.getElementById(i); if (!e) return [i, null];
                const r = e.getBoundingClientRect(); const u = e.querySelector('.u');
                const ur = u ? u.getBoundingClientRect() : null;
                return [i, [r.x, r.y, r.width, r.height, ur ? ur.x : null]]; }))""", ids)
            # E-stop card text (state graphic on M400: 0 PRESSED in red, 1 OK - HARDWIRED)
            boxes[s]["ind-estop"] = pg.evaluate("""() => { const l = document.getElementById('lamp-estop');
                const d = l.nextElementSibling.getBoundingClientRect(), c = l.parentElement.getBoundingClientRect();
                const x = Math.floor(d.x), y = Math.floor(c.y) + 2;
                return [x, y, Math.floor(c.x + c.width) - 2 - x, Math.floor(c.y + c.height) - 2 - y, null]; }""")
            if not (OUT / "pictures" / "estop_ok.png").exists():
                b = boxes[s]["ind-estop"]
                clip = dict(x=b[0], y=b[1], width=b[2], height=b[3])
                pg.screenshot(path=str(OUT / "pictures" / "estop_ok.png"), clip=clip)
                pg.evaluate("""() => { const v = document.getElementById('lamp-estop').nextElementSibling.children[1];
                    v.textContent = 'PRESSED'; v.style.color = '#DC2626'; }""")
                pg.screenshot(path=str(OUT / "pictures" / "estop_pressed.png"), clip=clip)
            if s == "home" and not CONV_MODE:
                # line selector highlight (state graphic on D8 under the two invisible buttons)
                sb = pg.evaluate("""() => ['btn-selector-bm', 'btn-selector-vac'].map(i => {
                    const r = document.getElementById(i).getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })""")
                x0, y0 = int(sb[0][0]), int(sb[0][1])
                boxes[s]["ind-selector-btns"] = [x0, y0, int(sb[1][0] + sb[1][2]) - x0, int(sb[0][3]), None]
                clip = dict(x=x0, y=y0, width=int(sb[1][0] + sb[1][2]) - x0, height=int(sb[0][3]))
                for n, i in enumerate(["btn-selector-bm", "btn-selector-vac"]):
                    pg.evaluate("""i => ['btn-selector-bm', 'btn-selector-vac'].forEach(
                        b => document.getElementById(b).classList.toggle('on', b === i))""", i)
                    pg.screenshot(path=str(OUT / "pictures" / f"selector_{n}.png"), clip=clip)
                pg.evaluate("() => ['btn-selector-bm', 'btn-selector-vac'].forEach(b => document.getElementById(b).classList.remove('on'))")
            if s == "home":
                for n, (txt, col) in enumerate([("MANUAL", COLOUR["amber"]), ("AUTO", COLOUR["green"]), ("WASH", "#003FB1")]):
                    pg.evaluate("""([t, c]) => { const e = document.getElementById('ind-mode'); e.style.visibility = 'visible';
                        e.innerHTML = `<span class="lamp" style="width:10px;height:10px;background:${c}"></span>${t}`; }""", [txt, col])
                    pg.locator("#ind-mode").screenshot(path=str(OUT / "pictures" / f"mode_{n}.png"))
                for n, txt in enumerate(["→ BM", "→ VAC"]):
                    pg.evaluate("t => { const e = document.getElementById('ind-selector'); e.style.visibility = 'visible'; e.textContent = t; }", txt)
                    pg.locator("#ind-selector").screenshot(path=str(OUT / "pictures" / f"sel_{n}.png"))
        br.close()

    # backgrounds
    r = subprocess.run([sys.executable, str(S2S / "stitch2svg.py"), str(OUT), "-o", str(OUT / "svg_out"), "--no-elements"],
                       cwd=S2S, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout[-2000:] + r.stderr[-2000:])
    for s in SCREENS:
        shutil.copy(OUT / "svg_out" / f"{s}.svg", OUT / "pictures" / f"{s}.svg")
    (OUT / "pictures" / "lamp_off.svg").write_text(LAMP_SVG.format(c=OFF))
    for k, c in COLOUR.items():
        (OUT / "pictures" / f"lamp_{k}.svg").write_text(LAMP_SVG.format(c=c))
    if CONV_MODE:                                  # Home keeps its own bank: only the conveyor screens' pictures
        for f in ["home.svg", "sel_0.png", "sel_1.png"]:
            (OUT / "pictures" / f).unlink()
    pics = sorted(f.name for f in (OUT / "pictures").iterdir())
    (OUT / "pictures.txt").write_text("\n".join(pics) + "\n")

    # tables
    head = ["Type", "Label", "X", "Y", "Width", "Height", "Picture 0", "Picture 1", "Picture 2", "Style", "Data Type",
            "State Counts", "Write Address", "Read Address", "Size", "Goto Screen", "Source", "Notes", "#Tag"]
    problems = []
    for s, (n, _) in SCREENS.items():
        rows = []
        for t in tg[s]:
            i, v, note = t["Element id"], t["Variable"], t["Notes"]
            b = boxes[s].get(i)
            if not b:
                problems.append(f"{s}: no box for {i}")
                continue
            x, y, w, h, ux = b
            addr = ""
            if v:
                if v not in var:
                    problems.append(f"{s}: {i} -> {v} not in the variable lists")
                    continue
                addr = var[v][0]
            m = re.search(r"address (D\d+\.\d+)", note)
            if m:
                addr = m.group(1)
            row = dict(X=round(x), Y=round(y), Width=round(w), Height=round(h), Source=i, **{"#Tag": v})
            if i.startswith("lamp-"):
                col = next((k for k in COLOUR if k in note), "green")
                if w < MIN_LAMP:                       # DIAScreen needs a few px to draw: grow it round its centre
                    cx, cy = x + w / 2, y + h / 2
                    row.update(X=round(cx - MIN_LAMP / 2), Y=round(cy - MIN_LAMP / 2), Width=MIN_LAMP, Height=MIN_LAMP)
                row.update(Type="Graphic:State Graphic", **{"Data Type": "Bit", "State Counts": 2,
                           "Picture 0": "lamp_off.svg", "Picture 1": f"lamp_{col}.svg", "Read Address": addr})
                if i == "lamp-estop":                  # E-stop pressed = red, not grey
                    row["Picture 0"] = "lamp_red.svg"
                order = 0
            elif i == "ind-mode":
                row.update(Type="Graphic:State Graphic", **{"Data Type": "LSB (Support State 0)", "State Counts": 3,
                           "Picture 0": "mode_0.png", "Picture 1": "mode_1.png", "Picture 2": "mode_2.png",
                           "Read Address": addr, "Notes": "D0 0 MANUAL, 1 AUTO (bit 0), 2 WASH (bit 1)"})
                order = 0
            elif i == "ind-selector":
                row.update(Type="Graphic:State Graphic", **{"Data Type": "Word", "State Counts": 2,
                           "Picture 0": "sel_0.png", "Picture 1": "sel_1.png", "Read Address": addr})
                order = 0
            elif i.startswith("val-") and "Entry" in note:
                if ux:
                    row["Width"] = round(ux - x - 4)
                row.update(Type="Numeric Entry", **{"Write Address": addr, "Read Address": addr,
                           "Notes": "x100 ms: the display shows tenths of a second as a whole number"})
                order = 1
            elif i.startswith("val-"):
                row.update(Type="Numeric Display", Style="Transparent", **{"Read Address": addr})
                if "DINT" in note:
                    row["Notes"] = "DINT: set Data Type to Double Word by hand (Detail...)"
                order = 1
            elif i.startswith("nav-"):
                tgt = GOTO.get(i)
                if not tgt:
                    continue                           # no screen in this build (nav-recipes)
                row.update(Type="Goto Screen", Style="Invisible", **{"Goto Screen": screen_name(tgt)})
                if i.endswith("-row"):                 # legend rows: 22 px buttons on an 18 px pitch
                    row.update(Y=row["Y"] + 2, Height=17)
                order = 3
            elif i.startswith("btn-"):
                if i == "btn-alarm-ack":
                    continue                           # the panel's own alarm acknowledge: set by hand
                kind = "Maintained" if note.startswith("Maintained") else "Momentary"
                row.update(Type=kind, Style="Invisible", **{"Write Address": addr})
                if kind == "Maintained":
                    row["Read Address"] = addr
                order = 2
            else:
                continue
            rows.append((order, row))
        eb = boxes[s]["ind-estop"]
        rows.append((0, dict(Type="Graphic:State Graphic", X=eb[0], Y=eb[1], Width=eb[2], Height=eb[3],
                             **{"Data Type": "Bit", "State Counts": 2, "Picture 0": "estop_pressed.png",
                                "Picture 1": "estop_ok.png", "Read Address": var["i_xEStop"][0]},
                             Source="ind-estop", **{"#Tag": "i_xEStop"})))
        # The line selector highlight (selector_0/1.png, a Word State Graphic on D8 at boxes["home"]
        # ["ind-selector-btns"]) lies UNDER the two invisible selector buttons. build_screen refuses overlapping
        # rows, so it isn't a table row: copy a State Graphic, set its box and pictures, Send to Back, then
        # send the background to the back again (done by hand on 2026-12-05).
        cb = boxes[s]["clock-time"]
        rows.append((1, dict(Type="Time Display", X=round(cb[0]), Y=round(cb[1]), Width=103, Height=32,
                             Style="Transparent", Source="clock")))
        rows.sort(key=lambda r: r[0])
        # a button that holds lamps (nav row, legend row) ends just before its first lamp: no overlaps
        graphics = [r for o, r in rows if o == 0]
        for o, r in rows:
            if o < 2:
                continue
            inside = [g for g in graphics if g["X"] < r["X"] + r["Width"] and g["X"] + g["Width"] > r["X"]
                      and g["Y"] < r["Y"] + r["Height"] and g["Y"] + g["Height"] > r["Y"]]
            if inside:
                r["Width"] = min(g["X"] for g in inside) - 2 - r["X"]
                r["Notes"] = "shortened to end before its lamps"
        if CONV_MODE and s == "home":                 # only the new Goto buttons (Home is built already)
            rows = [(o, r) for o, r in rows if r.get("Source") in NEW_HOME_GOTO]
        wb = Workbook()
        ws = wb.active
        ws.title = "Screen"
        ws.append(head)
        for _, r in rows:
            ws.append([r.get(h, None) for h in head])
        wb.save(OUT / f"{n}_{s}.xlsx")
        print(f"{n}_{s}.xlsx: {len(rows)} elements")
    print(f"bank BMTEST: {len(pics)} pictures -> {OUT / 'pictures.txt'}")
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(problems))
        sys.exit(1)


if __name__ == "__main__":
    main()
