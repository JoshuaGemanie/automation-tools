"""Turn the converted screens into build tables for DIAScreenAuto, all sharing ONE picture bank.

    python prep.py      (after stitch2svg -> svg_out/ and svg_bg/)

- addresses: internal memory, one per id across ALL screens (the same lamp/button id on two screens = the same
  address). Words $1, $2 ...; bits $100.0, $100.1 ... Written into each <screen>_addresses.csv (Address column),
  then stitch2table is rerun so the tables carry them.
- buttons: Style Invisible with no picture (the background shows the button); Goto Screen gets its target.
- lamps: 2-state State Graphic with the shared lamp_off.svg / lamp_on.svg (16 px).
- numeric/time displays: Style Transparent; the background (from svg_bg, live values hidden) has no sample digits.
- bank/: the 18 pictures of the shared bank (16 backgrounds + 2 lamps), bank.txt = the import list (sorted).
"""
import csv
import subprocess
import sys
from pathlib import Path

import openpyxl

HERE = Path(__file__).parent
S2D = Path(r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA")
sys.path.insert(0, str(S2D))
sys.path.insert(0, str(HERE))
from gen import SCREEN_NO as _NO, SCREENS as _S  # noqa: E402
SCREENS = [x.replace('-', '_') for x in _S]           # the converter's folder names
SCREEN_NO = {x.replace('-', '_'): n for x, n in _NO.items()}
from s2s.addresses import read_tracking, write_tracking, uses   # noqa: E402

OUT, BG, BANK = HERE / "svg_out", HERE / "svg_bg", HERE / "bank"
LAMP = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><circle cx="8" cy="8" r="8" fill="{}"/></svg>\n'
BUTTONS = ("Momentary", "Goto Screen", "Increment", "Decrement", "Toggle", "Set", "Reset", "Maintained")


def target(html_id):
    if html_id in ("nav-overview", "nav-back-overview"):
        n = 1
    elif html_id == "nav-recipes":
        n = 2
    elif html_id == "nav-alarms":
        n = 3
    elif html_id.startswith("nav-dev-"):
        n = SCREEN_NO[next(s for s in SCREENS if s.endswith("_dev_" + html_id[len("nav-dev-"):].replace("-", "_")))]
    else:
        raise SystemExit(f"no target screen for {html_id}")
    return f"{n} - Screen_{n}"


def stitch2table(s):
    r = subprocess.run([sys.executable, "stitch2table.py", str(OUT / s)], cwd=S2D, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    return r.stdout


def main():
    # 1. tables with placeholders, to learn every row
    for s in SCREENS:
        stitch2table(s)
    # 2. one internal address per id (or per value text on its screen)
    words, bits, addr = 1, 0, {}
    for s in SCREENS:
        path = OUT / s / f"{s}_addresses.csv"
        track = read_tracking(path)
        for t in track:
            if t["Uses"] == "-":
                continue
            src = t["Source"].split(" ", 1)
            key = src[1] if src[0].startswith("E") and len(src) > 1 else f"{s} {t['Source']}"
            if t["Type"] in ("Increment", "Decrement"):
                continue
            if key not in addr:
                if t["Kind"] == "bit":
                    addr[key] = f"${100 + bits // 16}.{bits % 16}"
                    bits += 1
                else:
                    addr[key] = f"${words}"
                    words += 1
            t["Address"] = addr[key]
        write_tracking(path, track)
        print(stitch2table(s).splitlines()[1].strip(), f"[{s}]")
    # 3. the shared bank
    BANK.mkdir(exist_ok=True)
    for s in SCREENS:
        (BANK / f"{s}.svg").write_bytes((BG / f"{s}.svg").read_bytes())
    (BANK / "lamp_off.svg").write_text(LAMP.format("#C3C5D7"), encoding="utf-8")
    (BANK / "lamp_on.svg").write_text(LAMP.format("#16A34A"), encoding="utf-8")
    files = sorted(p.name for p in BANK.iterdir())
    (HERE / "bank.txt").write_text("\n".join(files) + "\n", encoding="utf-8")
    print(len(files), "pictures in the bank")
    # 4. finish each table: pictures, styles, targets, +/- addresses
    for s in SCREENS:
        wb = openpyxl.load_workbook(OUT / s / f"{s}_table.xlsx")
        ws = wb["Screen"] if "Screen" in wb.sheetnames else wb.worksheets[0]
        head = [c.value for c in ws[1]]
        if "Goto Screen" not in head:
            ws.cell(1, len(head) + 1, "Goto Screen")
            head.append("Goto Screen")
        col = {h: i + 1 for i, h in enumerate(head)}
        rows = []
        for r in range(2, ws.max_row + 1):
            v = {h: ws.cell(r, col[h]).value for h in head}
            if v.get("Type"):
                rows.append((r, v))
        displays = [(r, v) for r, v in rows if "Numeric Display" in v["Type"]]
        for r, v in rows:
            typ = v["Type"].split(":")[-1].strip()
            hid = (v.get("Source") or "").split(" ", 1)[-1]
            put = lambda h, x: setattr(ws.cell(r, col[h]), "value", x)
            if typ in BUTTONS:
                put("Picture 0", None), put("Picture 1", None), put("Style", "Invisible"), put("Label", None)
                if typ == "Goto Screen":
                    put("Goto Screen", target(hid))
                if typ in ("Increment", "Decrement"):           # the value box in the same row of the page
                    cy = int(v["Y"]) + int(v["Height"]) / 2
                    d = min(displays, key=lambda d: abs(int(d[1]["Y"]) + int(d[1]["Height"]) / 2 - cy))
                    put("Write Address", d[1]["Read Address"])
            elif typ == "State Graphic":
                put("Picture 0", "lamp_off.svg"), put("Picture 1", "lamp_on.svg")
                put("Width", 16), put("Height", 16)
            elif typ in ("Numeric Display", "Time Display"):
                put("Style", "Transparent")
        wb.save(OUT / s / f"{s}_build.xlsx")
        kinds = {}
        for _, v in rows:
            kinds[v["Type"].split(":")[-1]] = kinds.get(v["Type"].split(":")[-1], 0) + 1
        print(f"{SCREEN_NO[s]:2d} {s:22s} {len(rows):2d} rows  {kinds}")


if __name__ == "__main__":
    main()
