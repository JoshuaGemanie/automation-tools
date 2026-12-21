"""Home page v5: sample_home_v4's layout with the new 3D line drawing (line_layout_original.png).

    python gen.py                       -> line_layout.png (cropped, 2x) + code.html (from sample_home_v4)
    python gen.py SRC.html OUT_FOLDER   -> the same changes applied to another home page (e.g. the bag maker
                                           Home: bagmaker_test_v1/home/code.html -> bagmaker_test_v1/home_v5)
Marker positions are picked on the drawing (original pixel coords) and scaled onto the plan.
"""
import pathlib
import re

from PIL import Image

H = pathlib.Path(__file__).resolve().parent
CROP = (357, 357, 357 + 1801, 357 + 1095)        # drawing's bounding box in the original
PLAN_H = 340                                      # plan height on the page (px)
S = PLAN_H / (CROP[3] - CROP[1])
PLAN_W = round((CROP[2] - CROP[0]) * S)

# id, number, original-image x, y, key station?   (positions = best guess: check with the user)
MARKERS = [
    ("nav-dev-elevator", 1, 580, 450, False),
    ("nav-dev-reject", 2, 400, 500, False),
    ("nav-dev-selector", 3, 645, 650, False),
    ("nav-dev-4st-conv", 4, 820, 585, False),
    ("nav-dev-4station", 5, 905, 525, True),
    ("nav-dev-bm-infeed", 6, 740, 760, False),
    ("nav-dev-bagmaker", 7, 895, 930, True),
    ("nav-dev-outfeed", 8, 985, 1095, False),
    ("nav-dev-scurve", 9, 1215, 1205, False),
    ("nav-dev-main", 10, 1560, 1215, False),
    ("nav-dev-vac", 11, 975, 715, True),
    ("nav-dev-end", 12, 1850, 1180, False),
    ("nav-dev-singulator", 13, 1060, 855, False),
    ("nav-dev-xray", 14, 2000, 1225, False),
    ("nav-dev-xray-outfeed", 15, 2110, 1395, False),
    ("nav-dev-cw-feed", 16, 1155, 935, False),
    ("nav-dev-checkweigher", 17, 1185, 1040, False),
    ("nav-dev-l3-scurve", 18, 1370, 1130, False),
]


def main(src=None, out=None):
    import shutil
    out = pathlib.Path(out) if out else H
    out.mkdir(parents=True, exist_ok=True)
    im = Image.open(H / "line_layout_original.png").convert("RGB").crop(CROP)
    im.resize((PLAN_W * 2, PLAN_H * 2), Image.LANCZOS).save(out / "line_layout.png")
    if out != H:
        shutil.copytree(H / "logos", out / "logos", dirs_exist_ok=True)
    html = pathlib.Path(src or H.parent / "sample_home_v4" / "code.html").read_text(encoding="utf-8")
    marks = "\n".join(
        f'<button class="mk{" key" if key else ""}" id="{i}" style="left:{(x - CROP[0]) * S:.0f}px;'
        f'top:{(y - CROP[1]) * S:.0f}px">{n}</button>' for i, n, x, y, key in MARKERS)
    html = re.sub(r'<img src="line_layout.png"[^>]*/>\n(<button class="mk.*\n)+',
                  f'<img src="line_layout.png" alt="Malelane packing line"/>\n{marks}\n', html)
    css = (f".plan{{width:740px;height:{PLAN_H}px}}\n"
           f".plan img{{width:{PLAN_W}px;height:{PLAN_H}px}}\n"
           ".mk{width:26px;height:26px;font-size:12px;line-height:26px}\n"
           ".legend{left:auto;right:0;top:0;width:430px}\n"
           ".lg{grid-template-columns:142px 133px 133px}\n"
           ".selbar{padding:6px 12px}\n.selseg button{height:48px}\n"
           ".mk.key,.li .n.key{background:#003FB1}\n"       # all numbers blue (user, 2026-12-06)
           ".selbar{margin-top:0}\n"                          # selector straight under the plan (user)
           ".logos{margin-top:auto;display:flex;align-items:center;justify-content:space-around;"
           "height:40px;background:#E7E8EA;border:1px solid #C3C5D7;padding:0 12px}\n"   # light grey band (user)
           ".logos img{height:28px;width:auto;display:block}\n.logos img.ishida{height:24px}\n")
    logos = ('    <div class="logos">'
             '<img class="ishida" src="logos/3_ishida.png" alt="Ishida"/>'      # order: user 2026-12-07
             '<img src="logos/2_leading_edge.png" alt="Leading Edge Engineering"/>'
             '<img src="logos/1_technoserve.png" alt="TechnoServe Group"/></div>\n')
    html = html.replace("    </div>\n  </section>", "    </div>\n" + logos + "  </section>", 1)
    assert logos in html, "selector bar end not found"
    # START LINE1 (conveyors 10, 12, 15), its own box left of the line selector (user, 2026-12-07)
    # PLC: Template\Test_X00_Start - hmi_xStartLine1 M250, hmi_xStopLine1 M252, lamp = q_xVSD3_Run Y0.5
    line1 = ('<div class="l1bar">'
             '<span class="lamp" id="lamp-line1" style="width:14px;height:14px;background:#16A34A"></span>'
             '<button class="l1go" id="btn-line1-start"><span class="ms">play_arrow</span>'
             '<span>START LINE1<span class="l1sub mono">CONV 10 · 12 · 15</span></span></button>'
             '<button class="l1stop" id="btn-line1-stop"><span class="ms">stop</span>STOP</button></div>\n')
    old = html[html.index('    <div class="selbar">'):html.index("    </div>\n" + logos)]
    html = html.replace(old, '    <div class="botrow">' + line1 + old.replace(
        '<span style="font-size:13px;color:#434654">Product route after the weigher</span>', '') + '    </div>\n', 1)
    css += (".botrow{display:flex;gap:8px;width:740px}\n"
            ".botrow .selbar{flex:1;min-width:0;margin-top:0;gap:8px;padding:6px 8px}\n"
            ".selseg button{min-width:0;font-size:13px;padding:0 10px;white-space:nowrap;gap:4px}\n"
            ".botrow .selbar .lbl{width:64px}\n.botrow{align-self:flex-start}\n"
            ".l1bar{flex-shrink:0;display:flex;align-items:center;gap:8px;border:1px solid #C3C5D7;background:#F8F9FB;padding:6px 8px}\n"
            ".l1sub{display:block;font-size:10px;font-weight:500;color:#DCFCE7}\n"
            ".l1go,.l1stop{height:48px;display:flex;align-items:center;gap:4px;font:700 13px 'JetBrains Mono',monospace;"
            "letter-spacing:.04em;padding:0 10px;white-space:nowrap;text-align:left;border-radius:2px;border:1px solid #C3C5D7;color:#191C1E;background:#fff}\n"
            ".l1go{background:#16A34A;border-color:#15803D;color:#fff}\n.l1go .ms{color:#fff}\n.l1stop .ms{color:#BA1A1A}\n")
    # 3 (line selector) and 14 (X-ray) have no screen: outlined grey numbers + a key (user, 2026-12-08)
    for a, b in [('<button class="mk" id="nav-dev-selector"', '<button class="mk ns" id="nav-dev-selector"'),
                 ('<button class="mk" id="nav-dev-xray"', '<button class="mk ns" id="nav-dev-xray"'),
                 ('<span class="n">3</span>Line selector', '<span class="n ns">3</span>Line selector'),
                 ('<span class="n">14</span>X-ray<', '<span class="n ns">14</span>X-ray<'),
                 ('<span class="n" style="width:30px;height:30px;line-height:30px;font-size:13px">3</span>',
                  '<span class="n ns" style="width:30px;height:30px;line-height:30px;font-size:13px">3</span>'),
                 ('<h4>Stations &amp; conveyors · tap to open</h4>',
                  '<h4><span>Stations &amp; conveyors</span><span class="kk"><span class="kn"></span>tap to open'
                  '<span class="kn ns"></span>no screen</span></h4>')]:
        if a not in html:
            print(f"no-screen marking: not found: {a[:60]}")
        html = html.replace(a, b, 1)
    css += (".mk.ns,.li .n.ns,.selbar .n.ns{background:#fff;color:#737686;box-shadow:inset 0 0 0 1.5px #9A9DAB}\n"
            ".legend h4{display:flex;align-items:center;justify-content:space-between}\n"
            ".legend h4 .kk{display:flex;align-items:center;gap:5px;text-transform:none;letter-spacing:0;font-size:10px}\n"
            ".legend h4 .kn{width:11px;height:11px;background:#003FB1;display:inline-block}\n"
            ".legend h4 .kn.ns{background:#fff;box-shadow:inset 0 0 0 1.5px #9A9DAB;margin-left:8px}\n")
    # Empty line (2026-12-09): lamp + maintained button on hmi_xCV06_Empty (M216), same as BM Infeed.
    # Fits in the nav's free space: the E-stop box doesn't move (hint kept to one line).
    empty = ('  <div class="lc" id="grp-empty" style="margin-top:6px">\n'
             '    <div class="hd"><span class="lbl mono">Empty line</span><span class="rr"><span class="lamp" '
             'id="lamp-cv06-empty" style="background:#F59E0B"></span>EMPTYING</span></div>\n'
             '    <button class="btn2" id="btn-cv06-empty" style="border-color:#F59E0B;color:#92400E;'
             'background:#FFFBEB"><span class="ms">delete_sweep</span>EMPTY</button>\n'
             '    <span class="rr" style="font-size:10.5px">No dumps · bags all pockets, ends</span>\n'
             '  </div>\n')
    anchor = '  <div style="flex:1"></div>\n  <div class="es">'
    if 'id="grp-empty"' not in html:
        if html.count(anchor) != 1:
            print("empty line: nav anchor not found once")
        html = html.replace(anchor, empty + anchor, 1)
    html = html.replace("</style>", css + "</style>")
    html = re.sub(r"<title>[^<]*</title>", "<title>Malelane home v5</title>", html, count=1)
    (out / "code.html").write_text(html, encoding="utf-8")
    print(f"plan {PLAN_W}x{PLAN_H}, {len(MARKERS)} markers")


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:3])
