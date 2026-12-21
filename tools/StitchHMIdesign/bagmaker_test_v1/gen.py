"""Bag maker line - HMI test project (5 screens) for the Malelane Bag Maker program + Sim_Line.

Run:  python gen.py      -> <screen>/code.html for every screen, tags.csv, alarm_texts.csv
Style: ../STYLE-GUIDE.md (Industrial Precision). Home is sample_home_v4 with the new nav.
Every element id is listed in tags.csv with the PLC tag it binds to (set_addresses.py Variable column).
"""
import csv
import pathlib
import re
import shutil

B = pathlib.Path(__file__).resolve().parent
S = B.parent
home_src = (S / "sample_home_v4/code.html").read_text(encoding="utf-8")
CSS = re.search(r"<style>(.*?)</style>", home_src, re.S).group(1)
G, A, R, O = "#16A34A", "#F59E0B", "#DC2626", "#C3C5D7"   # running, warning, fault, off

EXTRA = """
main{flex-direction:column;gap:10px}
.top{display:flex;align-items:center;gap:12px}
.btn2{height:44px;font-size:14px;font-weight:700;border:1px solid #737686;color:#191C1E;background:#fff;display:flex;align-items:center;justify-content:center;gap:6px;border-radius:2px;letter-spacing:.03em;font-family:'JetBrains Mono',monospace;padding:0 12px}
.btn2 .ms{font-size:18px;color:inherit}
.btnp{background:#003FB1;color:#fff;border-color:#003FB1}
.btng{background:#fff;color:#166534;border:2px solid #16A34A}
.btnr{background:#DC2626;color:#fff;border-color:#DC2626}
.btnro{background:#fff;color:#BA1A1A;border-color:#BA1A1A}
.n2{width:26px;height:26px;background:#003FB1;color:#fff;font:700 13px/26px 'JetBrains Mono',monospace;text-align:center;display:inline-block;flex-shrink:0}
.n2.key{background:#003FB1}
.note{display:flex;gap:6px;align-items:center;font-size:11.5px;color:#555F6D}
.note .ms{font-size:16px}
.row2{flex:1;display:flex;gap:10px;min-height:0}
.card{gap:8px}
.vals{display:flex;gap:10px}
.vb{flex:1;background:#F8F9FB;border:1px solid #EDEEF0;padding:6px 10px}
.vb .v{font:700 24px/32px 'JetBrains Mono',monospace;color:#003FB1}
.vb .u{font:500 13px 'JetBrains Mono',monospace;color:#434654;margin-left:4px}
.legend2{font:500 10.5px/14px 'JetBrains Mono',monospace;color:#555F6D;letter-spacing:.02em}
.lg2{display:grid;grid-template-columns:1fr 1fr;gap:0 16px}
.sig{display:flex;align-items:center;gap:10px;height:38px;border-bottom:1px solid #EDEEF0;font-size:14px}
.sig .lamp{width:18px;height:18px}
.set{display:grid;grid-template-columns:1fr 118px;align-items:center;height:50px;border-bottom:1px solid #EDEEF0;gap:8px}
.set .t{font-size:13.5px;font-weight:600}
.set .h{display:block;font:500 10.5px 'JetBrains Mono',monospace;color:#737686;font-weight:500;margin-top:1px}
.ebox{height:38px;border:1px solid #737686;background:#fff;display:flex;align-items:center;justify-content:flex-end;padding:0 8px;gap:4px}
.ebox .v{font:700 18px 'JetBrains Mono',monospace;color:#003FB1}
.ebox .u{font:500 12px 'JetBrains Mono',monospace;color:#434654}
.tog{display:flex;align-items:center;gap:12px;border:1px solid #C3C5D7;background:#F8F9FB;padding:6px 10px}
.tog .lamp{width:20px;height:20px}
.tog .tx{flex:1;font-size:13px}
.tog .tx b{display:block;font-size:14px}
.tog .btn2{width:150px;height:44px}
.pk{display:flex;gap:6px;align-items:stretch}
.pk div{flex:1;border:1px solid #737686;background:#E1E2E4;height:46px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;font:700 10px 'JetBrains Mono',monospace;color:#434654;letter-spacing:.04em}
.pk .lamp{width:16px;height:16px}
.cnt{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.cnt .vb{padding:3px 10px}
.vals .vb{padding:4px 10px}
.cnt .vb .v{font-size:20px;line-height:26px}
.alh{display:grid;grid-template-columns:90px 100px 1fr 110px;font:500 11px 'JetBrains Mono',monospace;letter-spacing:.05em;color:#555F6D;text-transform:uppercase;border-bottom:1px solid #C3C5D7;padding:6px 8px;background:#F8F9FB}
/* nav line control */
.lc{margin:0 12px;background:#fff;border:1px solid #C3C5D7;padding:8px 10px;display:flex;flex-direction:column;gap:6px}
.lc .hd{display:flex;align-items:center;justify-content:space-between}
.lc .btn2{height:44px;width:100%}
.lc .rr{display:flex;align-items:center;gap:6px;font-size:11.5px;color:#434654}
.lc .rr .lamp{width:14px;height:14px}
.al2{margin-left:auto;display:flex;gap:4px}
.al2 .lamp{width:12px;height:12px}
"""

MODES = {"AUTO": ("btn-mode-auto", "autorenew"), "MANUAL": ("btn-mode-manual", "pan_tool"), "WASH": ("btn-mode-wash", "water_drop")}
PILL = {"AUTO": G, "MANUAL": A, "WASH": "#003FB1"}


def nav(active):
    def item(nid, icon, label, extra=""):
        on = ' class="on"' if nid == active else ""
        return f'<button id="{nid}"{on}><span class="ms">{icon}</span>{label}{extra}</button>'
    alarms_lamps = (f'<span class="al2"><span class="lamp" id="lamp-alarm-fault" style="background:{R}"></span>'
                    f'<span class="lamp" id="lamp-alarm-warning" style="background:{O}"></span></span>')
    return f"""<nav>
  <div class="sys"><div class="sq"><span class="ms">dns</span></div><div><div style="font-weight:700;font-size:14px">Line 2 &amp; 3</div></div></div>
  <div class="items" style="flex:none">
    {item("nav-overview", "home", "Home / Overview")}
    {item("nav-alarms", "notifications_active", "Alarms", alarms_lamps)}
  </div>
  <div class="lc">
    <div class="hd"><span class="lbl mono">Line</span><span class="rr"><span class="lamp" id="lamp-line-running" style="background:{G}"></span>RUNNING</span></div>
    <button class="btn2 btng" id="btn-line-start"><span class="ms">play_arrow</span>START</button>
    <button class="btn2 btnr" id="btn-line-stop"><span class="ms">stop</span>STOP</button>
    <button class="btn2" id="btn-line-reset"><span class="ms">restart_alt</span>RESET</button>
    <span class="rr"><span class="lamp" id="lamp-reset-needed" style="background:{O}"></span>Reset needed</span>
  </div>
  <div style="flex:1"></div>
  <div class="es"><span class="lamp" id="lamp-estop" style="width:20px;height:20px;background:{G}"></span><div><span class="lbl mono">E-Stop</span><span class="mono" style="font-weight:700;font-size:13px">OK · HARDWIRED</span></div></div>
</nav>"""


def page(title, mode, active, body, top=""):
    on = ' class="on"'
    seg = "".join(f'<button id="{i}"{on if m == mode else ""}><span class="ms">{ic}</span>{m}</button>'
                  for m, (i, ic) in MODES.items())
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><title>{title} - bag maker test HMI</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet"/>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@400,0..1&display=swap" rel="stylesheet"/>
<style>{CSS}{EXTRA}</style></head><body>
<header><div class="hl"><span class="title">Baobab Junction</span><div class="vdiv"></div><span class="page">{title}</span>
<div class="pill mono" id="ind-mode"><span class="lamp" style="width:10px;height:10px;background:{PILL[mode]}"></span>{mode}</div></div>
<div class="hr"><div class="seg">{seg}</div>
<div class="clock mono"><span class="ms" style="font-size:18px">schedule</span>14:32:05</div></div></header>
<div class="wrap"><main>{top}{body}</main>{nav(active)}</div></body></html>"""


def topbar(back_id, back_text, num, key, sub, note):
    k = " key" if key else ""
    return (f'<div class="top"><button class="btn2" id="{back_id}" style="width:150px"><span class="ms">arrow_back</span>{back_text}</button>'
            f'<span class="n2{k}">{num}</span><span class="sub mono">{sub}</span>'
            f'<span class="note" style="margin-left:auto"><span class="ms">info</span>{note}</span></div>')


def sig(lid, text, col):
    return f'<div class="sig"><span class="lamp" id="{lid}" style="background:{col}"></span>{text}</div>'


def setting(vid, name, hint, val, unit):
    return (f'<div class="set"><span class="t">{name}<span class="h">{hint}</span></span>'
            f'<div class="ebox" id="{vid}"><span class="v">{val}</span><span class="u">{unit}</span></div></div>')


def vb(vid, label, val, unit=""):
    u = f'<span class="u">{unit}</span>' if unit else ""
    return f'<div class="vb"><span class="lbl mono">{label}</span><span class="v" id="{vid}">{val}</span>{u}</div>'


pages = {}

# ---------------------------------------------------------------- 1 home
home = home_src
home = re.sub(r"<nav>.*?</nav>", nav("nav-overview"), home, flags=re.S)
home = home.replace("<title>Malelane home - example</title>", "<title>Line Overview - bag maker test HMI</title>")
home = home.replace("</style>", EXTRA.replace("main{flex-direction:column;gap:10px}", "") + "</style>", 1)
home = re.sub(r'<div class="pill mono" id="ind-machine-state">.*?</div>',
              f'<div class="pill mono" id="ind-mode"><span class="lamp" style="width:10px;height:10px;background:{G}"></span>AUTO</div>',
              home, flags=re.S)
home = home.replace('id="lamp-bm-sig-1"', 'id="lamp-bm-healthy"').replace('id="lamp-bm-sig-2"', 'id="lamp-bm-busy"')
pages["home"] = home

# ---------------------------------------------------------------- 2 bag maker infeed
pages["bm_infeed"] = page("Bag Maker Infeed", "AUTO", "nav-overview", top=topbar(
    "nav-back-overview", "OVERVIEW", 6, False, "DEVICE 6 · INDEX CONVEYOR", "Settings apply at once"), body=f"""
<div class="row2">
<section class="card" style="flex:1">
  <div class="ch"><h3 class="ct">Index conveyor</h3><span class="lamp" id="lamp-bm-infeed" style="width:20px;height:20px;background:{G}"></span></div>
  <div class="vals">{vb("val-cv06-step", "Index step", "40")}{vb("val-cv06-fault-code", "Fault code", "0")}{vb("val-cv06-count", "Filled pockets", "1284")}</div>
  <span class="legend2">STEP 0 start · 10 on a flap · 15 dump held? · 20 delay · 24 drop · 25 settle · 26-28 bag maker · 30-40 move<br>FAULT 3 flap stuck · 4 next flap not reached · 5 bag maker not started</span>
  <div class="lg2">
    {sig("lamp-cv06-flap", "On a flap", O)}
    {sig("lamp-ishida-ready", "Ishida ready", G)}
    {sig("lamp-cv06-wait", "Waiting for the bag maker", O)}
    {sig("lamp-cv06-stored", "Last pocket full", O)}
    {sig("lamp-cv06-full", "Conveyor full", G)}
    {sig("lamp-cv06-index-fault", "Index fault (timeout)", O)}
  </div>
  <div class="vals" style="margin-top:12px;align-items:center">{vb("val-cv06-dump-step", "Ishida dump step", "30")}<span class="legend2" style="flex:1.4">DUMP 0 idle · 15 Ishida ready? · 20 request · 22-23 dumping · 30 held in the line selector</span></div>
  <div class="tog" style="margin-top:auto"><span class="lamp" id="lamp-cv06-empty" style="background:{O}"></span>
    <span class="tx"><b>Empty conveyor</b>No Ishida dumps. Bags every pocket, then ends.</span>
    <button class="btn2" id="btn-cv06-empty"><span class="ms">delete_sweep</span>EMPTY</button></div>
</section>
<section class="card" style="width:300px;flex:none;gap:0">
  <h3 class="ct" style="margin-bottom:4px">Settings</h3>
  {setting("val-mw-pulse-time", "Ishida dump pulse", "dump request length", "0.2", "s")}
  {setting("val-cv06-settle-time", "Settle after drop", "and the flap closing", "0.5", "s")}
  {setting("val-cv06-timeout", "Index timeout", "per move · 0 = off", "5.0", "s")}
  {setting("val-cv06-empty-time", "Empty time", "then assumed empty", "300.0", "s")}
  {setting("val-ls-drop-time", "Selector drop", "flap open for the drop", "1.0", "s")}
  {setting("val-ls-drop-delay", "Drop delay", "wait on the flap first", "0.5", "s")}
  {setting("val-cv06-full-pockets", "Full pockets now", "set while stopped", "0", "")}
  <div style="flex:1"></div>
  <span class="note" style="margin-bottom:8px"><span class="ms">touch_app</span>Tap a value to change it</span>
  <button class="btn2" id="btn-cv06-count-reset"><span class="ms">exposure_zero</span>ZERO POCKET COUNT</button>
</section></div>""")

# ---------------------------------------------------------------- 3 bag maker
pages["bagmaker"] = page("Bag Maker", "AUTO", "nav-overview", top=topbar(
    "nav-back-overview", "OVERVIEW", 7, True, "DEVICE 7 · BAG MAKER HANDSHAKE", "Test run works only in MANUAL"), body=f"""
<div class="row2">
<section class="card" style="flex:1">
  <div class="ch"><h3 class="ct">Bag maker</h3><span class="lamp" id="lamp-bm-healthy" style="width:20px;height:20px;background:{G}"></span></div>
  <div class="vals">{vb("val-bm-step", "Cycle step", "20")}</div>
  <span class="legend2">STEP 0 idle · 10 started? (busy ON) · 20 finished? (busy OFF) · 30 delay · 40 handed to the infeed</span>
  <div>
    {sig("lamp-bm-busy", "Making a bag", G)}
    {sig("lamp-bm-run", "Run pulse to the bag maker", O)}
    {sig("lamp-bm-drop", "Product falling past the front sensor", O)}
    {sig("lamp-bm-fault", "Bag maker fault - infeed stopped until Reset", O)}
    {sig("lamp-bm-reset-ready", "Bag maker OK - press Reset", O)}
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:auto">
    <button class="btn2" id="btn-bm-test-run" style="height:52px"><span class="ms">play_circle</span>TEST RUN PULSE</button>
    <button class="btn2" id="btn-bm-skip-wait" style="height:52px"><span class="ms">skip_next</span>SKIP WAIT</button>
  </div>
</section>
<section class="card" style="width:300px;flex:none;gap:0">
  <h3 class="ct" style="margin-bottom:4px">Settings</h3>
  {setting("val-bm-run-pulse", "Run pulse length", "start of each bag", "1.0", "s")}
  {setting("val-bm-after-delay", "Wait after a bag", "then the Ishida dump", "2.0", "s")}
  {setting("val-bm-recover-time", "Healthy before Reset", "after a bag maker fault", "5.0", "s")}
  <div style="flex:1"></div>
  <span class="note" style="margin-bottom:8px"><span class="ms">science</span>Test build only</span>
  <button class="btn2" id="nav-sim"><span class="ms">developer_board</span>SIMULATOR</button>
</section></div>""")

# ---------------------------------------------------------------- 4 alarms
pages["alarms"] = page("Active Alarms", "AUTO", "nav-alarms", body=f"""
<section class="card" style="flex:1;gap:0">
  <div class="ch" style="margin-bottom:8px"><h3 class="ct">Alarm List</h3><span class="sub mono">D800 LINE · D801 BAG MAKER · D802 WARNINGS</span></div>
  <div class="alh"><span>Time</span><span>Date</span><span>Message</span><span>State</span></div>
  <div style="flex:1;border:1px solid #EDEEF0;border-top:none"></div>
</section>
<div style="display:flex;gap:10px">
  <button class="btn2 btnp" id="btn-alarm-ack" style="width:200px;height:48px"><span class="ms">done_all</span>ACKNOWLEDGE</button>
  <button class="btn2" id="btn-alarm-reset" style="width:200px;height:48px"><span class="ms">restart_alt</span>RESET</button>
  <span class="note" style="margin-left:auto"><span class="ms">info</span>Reset clears a fault once its cause is gone</span>
</div>""")

# ---------------------------------------------------------------- 5 simulator
def tog(bid, lid, title, text, btn, col):
    return (f'<div class="tog"><span class="lamp" id="{lid}" style="background:{col}"></span>'
            f'<span class="tx"><b>{title}</b>{text}</span><button class="btn2" id="{bid}">{btn}</button></div>')


pockets = "".join(f'<div><span class="lamp" id="lamp-sim-pocket-{i}" style="background:{G if on else O}"></span>{n}</div>'
                  for i, (n, on) in enumerate([("UNDER ISHIDA", 1), ("POCKET 2", 1), ("POCKET 3", 0), ("AT THE END", 1)]))
pages["sim"] = page("Simulator", "AUTO", "nav-overview", top=topbar(
    "nav-back-bagmaker", "BAG MAKER", 7, True, "SIM_LINE · TEST BUILD ONLY", "Switches act at once, in any mode"), body=f"""
<div class="row2">
<section class="card" style="flex:1">
  <h3 class="ct">Plant</h3>
  {tog("btn-sim-product-call", "lamp-sim-product-call", "Ishida calls for product", "Incline elevator runs in Auto", "CALL", G)}
  {tog("btn-sim-bm-fault", "lamp-sim-bm-fault", "Bag maker fault", "Healthy signal OFF while set", "FAULT", O)}
  {tog("btn-sim-bm-stopped", "lamp-sim-bm-stopped", "Bag maker stopped", "No bag of its own after a fault", "STOPPED", O)}
  <div style="display:flex;gap:10px;align-items:stretch">
    <div style="flex:1;display:flex;flex-direction:column;gap:4px"><span class="lbl mono">Pockets · Ishida → bag maker</span><div class="pk">{pockets}</div></div>
  </div>
  <div class="vals">{vb("val-sim-flap-pos", "Flap position", "0", "x0.1 s")}{vb("val-sim-pending", "Waiting for a bag", "1")}</div>
</section>
<section class="card" style="width:330px;flex:none">
  <div class="ch"><h3 class="ct">Counters</h3><span class="sub mono">RIGHT COLUMN = 0</span></div>
  <div class="cnt">
    {vb("val-sim-dumps", "Dumps", "13")}{vb("val-sim-empty-bags", "Empty bags", "0")}
    {vb("val-sim-drops", "Drops", "10")}{vb("val-sim-double-bags", "Double bags", "0")}
    {vb("val-sim-bags", "Good bags", "10")}{vb("val-sim-double-portions", "Double portion", "0")}
    <div></div>{vb("val-sim-moves-busy", "Move while busy", "0")}
    <div></div>{vb("val-sim-drops-busy", "Drop while busy", "0")}
  </div>
  <button class="btn2" id="btn-sim-count-reset" style="margin-top:auto"><span class="ms">exposure_zero</span>ZERO COUNTERS</button>
</section></div>
<section class="card" style="flex:none;flex-direction:row;align-items:center;gap:10px;padding:8px 12px">
  <span class="lbl mono" style="width:70px">Sim times</span>
  {"".join(f'<div style="flex:1"><span class="lbl mono">{l}</span><div class="ebox" id="{i}" style="height:32px"><span class="v" style="font-size:15px">{v}</span><span class="u">s</span></div></div>'
           for i, l, v in [("val-sim-ready-off", "Ishida dump", "1.0"), ("val-sim-flap-pitch", "Flap pitch", "2.0"),
                           ("val-sim-bm-start", "BM start", "0.5"), ("val-sim-bm-bag", "Bag time", "2.0"),
                           ("val-sim-bm-own-bag", "Own bag after", "1.5")])}
</section>""")

# ---------------------------------------------------------------- 6-13 conveyors (one manual screen each)
# key: (device no, CV, name, VFD, run output, healthy input, what runs it in Auto)
CONVEYORS = {
    "cv01": (1, "CV01", "Incline Elevator", 9, "Y0.11", "X0.12", "Runs while the line runs and the Ishida calls for product"),
    "cv02": (2, "CV02", "Reject Conveyor", 7, "Y0.9", "X0.9", "Runs while the line runs"),
    "cv04": (4, "CV04", "4-Station Conveyor", 8, "Y0.10", "X0.10", "Vacuum sealer line - not programmed yet, stays off"),
    "cv08": (8, "CV08", "Bagger Outfeed", 5, "Y0.7", "X0.7", "Runs while the bag maker line runs"),
    "cv09": (9, "CV09", "S-Curve", 4, "Y0.6", "X0.6", "Runs while the bag maker line runs"),
    "cv10": (10, "CV10", "Main Transfer", 3, "Y0.5", "X0.5", "Runs while the bag maker line runs"),
    "cv12": (12, "CV12", "End Curve", 6, "Y0.8", "X0.8", "Runs while the bag maker line runs"),
    "cv15": (15, "CV15", "X-ray Outfeed", 1, "Y0.3", "X0.3", "Runs whenever Auto runs"),
    # Update 12 - vacuum sealer branch (I/O TO CONFIRM)
    "cv16": (16, "CV16", "Checkweigher Feed", 10, "Y1.0", "X0.13", "Runs while the vacuum sealer line runs (once its I/O is fitted)"),
    "cv18": (18, "CV18", "Line 3 S-Curve", 11, "Y1.1", "X0.14", "Runs while the vacuum sealer line runs (once its I/O is fitted)"),
}


def conveyor(key):
    n, cv, name, vfd, y, x, auto = CONVEYORS[key]
    c = cv.lower()
    info = "".join(f'<div class="vb"><span class="lbl mono">{l}</span><span class="v" style="font-size:20px">{v}</span></div>'
                   for l, v in [("Drive", f"VFD{vfd}"), ("Run output", y), ("Healthy input", x)])
    return page(name, "AUTO", "nav-overview", top=topbar(
        "nav-back-overview", "OVERVIEW", n, False, f"DEVICE {n} · {cv} · CONVEYOR", "Jog works only in MANUAL"), body=f"""
<div class="row2">
<section class="card" style="flex:1">
  <h3 class="ct">{name}</h3>
  <div class="vals">{info}</div>
  <div>
    {sig(f"lamp-{c}-running", "Running - run command to the VFD", G)}
    {sig(f"lamp-{c}-healthy", "VFD healthy", G)}
    {sig(f"lamp-{c}-fault", "VFD fault latched - press RESET once the VFD is healthy", O)}
  </div>
  <div style="margin-top:auto;display:grid;grid-template-columns:80px 1fr;gap:4px 8px;border-top:1px solid #EDEEF0;padding-top:8px">
    <span class="lbl mono">In Auto</span><span style="font-size:13px">{auto}</span>
    <span class="lbl mono">In Wash</span><span style="font-size:13px">Runs while Wash runs</span>
    <span class="lbl mono">In Manual</span><span style="font-size:13px">Runs only while JOG is held</span>
  </div>
</section>
<section class="card" style="width:300px;flex:none">
  <h3 class="ct">Manual jog</h3>
  <button class="btn2 btnp" id="btn-{c}-jog" style="height:170px;flex-direction:column;gap:8px;font-size:20px"><span class="ms" style="font-size:44px">touch_app</span>HOLD TO JOG</button>
  <span class="note"><span class="ms">pan_tool</span>MANUAL mode only - stops when you let go</span>
  <div style="flex:1"></div>
  <span class="note"><span class="ms">info</span>A fault stops the jog until RESET</span>
</section></div>""")


for k in CONVEYORS:
    pages[k] = conveyor(k)

# ---------------------------------------------------------------- 16-18 machines of the vacuum sealer branch (Update 12)
# Same layout as a conveyor screen (so a copied conveyor screen fits): up to 3 signal lamps, optional hold button.
# key: (device no, short, name, info [(label, value)], lamps [(id, text, colour, tag, note)], button or None, modes)
MACHINES = {
    "sg": (13, "SG", "Singulator", [("Start output", "Y0.2"), ("Feedback", "none"), ("Line", "VAC")],
           [("lamp-sg-running", "Running - start signal to the singulator (Y0.2)", G, "q_xStartSingulator", "green"),
            ("lamp-sg-line", "Vacuum sealer line running", G, "hmi_xVacLineRun", "green")],
           ("btn-sg-jog", "HOLD TO RUN", "hmi_xSG_Jog"),
           ["Runs while the vacuum sealer line runs", "Runs while Wash runs", "Runs only while HOLD TO RUN is held"]),
    "cw": (17, "CW", "Checkweigher", [("Ready input", "X1.13"), ("Run signal out", "Y2.9"), ("Fault bit", "M248")],
           [("lamp-cw-signal", "Line running - signal to the checkweigher (Y2.9)", G, "q_xCW_Signal1", "green"),
            ("lamp-cw-ready", "Checkweigher ready (X1.13)", G, "i_xCW_Signal1", "green"),
            ("lamp-cw-fault", "Not ready while the line ran - press RESET once it is ready", O, "hmi_xCW_Fault", "red")],
           None,
           ["Gets \"line running\" while the vacuum sealer line runs", "No signal", "No signal"]),
    "vs": (11, "VS", "Vacuum Sealer", [("Ready input", "X1.11"), ("Line run lamp", "M219"), ("Fault bit", "M249")],
           [("lamp-vs-line", "Vacuum sealer line running", G, "hmi_xVacLineRun", "green"),
            ("lamp-vs-ready", "MultiVac ready (X1.11)", G, "i_xMultiVac_Ready", "green"),
            ("lamp-vs-fault", "Not ready while the line ran - press RESET once it is ready", O, "hmi_xVS_Fault", "red")],
           None,
           ["Must be ready while its line runs", "Not checked", "Not checked"]),
}


def machine(key):
    n, short, name, info, lamps, btn, modes = MACHINES[key]
    vals = "".join(f'<div class="vb"><span class="lbl mono">{l}</span><span class="v" style="font-size:20px">{v}</span></div>'
                   for l, v in info)
    if btn:
        bid, btxt, _ = btn
        right = f"""<h3 class="ct">Manual run</h3>
  <button class="btn2 btnp" id="{bid}" style="height:170px;flex-direction:column;gap:8px;font-size:20px"><span class="ms" style="font-size:44px">touch_app</span>{btxt}</button>
  <span class="note"><span class="ms">pan_tool</span>MANUAL mode only - stops when you let go</span>
  <div style="flex:1"></div>
  <span class="note"><span class="ms">info</span>Off until the new I/O is fitted (m_xVacLineFitted)</span>"""
    else:
        right = """<h3 class="ct">Notes</h3>
  <span class="note"><span class="ms">info</span>Vacuum sealer branch - Update 12</span>
  <span class="note"><span class="ms">cable</span>I/O to be confirmed by the electrician</span>
  <span class="note"><span class="ms">block</span>No faults until the I/O is fitted (m_xVacLineFitted)</span>
  <span class="note"><span class="ms">restart_alt</span>A fault stops the line until RESET</span>
  <div style="flex:1"></div>"""
    return page(name, "AUTO", "nav-overview", top=topbar(
        "nav-back-overview", "OVERVIEW", n, key == "vs", f"DEVICE {n} · {short} · {name.upper()}", "New - I/O to confirm"), body=f"""
<div class="row2">
<section class="card" style="flex:1">
  <h3 class="ct">{name}</h3>
  <div class="vals">{vals}</div>
  <div>
    {"".join(sig(i, t, c) for i, t, c, _, _ in lamps)}
  </div>
  <div style="margin-top:auto;display:grid;grid-template-columns:80px 1fr;gap:4px 8px;border-top:1px solid #EDEEF0;padding-top:8px">
    <span class="lbl mono">In Auto</span><span style="font-size:13px">{modes[0]}</span>
    <span class="lbl mono">In Wash</span><span style="font-size:13px">{modes[1]}</span>
    <span class="lbl mono">In Manual</span><span style="font-size:13px">{modes[2]}</span>
  </div>
</section>
<section class="card" style="width:300px;flex:none">
  {right}
</section></div>""")


for k in MACHINES:
    pages[k] = machine(k)

for name, html in pages.items():
    d = B / name
    d.mkdir(exist_ok=True)
    (d / "code.html").write_text(html, encoding="utf-8")
shutil.copy(S / "sample_home_v4/line_layout.png", B / "home/line_layout.png")

# ---------------------------------------------------------------- id -> PLC tag
# screen, id, tag, DIAScreen element / notes
NUM = {"home": 1, "bm_infeed": 2, "bagmaker": 3, "alarms": 4, "sim": 5,
       **{k: 6 + i for i, k in enumerate(CONVEYORS) if i < 8},
       "cv16": 15, "cv18": 16, "sg": 17, "cw": 18, "vs": 19}   # 14 = Recipes (made in DIAScreen)
DEV_SCREEN = {"elevator": "cv01", "reject": "cv02", "4st-conv": "cv04", "outfeed": "cv08", "scurve": "cv09",
              "main": "cv10", "end": "cv12", "xray-outfeed": "cv15",
              "cw-feed": "cv16", "l3-scurve": "cv18", "singulator": "sg", "checkweigher": "cw", "vac": "vs"}
COMMON = [
    ("btn-mode-auto", "hmi_xAutoPB", "Momentary - PLC releases it"),
    ("btn-mode-manual", "hmi_xManualPB", "Momentary - PLC releases it"),
    ("btn-mode-wash", "hmi_xWashPB", "Momentary - PLC releases it"),
    ("ind-mode", "hmi_iModeSelect", "Multistate Indicator on the word: 0 MANUAL, 1 AUTO, 2 WASH"),
    ("nav-overview", "", "Goto Screen 1"),
    ("nav-alarms", "", "Goto Screen 4"),
    ("lamp-alarm-fault", "hmi_xFaultIcon", "red"), ("lamp-alarm-warning", "hmi_xWarningIcon", "amber"),
    ("lamp-line-running", "q_xAutoOnLamp", "green"),
    ("btn-line-start", "hmi_xStart", "Momentary"), ("btn-line-stop", "hmi_xStop", "Momentary"),
    ("btn-line-reset", "hmi_xReset", "Momentary"), ("lamp-reset-needed", "hmi_xResetReady", "amber"),
    ("lamp-estop", "i_xEStop", "green = released (sim: M400)"),
]
SCREENS = {
    "home": [
        ("nav-dev-bm-infeed", "", "Goto Screen 2"), ("nav-dev-bm-infeed-row", "", "Goto Screen 2"),
        ("nav-dev-bagmaker", "", "Goto Screen 3"), ("nav-dev-bagmaker-row", "", "Goto Screen 3"),
        *[(f"nav-dev-{d}{r}", "", f"Goto Screen {NUM[k]}") for d, k in DEV_SCREEN.items() for r in ("", "-row")],
        ("lamp-elevator", "q_xVSD9_Run", "green"),
        ("lamp-reject", "q_xVSD7_Run", "green"), ("lamp-4st-conv", "q_xVSD8_Run", "green"),
        ("lamp-bm-infeed", "q_xVSD2_Run", "green"), ("lamp-bm-healthy", "i_xBM_Signal1", "green"),
        ("lamp-bm-busy", "hmi_xBM_Busy", "green"), ("lamp-outfeed", "q_xVSD5_Run", "green"),
        ("lamp-scurve", "q_xVSD4_Run", "green"), ("lamp-main", "q_xVSD3_Run", "green"),
        ("lamp-end", "q_xVSD6_Run", "green"), ("lamp-singulator", "q_xStartSingulator", "green"),
        ("lamp-xray", "i_xXray_Signal1", "green = ready"), ("lamp-xray-outfeed", "q_xVSD1_Run", "green"),
        ("lamp-vac", "i_xMultiVac_Ready", "green = ready"), ("lamp-cw-feed", "q_xVSD10_Run", "green"),
        ("lamp-checkweigher", "i_xCW_Signal1", "green = ready"), ("lamp-l3-scurve", "q_xVSD11_Run", "green"),
        ("lamp-chute-1", "i_xChute1_LightCurtain", "green"), ("lamp-chute-2", "i_xChute2_LightCurtain", "green"),
        ("lamp-chute-3", "i_xChute3_LightCurtain", "green"), ("lamp-chute-4", "i_xChute4_LightCurtain", "green"),
        ("ind-selector", "hmi_iLineSelect", "Multistate Indicator: 0 -> BM, 1 -> VAC"),
        ("btn-selector-bm", "hmi_xSelBagMaker", "Momentary - PLC releases it; only while not running"),
        ("btn-selector-vac", "hmi_xSelVacuumSealer", "Momentary - PLC releases it; only while not running"),
    ],
    "bm_infeed": [
        ("nav-back-overview", "", "Goto Screen 1"),
        ("lamp-bm-infeed", "q_xVSD2_Run", "green"),
        ("val-cv06-step", "hmi_iCV06_IndexStep", "Numeric Display"),
        ("val-cv06-fault-code", "hmi_iCV06_IndexFaultCode", "Numeric Display"),
        ("val-cv06-count", "hmi_diCV06_IndexCount", "Numeric Display, DINT (D6-D7)"),
        ("lamp-cv06-flap", "i_xMW_IndexSensor", "green"), ("lamp-ishida-ready", "i_xMW_DumpComplete", "green"),
        ("lamp-cv06-wait", "hmi_xCV06_WaitRequest", "amber"), ("lamp-cv06-stored", "hmi_xCV06_RequestStored", "amber"),
        ("lamp-cv06-full", "hmi_xCV06_Full", "green"), ("lamp-cv06-index-fault", "hmi_xCV06_IndexFault", "red"),
        ("lamp-cv06-empty", "hmi_xCV06_Empty", "amber"),
        ("btn-cv06-empty", "hmi_xCV06_Empty", "Maintained (toggle) - the PLC switches it off when empty"),
        ("val-mw-pulse-time", "hmi_wMW_PulseTime", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-cv06-settle-time", "hmi_wCV06_SettleTime", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-cv06-timeout", "hmi_wCV06_IndexTimeout", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-cv06-empty-time", "hmi_wCV06_EmptyTime", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-ls-drop-time", "hmi_wLS_DropTime", "Numeric Entry, x100 ms, 1 decimal (D50, Update 15)"),
        ("val-cv06-dump-step", "hmi_iCV06_DumpStep", "Numeric Display (D51, Update 16)"),
        ("val-ls-drop-delay", "hmi_wLS_DropDelay", "Numeric Entry, x100 ms, 1 decimal (D52, Update 16b)"),
        ("val-cv06-full-pockets", "hmi_iCV06_FullPockets", "Numeric Entry, INT 0-11, 0 decimals (D49, Update 18) - taken only while the infeed is stopped"),
        ("btn-cv06-count-reset", "hmi_xCV06_CountReset", "Momentary - PLC releases it"),
    ],
    "bagmaker": [
        ("nav-back-overview", "", "Goto Screen 1"), ("nav-sim", "", "Goto Screen 5"),
        ("lamp-bm-healthy", "i_xBM_Signal1", "green"), ("val-bm-step", "hmi_iBM_Step", "Numeric Display"),
        ("lamp-bm-busy", "hmi_xBM_Busy", "green"), ("lamp-bm-run", "q_xBM_RUN", "green"),
        ("lamp-bm-drop", "hmi_xBM_ProductAtFront", "amber"), ("lamp-bm-fault", "hmi_xBM_Fault", "red"),
        ("lamp-bm-reset-ready", "hmi_xBM_ResetReady", "amber"),
        ("btn-bm-test-run", "hmi_BM_Test_trigger", "Momentary - PLC releases it; Manual only"),
        ("btn-bm-skip-wait", "hmi_xBM_Request", "Momentary - PLC releases it"),
        ("val-bm-run-pulse", "hmi_wBM_DropSignalTime", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-bm-after-delay", "hmi_wBM_ReadyDelay", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-bm-recover-time", "hmi_wBM_RecoverTime", "Numeric Entry, x100 ms, 1 decimal"),
    ],
    "alarms": [
        ("btn-alarm-ack", "", "Alarm acknowledge (panel function)"),
        ("btn-alarm-reset", "hmi_xReset", "Momentary"),
    ],
    "sim": [
        ("nav-back-bagmaker", "", "Goto Screen 3"),
        ("btn-sim-product-call", "hmi_xSimProductCall", "Maintained (toggle)"), ("lamp-sim-product-call", "hmi_xSimProductCall", "green"),
        ("btn-sim-bm-fault", "hmi_xSimBM_Fault", "Maintained (toggle)"), ("lamp-sim-bm-fault", "hmi_xSimBM_Fault", "red"),
        ("btn-sim-bm-stopped", "hmi_xSimBM_Stopped", "Maintained (toggle)"), ("lamp-sim-bm-stopped", "hmi_xSimBM_Stopped", "amber"),
        ("lamp-sim-pocket-0", "", "address D25.0 (hmi_iSimPockets bit 0)"), ("lamp-sim-pocket-1", "", "address D25.1"),
        ("lamp-sim-pocket-2", "", "address D25.2"), ("lamp-sim-pocket-3", "", "address D25.3"),
        ("val-sim-flap-pos", "hmi_iSimFlapPos", "Numeric Display"), ("val-sim-pending", "hmi_iSimPending", "Numeric Display"),
        ("val-sim-dumps", "hmi_iSimDumps", "Numeric Display"), ("val-sim-drops", "hmi_iSimDrops", "Numeric Display"),
        ("val-sim-bags", "hmi_iSimBags", "Numeric Display"), ("val-sim-empty-bags", "hmi_iSimEmptyBags", "Numeric Display"),
        ("val-sim-double-bags", "hmi_iSimDoubleBags", "Numeric Display"),
        ("val-sim-double-portions", "hmi_iSimDoublePortions", "Numeric Display"),
        ("val-sim-moves-busy", "hmi_iSimMovesWhileBusy", "Numeric Display"),
        ("val-sim-drops-busy", "hmi_iSimDropsWhileBusy", "Numeric Display"),
        ("btn-sim-count-reset", "hmi_xSimCountReset", "Momentary - sim releases it"),
        ("val-sim-ready-off", "hmi_wSimReadyOffTime", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-sim-flap-pitch", "hmi_iSimFlapPitch", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-sim-bm-start", "hmi_wSimBM_StartDelay", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-sim-bm-bag", "hmi_wSimBM_BagTime", "Numeric Entry, x100 ms, 1 decimal"),
        ("val-sim-bm-own-bag", "hmi_wSimBM_OwnBagDelay", "Numeric Entry, x100 ms, 1 decimal"),
    ],
}
for k, (n, cv, name, vfd, y, x, auto) in CONVEYORS.items():
    c = cv.lower()
    SCREENS[k] = [
        ("nav-back-overview", "", "Goto Screen 1"),
        (f"lamp-{c}-running", f"q_xVSD{vfd}_Run", "green"),
        (f"lamp-{c}-healthy", f"i_xVSD{vfd}_Status", "green (sim: M4xx)"),
        (f"lamp-{c}-fault", f"hmi_x{cv}_Fault", "red"),
        (f"btn-{c}-jog", f"hmi_x{cv}_Jog", "Momentary - hold to run; MANUAL only"),
    ]
for k, (n, short, name, info, lamps, btn, modes) in MACHINES.items():
    SCREENS[k] = [("nav-back-overview", "", "Goto Screen 1")] + [(i, t, nt) for i, _, _, t, nt in lamps] + \
                 ([(btn[0], btn[2], "Momentary - hold to run; MANUAL only")] if btn else [])
with open(B / "tags.csv", "w", newline="", encoding="ascii") as f:
    w = csv.writer(f)
    w.writerow(["Screen", "No", "Element id", "Variable", "Notes"])
    for scr, rows in SCREENS.items():
        html = pages[scr]
        for i, t, n in COMMON + rows:
            if f'id="{i}"' not in html:
                raise SystemExit(f"{scr}: id {i} not on the page")
            w.writerow([scr, NUM[scr], i, t, n])

ALARMS = [
    ("D800.0", "E-stop pressed (panel)"), ("D800.1", "HMI E-stop pressed"),
    ("D800.2", "VFD9 fault - 1 Incline elevator"), ("D800.3", "VFD7 fault - 2 Reject conveyor"),
    ("D800.4", "VFD8 fault - 4 4-station conveyor"), ("D800.5", "VFD2 fault - 6 Bag maker infeed"),
    ("D800.6", "VFD5 fault - 8 Bagger outfeed"), ("D800.7", "VFD4 fault - 9 S-curve"),
    ("D800.8", "VFD3 fault - 10 Main transfer"), ("D800.9", "VFD6 fault - 12 End curve"),
    ("D800.10", "VFD1 fault - 15 X-ray outfeed"), ("D800.11", "X-ray not ready while running"),
    ("D800.12", "Infeed: Ishida did not dump"), ("D800.13", "Infeed: Ishida dump not finished"),
    ("D800.14", "Infeed: flap stuck on the index sensor"), ("D800.15", "Infeed: next flap not reached"),
    ("D801.0", "Bag maker fault - infeed stopped"),
    ("D801.1", "VFD10 fault - 16 Checkweigher feed"), ("D801.2", "VFD11 fault - 18 Line 3 S-curve"),
    ("D801.3", "Checkweigher not ready while running"), ("D801.4", "Vacuum sealer not ready while running"),
    ("D802.0", "E-stop released - press Reset"), ("D802.1", "Empty conveyor running"),
    ("D802.2", "Bag maker OK - press Reset"),
]
with open(B / "alarm_texts.csv", "w", newline="", encoding="ascii") as f:
    w = csv.writer(f)
    w.writerow(["Address", "Class", "Text"])
    for a, t in ALARMS:
        w.writerow([a, "Warning" if a.startswith("D802") else "Fault", t])
print("ok:", ", ".join(pages))
