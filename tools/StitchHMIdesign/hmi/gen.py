"""Write every HMI screen of the Line 2 packer as HTML in the Industrial Precision style.

    python gen.py            -> screens/<NN_name>/code.html  (for the converter: elements, table)
                                bg/<NN_name>/code.html       (same page, live values hidden: the background picture)

Screen numbers match the DIAScreen screens (1 = Overview ... 16). Element ids follow STYLE-GUIDE.md:
btn-* Momentary, nav-* Goto Screen, lamp-* 16 px lamps. Live numbers sit in <span class="live">, hidden in bg/.
"""
import shutil
from pathlib import Path

HERE = Path(__file__).parent
TITLE = "Line 2 Packer HMI"

# (marker no, id, name, kind, x %, y % on the layout picture)
DEVICES = [
    (1, "elevator", "Incline Elevator", "conv", 16, 11),
    (2, "infeed", "Infeed Belt", "conv", 10.5, 23.5),
    (3, "feed-hopper", "Feed Hopper", "hopper", 21.7, 22.5),
    (4, "cleated", "Cleated Incline", "conv", 26, 20.5),
    (5, "4head", "4-Head Station", "4head", 32.5, 22.5),
    (6, "bagger-feed", "Bagger Feed Conveyor", "conv", 28, 35),
    (7, "bagger", "Bagger (VFFS)", "bagger", 35, 50),
    (8, "outfeed", "Bagger Outfeed", "conv", 43, 66.5),
    (9, "scurve", "S-Curve Transfer", "conv", 57, 74.5),
    (10, "main", "Main Transfer", "conv", 54.5, 82.5),
    (11, "merge", "Upper Merge Line", "conv", 66, 63.5),
    (12, "end", "End Curve / Discharge", "conv", 88, 61),
    (13, "return", "Return Curve", "conv", 26, 85.5),
]
SCREENS = ["01_overview", "02_recipes", "03_alarms"] + [f"{3 + n:02d}_dev_{d}" for n, d, *_ in DEVICES]
SCREEN_NO = {s: i + 1 for i, s in enumerate(SCREENS)}

KIND = {   # values (label, sample, unit), jog buttons (id suffix, text, icon), interlocks
    "conv": ([("Belt Speed", "0.42", "m/s"), ("Motor Current", "3.1", "A"), ("Run Hours", "1240", "h")],
             [("fwd", "FWD", "arrow_forward"), ("rev", "REV", "arrow_back")],
             ["Guard closed", "Downstream ready", "Drive healthy", "No jam detected"]),
    "hopper": ([("Level", "68", "%"), ("Vibrator", "45", "%"), ("Run Hours", "860", "h")],
               [("start", "START", "play_arrow"), ("stop", "STOP", "stop")],
               ["Lid closed", "Incline running", "Drive healthy", "Level sensor OK"]),
    "4head": ([("Target Weight", "1000", "g"), ("Last Weight", "1002.4", "g"), ("Dumps / Min", "24", "/min")],
              [("start", "START", "play_arrow"), ("stop", "STOP", "stop")],
              ["Guards closed", "Bagger ready", "Air pressure OK", "Load cells OK"]),
    "bagger": ([("Speed", "24", "bpm"), ("Bag Length", "220", "mm"), ("Total Bags", "12480", "")],
               [("start", "START", "play_arrow"), ("stop", "STOP", "stop")],
               ["Doors closed", "Film loaded", "Jaw temp OK", "Outfeed ready"]),
}

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1024px;height:600px;overflow:hidden;background:#F4F5F7;font-family:Inter,sans-serif;color:#191C1E;display:flex;flex-direction:column}
.mono{font-family:'JetBrains Mono',monospace}
.ms{font-family:'Material Symbols Outlined';font-size:20px;line-height:1;color:#555F6D;font-weight:400}
button{font-family:inherit;border:none;background:none;cursor:pointer}
header{height:48px;flex-shrink:0;background:#F8F9FB;border-bottom:1px solid #C3C5D7;display:flex;align-items:center;justify-content:space-between;padding:0 16px}
.hl{display:flex;align-items:center;gap:16px}
.title{font-size:20px;font-weight:700}
.vdiv{width:0;height:24px;border-left:1px solid #C3C5D7}
.page{font-size:18px;font-weight:600;color:#003FB1}
.hr{display:flex;align-items:center;gap:16px}
.seg{display:flex;background:#EDEEF0;border:1px solid #C3C5D7;border-radius:2px;padding:2px;gap:2px}
.seg button{height:38px;min-width:92px;font-size:14px;font-weight:700;letter-spacing:.05em;padding:0 12px;color:#434654;border-radius:2px;font-family:'JetBrains Mono',monospace;display:flex;align-items:center;justify-content:center;gap:6px}
.seg button .ms{font-size:18px;color:inherit}
.seg button.on{background:#003FB1;color:#fff}
.clock{display:flex;align-items:center;gap:6px;font-size:13px;font-weight:700;color:#555F6D}
.wrap{flex:1;display:flex;overflow:hidden}
main{flex:1;padding:16px;display:flex;gap:16px;overflow:hidden}
.card{background:#fff;border:1px solid #C3C5D7;padding:12px 16px;display:flex;flex-direction:column;gap:8px}
.ch{display:flex;justify-content:space-between;align-items:center}
.ct{font-size:18px;font-weight:600}
.sub{font-size:12px;color:#555F6D;letter-spacing:.05em}
.lbl{font-size:11px;font-weight:500;color:#555F6D;letter-spacing:.05em;text-transform:uppercase;display:block}
.lamp{width:16px;height:16px;border-radius:50%;flex-shrink:0;display:inline-block}
.val{font:700 24px/32px 'JetBrains Mono',monospace;color:#003FB1;display:flex;align-items:baseline;gap:6px}
.val small{font-size:14px;font-weight:500;color:#434654}
.chip{font:700 11px/14px 'JetBrains Mono',monospace;padding:3px 8px;border-radius:2px;letter-spacing:.05em}
.run{background:#DCFCE7;color:#166534}
.btn2{height:48px;font-size:14px;font-weight:700;border:1px solid #737686;color:#191C1E;display:flex;align-items:center;justify-content:center;gap:6px;border-radius:2px;letter-spacing:.03em}
.btn2 .ms{font-size:18px;color:#191C1E}
.btnp{background:#003FB1;color:#fff;border-color:#003FB1}
.btnp .ms{color:#fff}
nav{width:220px;flex-shrink:0;background:#EDEEF0;border-left:1px solid #C3C5D7;display:flex;flex-direction:column}
.sys{padding:16px;border-bottom:1px solid #C3C5D7;display:flex;gap:12px;align-items:center}
.sq{width:32px;height:32px;background:#1A56DB;border-radius:2px;display:flex;align-items:center;justify-content:center}
.sq .ms{color:#D4DCFF}
.items{flex:1;padding:8px 0}
.items button{width:100%;height:48px;display:flex;align-items:center;gap:12px;padding:0 16px;font-family:'JetBrains Mono',monospace;font-size:13px;color:#434654;text-align:left}
.items button.on{background:#1A56DB;color:#D4DCFF;border-right:4px solid #003FB1}
.items button.on .ms{color:#D4DCFF}
.es{margin:12px;background:#fff;border:1px solid #C3C5D7;padding:10px 12px;display:flex;align-items:center;gap:10px}
.n::before{content:attr(data-n)}
"""
BG_CSS = ".live{visibility:hidden}"
HEAD = ('<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700'
        '&display=swap" rel="stylesheet"/>\n<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:'
        'wght,FILL@400,0..1&display=swap" rel="stylesheet"/>')
GREEN, GREY = "#16A34A", "#C3C5D7"


def page(name, mode, active, body, bg):
    modes = "".join(f'<button id="btn-mode-{m}"{" class=on" if m == mode else ""}><span class="ms">{i}</span>{m.upper()}</button>'
                    for m, i in (("auto", "autorenew"), ("manual", "pan_tool"), ("wash", "water_drop")))
    navs = "".join(f'<button id="nav-{k}"{" class=on" if k == active else ""}><span class="ms">{i}</span>{t}</button>'
                   for k, i, t in (("overview", "home", "Home / Overview"), ("recipes", "menu_book", "Recipes"),
                                   ("alarms", "notifications_active", "Alarms")))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><title>{name}</title>
{HEAD}
<style>{CSS}{BG_CSS if bg else ""}</style></head>
<body>
<header>
  <div class="hl"><span class="title">{TITLE}</span><div class="vdiv"></div><span class="page">{name}</span></div>
  <div class="hr"><div class="seg">{modes}</div>
    <div class="clock mono"><span class="ms" style="font-size:18px">schedule</span><span class="live">14:32:05</span></div></div>
</header>
<div class="wrap">
<main>{body}</main>
<nav>
  <div class="sys"><div class="sq"><span class="ms">dns</span></div><div><div style="font-weight:700;font-size:14px">Packing Line 2</div><div class="mono" style="font-size:10px;color:#737686">MALELANE</div></div></div>
  <div class="items">{navs}</div>
  <div class="es"><span class="lamp" id="lamp-estop" style="background:{GREEN}"></span><div><span class="lbl mono">E-Stop</span><span class="mono" style="font-weight:700;font-size:13px">OK · HARDWIRED</span></div></div>
</nav>
</div>
</body></html>
"""


def overview():
    marks = "".join(
        f'<button class="mk{" key" if k in ("4head", "bagger") else ""}" id="nav-dev-{k}" style="left:{x}%;top:{y}%">{n}</button>'
        for n, k, _, _, x, y in DEVICES)
    rows = [f'<div class="li"><span class="n{" key" if k in ("4head", "bagger") else ""}" data-n="{n}"></span>'
            f'{"<b>" + nm + "</b>" if k in ("4head", "bagger") else nm}<span class="lamp" id="lamp-{k}" style="background:{GREEN}"></span></div>'
            for n, k, nm, *_ in DEVICES]
    order = [r for pair in zip(rows[:7], rows[7:] + [""]) for r in pair]    # two columns: 1-7 left, 8-13 right
    return f"""
<style>
.plan{{position:relative;width:740px;height:411px;border:1px solid #EDEEF0}}
.plan img{{width:100%;height:100%;display:block}}
.mk{{position:absolute;transform:translate(-50%,-50%);width:30px;height:30px;background:#003FB1;color:#fff;font:700 13px/30px 'JetBrains Mono',monospace;text-align:center;outline:2px solid #fff}}
.mk.key,.n.key{{background:#BA1A1A}}
.legend{{position:absolute;left:44%;top:2%;width:54%;display:grid;grid-template-columns:1fr 1fr;gap:2px 14px;background:#fff;border:1px solid #C3C5D7;padding:8px 12px}}
.legend h4{{grid-column:1/3;font:500 11px/14px 'JetBrains Mono',monospace;letter-spacing:.05em;color:#555F6D;text-transform:uppercase;margin-bottom:2px}}
.li{{display:flex;align-items:center;gap:6px;font-size:11.5px;height:22px;white-space:nowrap}}
.li .n{{width:18px;height:18px;background:#003FB1;color:#fff;font:700 10px/18px 'JetBrains Mono',monospace;text-align:center;flex-shrink:0}}
.li .lamp{{margin-left:auto}}
.hint{{display:flex;align-items:center;gap:6px;font-size:12px;color:#555F6D;letter-spacing:.05em}}
.hint .ms{{font-size:18px}}
</style>
<section class="card" style="flex:1">
  <div class="ch"><h3 class="ct">Packing Line Layout</h3><span class="sub mono">FLOW: INFEED → 4-HEAD → BAGGER → OUTFEED</span></div>
  <div class="plan"><img src="line_layout.png" alt=""/>{marks}
    <div class="legend"><h4>Stations &amp; conveyors</h4>{"".join(order)}</div>
  </div>
  <div class="hint mono"><span class="ms">touch_app</span>TAP A NUMBER TO OPEN THAT DEVICE'S MANUAL CONTROL</div>
</section>"""


def recipes():
    names = ["Maize 1 kg", "Maize 2.5 kg", "Maize 5 kg", "Rice 1 kg", "Rice 2 kg", "Beans 500 g"]
    lst = "".join(f'<button class="btn2{" sel" if i == 1 else ""}" id="btn-recipe-{i}">{t}</button>'
                  for i, t in enumerate(names, 1))
    params = [("weight", "Target Weight", "1000", "g"), ("feed", "4-Head Feed Time", "350", "ms"),
              ("baglen", "Bag Length", "220", "mm"), ("bagspeed", "Bagger Speed", "24", "bpm"),
              ("convspeed", "Conveyor Speed", "0.42", "m/s")]
    prow = "".join(f"""<div class="prow"><span class="pl">{label}</span>
      <button class="sqb" id="btn-{k}-minus"><span class="ms">remove</span></button>
      <div class="pv"><span class="live">{v}</span><small>{u}</small></div>
      <button class="sqb" id="btn-{k}-plus"><span class="ms">add</span></button></div>""" for k, label, v, u in params)
    return f"""
<style>
.rl .btn2{{justify-content:flex-start;padding:0 14px;height:52px;border-color:#C3C5D7}}
.rl .btn2.sel{{background:#1A56DB;color:#D4DCFF;border-color:#1A56DB}}
.prow{{display:flex;align-items:center;gap:10px;height:56px;border-bottom:1px solid #EDEEF0}}
.pl{{flex:1;font-size:15px;font-weight:600}}
.sqb{{width:52px;height:44px;border:1px solid #737686;border-radius:2px;display:flex;align-items:center;justify-content:center}}
.sqb .ms{{font-size:22px;color:#191C1E}}
.pv{{width:150px;height:44px;border:1px solid #737686;display:flex;align-items:center;justify-content:flex-end;gap:6px;padding:0 10px;font:700 20px 'JetBrains Mono',monospace;color:#003FB1}}
.pv small{{font-size:12px;font-weight:500;color:#434654;width:28px}}
</style>
<section class="card rl" style="width:240px">
  <h3 class="ct">Recipe List</h3>{lst}
</section>
<section class="card" style="flex:1">
  <div class="ch"><h3 class="ct">Recipe Parameters</h3><span class="sub mono">MAIZE 2.5 KG</span></div>
  {prow}
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:auto">
    <button class="btn2 btnp" id="btn-recipe-load"><span class="ms">upload</span>LOAD TO LINE</button>
    <button class="btn2" id="btn-recipe-save"><span class="ms">save</span>SAVE</button></div>
</section>"""


def alarms():
    return """
<style>
.ah{display:grid;grid-template-columns:90px 110px 1fr 90px;padding:6px 8px;background:#EDEEF0;border:1px solid #C3C5D7}
.area{flex:1;border:1px solid #C3C5D7;border-top:none;background:#fff}
</style>
<section class="card" style="flex:1">
  <div class="ch"><h3 class="ct">Alarm List</h3><span class="sub mono">ACTIVE AND HISTORY</span></div>
  <div class="ah lbl mono"><span>Time</span><span>Date</span><span>Message</span><span>State</span></div>
  <div class="area"></div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
    <button class="btn2 btnp" id="btn-alarm-ack"><span class="ms">done_all</span>ACKNOWLEDGE</button>
    <button class="btn2" id="btn-alarm-reset"><span class="ms">restart_alt</span>RESET</button></div>
</section>"""


def device(n, k, name, kind):
    vals, jogs, ilks = KIND[kind]
    v = "".join(f'<div class="vb"><span class="lbl mono">{lb}</span><div class="val"><span class="live">{s}</span><small>{u}</small></div></div>'
                for lb, s, u in vals)
    j = "".join(f'<button class="btn2 big" id="btn-{k}-{s}"><span class="ms">{i}</span>{t}</button>' for s, t, i in jogs)
    il = "".join(f'<div class="il"><span class="lamp" id="lamp-{k}-ilk-{i}" style="background:{GREEN}"></span>{t}</div>'
                 for i, t in enumerate(ilks, 1))
    return f"""
<style>
.vb{{padding:10px 0;border-bottom:1px solid #EDEEF0}}
.big{{height:64px;font-size:16px}}
.il{{display:flex;align-items:center;gap:10px;height:44px;border-bottom:1px solid #EDEEF0;font-size:14px}}
</style>
<div style="flex:1;display:flex;flex-direction:column;gap:12px">
  <div style="display:flex;align-items:center;gap:12px">
    <button class="btn2" id="nav-back-overview" style="width:150px;height:44px"><span class="ms">arrow_back</span>OVERVIEW</button>
    <span class="sub mono">DEVICE {n} OF 13 · MANUAL CONTROL</span></div>
  <section class="card" style="flex:1">
    <div class="ch"><h3 class="ct">{name}</h3><span style="display:flex;align-items:center;gap:8px"><span class="chip run">READY</span><span class="lamp" id="lamp-{k}" style="background:{GREEN}"></span></span></div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px">{v}</div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-top:auto">{j}
      <button class="btn2 big" id="btn-{k}-reset"><span class="ms">restart_alt</span>RESET FAULT</button></div>
  </section>
</div>
<section class="card" style="width:220px">
  <h3 class="ct">Interlocks</h3>{il}
</section>"""


def main():
    pages = {"01_overview": ("Line Overview", "auto", "overview", overview()),
             "02_recipes": ("Recipes", "auto", "recipes", recipes()),
             "03_alarms": ("Active Alarms", "auto", "alarms", alarms())}
    for (n, k, nm, kind, *_), s in zip(DEVICES, SCREENS[3:]):
        pages[s] = (nm, "manual", None, device(n, k, nm, kind))
    for sub, bg in (("screens", False), ("bg", True)):
        for s, (nm, mode, act, body) in pages.items():
            d = HERE / sub / s
            d.mkdir(parents=True, exist_ok=True)
            (d / "code.html").write_text(page(nm, mode, act, body, bg), encoding="utf-8")
            if s == "01_overview":
                shutil.copy(HERE.parent / "sample_overview" / "line_layout.png", d / "line_layout.png")
    print(len(pages), "screens:", ", ".join(f"{SCREEN_NO[s]}={s}" for s in pages))


if __name__ == "__main__":
    main()
