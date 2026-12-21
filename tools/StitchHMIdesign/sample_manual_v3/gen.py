"""Example manual-control pages (conveyor, 4 Station). Run: python gen.py"""
import re, pathlib
B = pathlib.Path(r"C:/Users/DELL/OneDrive - TechnoServe/Desktop/code/tools/StitchHMIdesign")
home = (B/"sample_home_v3/code.html").read_text(encoding="utf-8")
css = re.search(r"<style>(.*?)</style>", home, re.S).group(1)
nav = re.search(r"<nav>.*?</nav>", home, re.S).group(0).replace('id="nav-overview" class="on"', 'id="nav-overview"')
G, O = "#16A34A", "#C3C5D7"
EXTRA = """
main{flex-direction:column;gap:10px}
.top{display:flex;align-items:center;gap:12px}
.btn2{height:44px;font-size:14px;font-weight:700;border:1px solid #737686;color:#191C1E;background:#fff;display:flex;align-items:center;justify-content:center;gap:6px;border-radius:2px;letter-spacing:.03em;font-family:'JetBrains Mono',monospace}
.btn2 .ms{font-size:18px;color:inherit}
.btnp{background:#003FB1;color:#fff;border-color:#003FB1}
.btnr{background:#fff;color:#BA1A1A;border-color:#BA1A1A}
.big{height:96px;font-size:20px}
.big .ms{font-size:28px}
.row2{flex:1;display:flex;gap:10px;min-height:0}
.card{gap:10px}
.n2{width:26px;height:26px;background:#003FB1;color:#fff;font:700 13px/26px 'JetBrains Mono',monospace;text-align:center;display:inline-block;flex-shrink:0}
.n2.key{background:#BA1A1A}
.st{font:700 11px/14px 'JetBrains Mono',monospace;padding:3px 8px;border-radius:2px;letter-spacing:.05em}
.run{background:#DCFCE7;color:#166534}
.sig{display:flex;align-items:center;gap:12px;height:52px;border-bottom:1px solid #EDEEF0;font-size:15px}
.sig .lamp{width:20px;height:20px}
.note{display:flex;gap:6px;align-items:center;font-size:11.5px;color:#555F6D}
.note .ms{font-size:16px}
/* 4 station drawing (after 4head/hmi/4station_status) */
.plan2{position:relative;flex-shrink:0;width:440px;height:330px;background:#EDEEF0;border:1px solid #C3C5D7}
.plan2 > *{position:absolute}
.wire{background:#737686}
.hop{width:140px;height:50px;padding:6px 8px;background:#E1E2E4;border:1px solid #737686}
.hop b{font:700 11px/14px 'JetBrains Mono',monospace;letter-spacing:.05em;color:#434654;display:block}
.fl{display:flex;align-items:center;gap:5px;font:500 10.5px 'JetBrains Mono',monospace;color:#434654;margin-top:5px}
.fl .lamp{width:14px;height:14px}
.stn{width:86px;height:56px;padding:5px 7px;background:#fff;border:1px solid #737686}
.stn b{font:700 12px/14px 'JetBrains Mono',monospace}
.gate{display:flex;align-items:center;gap:4px;font:500 10px 'JetBrains Mono',monospace;color:#434654;background:#EDEEF0;padding:1px 3px}
.gate .lamp{width:14px;height:14px}
.conv{height:28px;width:220px;background:#E1E2E4;border:1px solid #737686;border-radius:14px;font:700 11px/26px 'JetBrains Mono',monospace;letter-spacing:.05em;text-align:center;color:#434654}
.gt{display:grid;grid-template-columns:1fr 82px 82px;align-items:center;gap:8px;height:50px;border-bottom:1px solid #EDEEF0;font-size:13px;font-weight:600}
.gt .btn2{height:42px;font-size:13px}
"""


def page(title, num, key, body):
    k = " key" if key else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><title>{title} - manual example</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet"/>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@400,0..1&display=swap" rel="stylesheet"/>
<style>{css}{EXTRA}</style></head><body>
<header><div class="hl"><span class="title">Malelane Packer HMI</span><div class="vdiv"></div><span class="page">{title}</span>
<div class="pill mono"><span class="lamp" style="width:10px;height:10px;background:#F59E0B"></span>MANUAL</div></div>
<div class="hr"><div class="seg"><button id="btn-mode-auto"><span class="ms">autorenew</span>AUTO</button><button id="btn-mode-manual" class="on"><span class="ms">pan_tool</span>MANUAL</button><button id="btn-mode-wash"><span class="ms">water_drop</span>WASH</button></div>
<div class="clock mono"><span class="ms" style="font-size:18px">schedule</span>14:32:05</div></div></header>
<div class="wrap"><main>
<div class="top"><button class="btn2" id="nav-back-overview" style="width:150px"><span class="ms">arrow_back</span>OVERVIEW</button>
<span class="n2{k}">{num}</span><span class="sub mono">DEVICE {num} · MANUAL CONTROL</span>
<span class="note" style="margin-left:auto"><span class="ms">info</span>Buttons work only in MANUAL mode</span></div>
{body}
</main>{nav}</div></body></html>"""


def sig(lid, name, col):
    return f'<div class="sig"><span class="lamp" id="{lid}" style="background:{col}"></span>{name}</div>'


# ---------------- conveyor pages: one per row of DEVICES ----------------
# (home marker number, id key as on the home page (lamp-<key>, nav-dev-<key>), page title, drive line, note)
# Add a conveyor here and rerun: its page appears in devices/<nn>_<key>/. The ids follow the key, so every
# page gets btn-<key>-start / -stop, lamp-<key>-run / -status, ind-<key>-state, lamp-<key>.
DEVICES = [
    (1, "elevator", "Incline Elevator", "DRIVE VSD2", ""),
    (2, "reject", "Reject Conveyor", "DRIVE VSD3", ""),
    (4, "4st-conv", "4-Station Conveyor", "DRIVE VSD4", ""),
    (6, "bm-infeed", "Bag Maker Infeed", "DRIVE VSD5", ""),
    (8, "outfeed", "Bagger Outfeed", "DRIVE VSD6", ""),
    (9, "scurve", "S-Curve", "DRIVE VSD7", "Shares its drive with 10 Main Transfer: both start and stop together"),
    (10, "main", "Main Transfer", "DRIVE VSD7", "Shares its drive with 9 S-Curve: both start and stop together"),
    (12, "end", "End Curve / Discharge", "DRIVE VSD8", ""),
    (13, "singulator", "Singulator", "START OUTPUT (NO VSD)", ""),
    (15, "xray-outfeed", "X-Ray Outfeed", "DRIVE VSD9 (PLANNED)", ""),
]


def conveyor(num, key, name, drive, note=""):
    status = "" if "NO VSD" in drive else f'\n  {sig(f"lamp-{key}-status", "Drive running / healthy", G)}'
    extra = (f'\n  <span class="note" style="margin-top:6px"><span class="ms">link</span>{note}</span>'
             if note else "")
    return page(name, num, False, f"""
<section class="card" style="flex:1">
  <div class="ch"><h3 class="ct">{name}</h3><span style="display:flex;align-items:center;gap:8px"><span class="st run" id="ind-{key}-state">RUNNING</span><span class="lamp" id="lamp-{key}" style="width:20px;height:20px;background:{G}"></span></span></div>
  <span class="sub mono">{drive}</span>{extra}
  <div style="margin-top:6px">
  {sig(f"lamp-{key}-run", "Run command", G)}{status}
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:auto">
    <button class="btn2 big btnp" id="btn-{key}-start"><span class="ms">play_arrow</span>START</button>
    <button class="btn2 big btnr" id="btn-{key}-stop"><span class="ms">stop</span>STOP</button>
  </div>
</section>""")


conv = conveyor(*next(d for d in DEVICES if d[1] == "4st-conv"))      # conveyor/ = the template page

# ---------------- 4 station (device 5) ----------------
def lamp(lid, on):
    return f'<span class="lamp" id="{lid}" style="background:{G if on else O}"></span>'

drawing = f"""
  <div class="plan2">
    <div class="conv" style="left:110px;top:8px">INDEX CONVEYOR</div>
    <div class="wire" style="left:219px;top:36px;width:2px;height:10px"></div>
    <div class="hop" style="left:150px;top:46px"><b>TOP</b><div class="fl">{lamp("lamp-top-full", 1)}FULL</div></div>
    <div class="wire" style="left:219px;top:96px;width:2px;height:16px"></div>
    <div class="wire" style="left:102px;top:111px;width:236px;height:2px"></div>
    <div class="wire" style="left:102px;top:111px;width:2px;height:45px"></div>
    <div class="wire" style="left:336px;top:111px;width:2px;height:45px"></div>
    <div class="gate" style="left:94px;top:126px">{lamp("lamp-gate-topa", 1)}GATE A</div>
    <div class="gate" style="left:328px;top:126px">{lamp("lamp-gate-topb", 0)}GATE B</div>
    <div class="hop" style="left:33px;top:156px"><b>MIDDLE A</b><div class="fl">{lamp("lamp-mida-full", 1)}FULL</div></div>
    <div class="hop" style="left:267px;top:156px"><b>MIDDLE B</b><div class="fl">{lamp("lamp-midb-full", 0)}FULL</div></div>
    <div class="wire" style="left:102px;top:206px;width:2px;height:24px"></div>
    <div class="wire" style="left:50px;top:229px;width:106px;height:2px"></div>
    <div class="wire" style="left:50px;top:229px;width:2px;height:39px"></div>
    <div class="wire" style="left:154px;top:229px;width:2px;height:39px"></div>
    <div class="wire" style="left:336px;top:206px;width:2px;height:24px"></div>
    <div class="wire" style="left:284px;top:229px;width:106px;height:2px"></div>
    <div class="wire" style="left:284px;top:229px;width:2px;height:39px"></div>
    <div class="wire" style="left:388px;top:229px;width:2px;height:39px"></div>
    <div class="gate" style="left:42px;top:240px">{lamp("lamp-gate-st1", 0)}GATE</div>
    <div class="gate" style="left:146px;top:240px">{lamp("lamp-gate-st3", 0)}GATE</div>
    <div class="gate" style="left:276px;top:240px">{lamp("lamp-gate-st2", 0)}GATE</div>
    <div class="gate" style="left:380px;top:240px">{lamp("lamp-gate-st4", 0)}GATE</div>
    <div class="stn" style="left:8px;top:268px"><b>ST1</b><div class="fl">{lamp("lamp-st1-clear", 1)}CLEAR</div></div>
    <div class="stn" style="left:112px;top:268px"><b>ST3</b><div class="fl">{lamp("lamp-st3-clear", 0)}CLEAR</div></div>
    <div class="stn" style="left:242px;top:268px"><b>ST2</b><div class="fl">{lamp("lamp-st2-clear", 1)}CLEAR</div></div>
    <div class="stn" style="left:346px;top:268px"><b>ST4</b><div class="fl">{lamp("lamp-st4-clear", 1)}CLEAR</div></div>
  </div>"""

gates = [("Top gate A", "topa", 1), ("Top gate B", "topb", 0),
         ("Gate ST1", "st1", 0), ("Gate ST3", "st3", 0),
         ("Gate ST2", "st2", 0), ("Gate ST4", "st4", 0)]
rows = ""
for n, g, op in gates:
    rows += (f'<div class="gt"><span>{n}</span>'
             f'<button class="btn2{" btnp" if op else ""}" id="btn-gate-{g}-open">OPEN</button>'
             f'<button class="btn2{"" if op else " btnp"}" id="btn-gate-{g}-close">CLOSE</button></div>')

st4 = page("4 Station", 5, True, f"""
<div class="row2">
<section class="card" style="width:474px;gap:6px">
  <div class="ch"><h3 class="ct">Direct drop</h3><span class="sub mono">TOP → MIDDLE → STATION</span></div>
  {drawing}
  <div class="note"><span class="ms">help</span>Gate lamp = open · CLEAR = chute light curtain clear</div>
</section>
<section class="card" style="flex:1;gap:0">
  <h3 class="ct" style="margin-bottom:2px">Gates</h3>
  {rows}
  <button class="btn2 btnr" id="btn-4station-close-all" style="margin-top:auto;height:52px"><span class="ms">close_fullscreen</span>CLOSE ALL</button>
</section></div>""")

pages = [("conveyor", conv), ("4station", st4)]
pages += [(f"devices/{n:02d}_{k}", conveyor(n, k, name, drive, note)) for n, k, name, drive, note in DEVICES]
for name, html in pages:
    d = B/f"sample_manual_v3/{name}"
    d.mkdir(parents=True, exist_ok=True)
    (d/"code.html").write_text(html, encoding="utf-8")
print(f"ok: {len(pages)} pages (render them all: python ../render.py . --sheet overview.png)")
