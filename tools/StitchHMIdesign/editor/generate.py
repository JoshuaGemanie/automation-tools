"""Screen editor -> new screen images (and an edited copy of the DIAScreen project).

    python generate.py PAGE_FOLDER [--dpa-in IN.dpa --dpa-out OUT.dpa] [--no-render]

For the page (a folder with code.html, its edits already saved by the editor):
  <page>/screen.png                     the mock-up, with the edits (render.py)
  <page>/generated/background.svg       the DIAScreen background (stitch2svg --no-elements; bag maker pages use
                                        their build variant: lamps off, values blank, as build.py makes them)
  <page>/generated/boxes_before.json    every DIAScreen element id's box without / with the edits
  <page>/generated/boxes_after.json
  <page>/generated/moved.csv            the DIAScreen elements the edits moved, resized or hid
  <page>/generated/NEXT_STEPS.txt       what is still to do in DIAScreen

With --dpa-in / --dpa-out (bag maker pages only): OUT.dpa = IN.dpa with the elements of EVERY edited bag maker
page moved to their new boxes. Each element is found near its box without the edits (same element type) and
shifted by how far its box moved; one found at its new box already is left alone, so a project that has some
of the moves in it already is fine. Pictures are not changed: the new background still has to go in by mouse.
"""
import argparse
import csv
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
BM = ROOT / "bagmaker_test_v1"
S2S = pathlib.Path(r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\StitchtoDIA")
sys.path.insert(0, str(HERE))
sys.path.insert(0, r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto")
import edits_layer  # noqa: E402

ID_RE = r"^(nav|btn|lamp|val|ind|clock)-"
KINDS = {"nav": {"Goto Screen"}, "btn": {"Momentary", "type 1/4"}, "lamp": {"State Graphic"},
         "ind": {"State Graphic"}, "val": {"type 5/1", "Numeric Entry"}, "clock": {"Time Display"}}
TOL = 24          # how far (centre + half the size difference, px) an element may be from its page box
SVG_WARN_KB = 900
MEASURE_JS = """re => { const out = {};
  for (const e of document.querySelectorAll('[id]')) {
    if (!new RegExp(re).test(e.id)) continue;
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    out[e.id] = r.width && r.height && cs.visibility !== 'hidden' && cs.display !== 'none'
      ? [r.x, r.y, r.width, r.height].map(v => Math.round(v * 10) / 10) : null; }
  return out; }"""


def bm():
    sys.path.insert(0, str(BM))
    import build
    return build


def screen_of(folder):
    """(build-variant name, DIAScreen screen number) of a bag maker page, else (None, None).
    home_v5 is screen 1 (Home v5 replaced the old Home there); the old home page has no screen now."""
    folder = pathlib.Path(folder).resolve()
    if folder.parent != BM:
        return None, None
    if folder.name == "home_v5":
        return "home", 1
    screens = bm().ALL_SCREENS
    if folder.name == "home":
        return "home", None
    return (folder.name, screens[folder.name][0]) if folder.name in screens else (None, None)


def copy_page(folder, dest, html):
    shutil.copytree(folder, dest, ignore=shutil.ignore_patterns("generated", "screen*.png", "code_*.html",
                                                                  "edits.json"))
    (dest / "code.html").write_text(html, encoding="utf-8")


def variants(folder):
    """(page without edits, page with edits) as the renderers should see them."""
    html = (pathlib.Path(folder) / "code.html").read_text(encoding="utf-8")
    html = edits_layer.inject(html, edits_layer.load(folder))
    before = edits_layer.strip(html)
    var, _ = screen_of(folder)
    if var:
        return bm().variant(before, var), bm().variant(html, var)
    return before, html


def measure(pages, tmp):
    """{page folder: (boxes before, boxes after)} for these pages, in one browser."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1024, "height": 600})
        for n, folder in enumerate(pages):
            res = []
            for tag, html in zip(("before", "after"), variants(folder)):
                d = pathlib.Path(tmp) / f"m{n}_{tag}"
                copy_page(folder, d, html)
                pg.goto((d / "code.html").as_uri())
                pg.wait_for_load_state("networkidle")
                pg.evaluate("document.fonts.ready.then(() => 1)")
                pg.wait_for_timeout(800)
                res.append(pg.evaluate(MEASURE_JS, ID_RE))
            out[folder] = tuple(res)
        br.close()
    return out


def changes(before, after):
    """[(id, before box, after box or None)] for ids whose box moved, changed size or went hidden."""
    out = []
    for i, b in before.items():
        a = after.get(i)
        if b is None:
            continue
        if a is None or max(abs(x - y) for x, y in zip(a, b)) > 0.5:
            out.append((i, b, a))
    return out


def render(folder):
    r = subprocess.run([sys.executable, str(ROOT / "render.py"), str(pathlib.Path(folder) / "code.html")],
                       cwd=ROOT, capture_output=True, text=True)
    print((r.stdout + r.stderr).strip()[-600:] or "rendered")
    if r.returncode:
        raise SystemExit("render failed")


def background(folder, tmp, out):
    _, after = variants(folder)
    d = pathlib.Path(tmp) / "svg_page" / pathlib.Path(folder).name
    copy_page(folder, d, after)
    r = subprocess.run([sys.executable, str(S2S / "stitch2svg.py"), str(d), "-o", str(pathlib.Path(tmp) / "svg_out"),
                        "--no-elements"], cwd=S2S, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("stitch2svg failed:\n" + (r.stdout + r.stderr)[-1500:])
    svg = next((pathlib.Path(tmp) / "svg_out").glob("*.svg"))
    shutil.copyfile(svg, out / "background.svg")
    kb = svg.stat().st_size // 1024
    print(f"background.svg {kb} KB" + (f"  WARNING: over {SVG_WARN_KB} KB, DIAScreen crashed on a 1.1 MB one"
                                       if kb > SVG_WARN_KB else ""))


# ------------------------------------------------------------------ the .dpa
def score(g, box):
    x, y, w, h = box
    return (abs(g[0] + g[2] / 2 - x - w / 2) + abs(g[1] + g[3] / 2 - y - h / 2)
            + (abs(g[2] - w) + abs(g[3] - h)) / 2)


def nearest(cands, box, used):
    best = None
    for n, (tp, g) in enumerate(cands):
        if n in used:
            continue
        s = score(g, box)
        if best is None or s < best[0]:
            best = (s, n)
    return best


def plan_moves(elements, moves):
    """elements: [(type name, [X, Y, W, H])] of one screen; moves: [(id, before, after)] (after None = hidden).
    Returns [(element index or None, id, new [X, Y, W, H] or None, note)]."""
    used, out = set(), []
    for i, b, a in moves:
        kinds = KINDS.get(i.split("-")[0])
        cands = [(tp, g) if (not kinds or tp in kinds) else (tp, [9999, 9999, 0, 0]) for tp, g in elements]
        if a is None:
            out.append((None, i, None, "hidden on the page: delete it in DIAScreen by hand"))
            continue
        fb, fa = nearest(cands, b, used), nearest(cands, a, used)
        if fa and fa[0] <= TOL and (not fb or fa[0] < fb[0]):
            used.add(fa[1])
            out.append((fa[1], i, None, "already at its new place"))
            continue
        if not fb or fb[0] > TOL:
            out.append((None, i, None, f"not found in the project near {[round(v) for v in b]}"))
            continue
        used.add(fb[1])
        x, y, w, h = elements[fb[1]][1]
        dx, dy = round(a[0] - b[0]), round(a[1] - b[1])
        dw, dh = round(a[2] - b[2]), round(a[3] - b[3])
        x, y, w, h = max(0, x + dx), max(0, y + dy), max(1, w + dw), max(1, h + dh)
        w, h = min(w, 1024 - x), min(h, 600 - y)
        out.append((fb[1], i, [x, y, w, h], "moved"))
    return out


def update_dpa(dpa_in, dpa_out, moves_by_screen):
    from dpa_cli import Project, el_type, key, save, set_key
    from dpa_file import Dpa
    d = Dpa.load(dpa_in)
    p = Project(d)
    report, edits = [], []                       # edits: (start, end, new block)
    for sno, moves in sorted(moves_by_screen.items()):
        s = p.screen(sno)
        blocks = [(es, ee, d.text[es:ee]) for es, ee in s["elements"]]
        els = [(el_type(b), [int(key(b, k)) for k in ("X", "Y", "Width", "Height")]) for _, _, b in blocks]
        for n, i, g, note in plan_moves(els, moves):
            old = els[n][1] if n is not None else None
            report.append((sno, s["name"], i, old, g, note))
            if g and g != old:
                es, ee, b = blocks[n]
                for k, v in zip(("X", "Y", "Width", "Height"), g):
                    if str(v) != key(b, k):
                        b = set_key(b, k, v)
                edits.append((es, ee, b))
    for es, ee, b in sorted(edits, reverse=True):
        d.text = d.text[:es] + b + d.text[ee:]
    save(d, dpa_in, dpa_out)
    return report


# ------------------------------------------------------------------ main
def bm_pages_with_edits():
    return [f for f in sorted(BM.iterdir()) if (f / "code.html").exists() and edits_layer.load(f)["items"]
            and screen_of(f)[1]]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("page", type=pathlib.Path)
    ap.add_argument("--dpa-in")
    ap.add_argument("--dpa-out")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args(argv)
    page = a.page.resolve()
    out = page / "generated"
    out.mkdir(exist_ok=True)
    edits = edits_layer.load(page)
    print(f"== {page.relative_to(ROOT).as_posix()}: {len(edits['items'])} edits")
    html = (page / "code.html").read_text(encoding="utf-8")
    if not edits_layer.has_layer(html, edits):
        print("code.html did not have the saved edits (page regenerated?): put them back")
        edits_layer.save(page, edits)
    if not a.no_render:
        print("-- mock-up (screen.png)")
        render(page)
    var, sno = screen_of(page)
    dpa_pages = [page] + [f for f in bm_pages_with_edits() if f != page] if (a.dpa_in and sno) else [page]
    with tempfile.TemporaryDirectory() as tmp:
        print("-- background (stitch2svg)")
        background(page, tmp, out)
        print(f"-- element boxes ({len(dpa_pages)} page(s))")
        boxes = measure(dpa_pages, tmp)
    before, after = boxes[page]
    (out / "boxes_before.json").write_text(json.dumps(before, indent=1))
    (out / "boxes_after.json").write_text(json.dumps(after, indent=1))
    moved = changes(before, after)
    with open(out / "moved.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Element id", "Before x,y,w,h", "After x,y,w,h"])
        for i, b, af in moved:
            w.writerow([i, " ".join(f"{v:g}" for v in b), " ".join(f"{v:g}" for v in af) if af else "hidden"])
    print(f"{len(moved)} DIAScreen element(s) moved/resized/hidden on this page" +
          "".join(f"\n   {i}" for i, _, _ in moved[:40]))
    steps = [f"Generated from {page.relative_to(ROOT).as_posix()} ({len(edits['items'])} edits).",
             "screen.png (next to code.html) is the new mock-up; generated/background.svg the new background."]
    if a.dpa_in and sno:
        mbs = {}
        for f in dpa_pages:
            mbs.setdefault(screen_of(f)[1], []).extend(changes(*boxes[f]))
        print(f"-- project: {a.dpa_in} -> {a.dpa_out}")
        report = update_dpa(a.dpa_in, a.dpa_out, {k: v for k, v in mbs.items() if v})
        for sn, name, i, old, g, note in report:
            print(f"   screen {sn} {name}: {i:<26} {note}" + (f"  {old} -> {g}" if g and g != old else ""))
        moved_n = sum(1 for r in report if r[5] == "moved")
        print(f"{moved_n} element(s) moved in {a.dpa_out}")
        steps += [f"{a.dpa_out}: {a.dpa_in} with {moved_n} element(s) moved "
                  f"(all edited bag maker pages: {', '.join(f.name for f in dpa_pages)}).",
                  "Still by hand (or ask Claude, it uses the mouse): in DIAScreen, open that file, import each",
                  "edited page's generated/background.svg into the picture bank and set it as that screen's",
                  "background (the 1024x600 State Graphic at 0,0), delete any element listed as hidden, compile."]
        if any(r[5].startswith("not found") for r in report):
            steps.append("Some elements were not found in the project (see the log): move them in DIAScreen.")
    elif sno:
        steps.append(f"This is DIAScreen screen {sno}: Generate with a .dpa to move its elements in a copy.")
    (out / "NEXT_STEPS.txt").write_text("\n".join(steps) + "\n", encoding="utf-8")
    print("-- done\n" + "\n".join(steps))


if __name__ == "__main__":
    main()
