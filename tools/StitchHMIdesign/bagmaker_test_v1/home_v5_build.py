"""Home v5 -> the files to put it into the DIAScreen project (screen 1), mostly without the mouse.

    python ../sample_home_v5/gen.py home/code.html home_v5     (the page: real Home + v5 changes)
    python home_v5_build.py                                     -> build_home_v5/

build_home_v5/
  boxes_old.json, boxes_new.json   every element id's box on the old Home and on Home v5 (build variant)
  pictures/home_v5.svg             the new background (stitch2svg --no-elements)
  pictures/selv5_0.png, selv5_1.png line selector highlight, BAG MAKER / VACUUM SEALER (new size)
  pictures.txt                     import list for bank HOMEV5 (alphabetical = the bank's order)
Then home_v5_dpa.py moves the existing screen-1 elements and adds the Line 1 elements in a copy of the .dpa.
"""
import json
import pathlib
import shutil
import subprocess
import sys

from playwright.sync_api import sync_playwright

import build as bm        # bagmaker build.py: variant(), tags(), S2S

B = pathlib.Path(__file__).resolve().parent
OUT = B / "build_home_v5"
NEW_IDS = ["btn-line1-start", "btn-line1-stop", "lamp-line1"]


def measure(pg, html_dir, ids, shots=None):
    pg.goto((html_dir / "code.html").as_uri())
    pg.wait_for_load_state("networkidle")
    pg.evaluate("document.fonts.ready.then(() => 1)")
    pg.wait_for_timeout(1500)
    boxes = pg.evaluate("""ids => Object.fromEntries(ids.map(i => {
        const e = document.getElementById(i); if (!e) return [i, null];
        const r = e.getBoundingClientRect(); return [i, [r.x, r.y, r.width, r.height]]; }))""", ids)
    boxes["ind-estop"] = pg.evaluate("""() => { const l = document.getElementById('lamp-estop');
        const d = l.nextElementSibling.getBoundingClientRect(), c = l.parentElement.getBoundingClientRect();
        const x = Math.floor(d.x), y = Math.floor(c.y) + 2;
        return [x, y, Math.floor(c.x + c.width) - 2 - x, Math.floor(c.y + c.height) - 2 - y]; }""")
    sb = pg.evaluate("""() => ['btn-selector-bm', 'btn-selector-vac'].map(i => {
        const r = document.getElementById(i).getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })""")
    x0, y0 = int(sb[0][0]), int(sb[0][1])
    boxes["ind-selector-btns"] = [x0, y0, int(sb[1][0] + sb[1][2]) - x0, int(sb[0][3])]
    if shots:
        clip = dict(x=x0, y=y0, width=boxes["ind-selector-btns"][2], height=boxes["ind-selector-btns"][3])
        for n, i in enumerate(["btn-selector-bm", "btn-selector-vac"]):
            pg.evaluate("""i => ['btn-selector-bm', 'btn-selector-vac'].forEach(
                b => document.getElementById(b).classList.toggle('on', b === i))""", i)
            pg.screenshot(path=str(shots / f"selv5_{n}.png"), clip=clip)
        pg.evaluate("() => ['btn-selector-bm', 'btn-selector-vac'].forEach(b => document.getElementById(b).classList.remove('on'))")
    return boxes


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "pictures").mkdir(parents=True)
    ids = [r["Element id"] for r in bm.tags()["home"]] + ["clock-time"]
    for name, src in (("old", B / "home"), ("home_v5", B / "home_v5")):
        d = OUT / name
        shutil.copytree(src, d)
        (d / "code.html").write_text(bm.variant((src / "code.html").read_text(encoding="utf-8"), "home"),
                                     encoding="utf-8")
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1024, "height": 600})
        old = measure(pg, OUT / "old", ids)
        new = measure(pg, OUT / "home_v5", ids + NEW_IDS, shots=OUT / "pictures")
        br.close()
    (OUT / "boxes_old.json").write_text(json.dumps(old, indent=1))
    (OUT / "boxes_new.json").write_text(json.dumps(new, indent=1))
    shutil.rmtree(OUT / "old")
    r = subprocess.run([sys.executable, str(bm.S2S / "stitch2svg.py"), str(OUT / "home_v5"), "-o", str(OUT / "svg_out"),
                        "--no-elements"], cwd=bm.S2S, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout[-2000:] + r.stderr[-2000:])
    print(r.stdout[-600:])
    svg = next((OUT / "svg_out").glob("*.svg"))
    shutil.copy(svg, OUT / "pictures" / "home_v5.svg")
    kb = (OUT / "pictures" / "home_v5.svg").stat().st_size // 1024
    pics = sorted(f.name for f in (OUT / "pictures").iterdir())
    (OUT / "pictures.txt").write_text("\n".join(pics) + "\n")
    missing = [i for i in ids + NEW_IDS if not new.get(i) and i != "nav-recipes"]
    print(f"background {kb} KB (keep under ~900 KB: DIAScreen crashed on a 1.1 MB one), pictures: {pics}")
    if missing:
        print("no box on Home v5 for:", missing)


if __name__ == "__main__":
    main()
