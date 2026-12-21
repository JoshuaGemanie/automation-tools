"""Recipes screen mock-up (Enhanced Recipe), built on Home v5's header and nav.

    python gen.py      -> code.html (then: python ../../render.py code.html)

DIAScreen: Enhanced Recipe, Recipe Read Address {EtherLink2_1}1@D40, 8 fields Unsigned Decimal length 1.
Control Block "Enhanced Recipe Control" = $50: $50.2 write recipe -> PLC, $50.1 read PLC -> recipe.
Elements: val-rcp-no (ENRCPNO), val-rcp-name (ENRCPGNAME), val-rcp-1..8 (recipe values, ENRCP buffer),
val-plc-1..8 (D40-D47 now in the PLC), btn-rcp-write ($50.2), btn-rcp-read ($50.1).
"""
import pathlib
import re
import sys

H = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent.parent / "editor"))
import edits_layer  # noqa: E402

# (name, PLC address, recipe value, value in PLC now) - x0.1 s, defaults from GVL_HMI.csv
ROWS = [("Ishida dump pulse", "D40", "0.2", "0.2"), ("Infeed settle time", "D41", "0.5", "0.5"),
        ("Index timeout", "D42", "5.0", "5.0"), ("Empty line time", "D43", "300.0", "300.0"),
        ("Bag maker drop signal", "D44", "1.0", "1.0"), ("Bag maker ready delay", "D45", "2.0", "2.5"),
        ("Bag maker recover time", "D46", "5.0", "5.0"), ("Line selector travel", "D47", "1.5", "1.5")]
RECIPES = ["Standard 1 kg", "Small bag 500 g", "Large bag 2 kg", "Wash / test", "Spare"]

home = edits_layer.strip((H.parent / "home_v5" / "code.html").read_text(encoding="utf-8"))
head, rest = home.split("<body>", 1)
nav = rest[rest.index("<nav>"):rest.index("</nav>") + 6]
nav = nav.replace('id="nav-overview" class="on"', 'id="nav-overview"').replace('id="nav-recipes"', 'id="nav-recipes" class="on"')
nav = nav.replace("Bag maker line</div>", "Line 2 &amp; 3</div>")      # user's heading (editor, 2026-12-07)
nav = re.sub(r'<div class="mono" style="font-size:10px;color:#737686">TEST HMI · SIM BUILD</div>', "", nav)
header = rest[rest.index("<header>"):rest.index("</header>") + 9]
header = header.replace("Malelane Packer HMI", "Baobab Junction").replace(">Line Overview<", ">Recipes<")

css = """
.rc{flex:1;display:flex;gap:12px;padding:16px;min-width:0}
.rl{width:250px;flex-shrink:0;background:#fff;border:1px solid #C3C5D7;display:flex;flex-direction:column}
.rl h4,.rt h4{font-size:12px;letter-spacing:.08em;color:#434654;font-family:'JetBrains Mono',monospace;padding:10px 12px;border-bottom:1px solid #EDEEF0;font-weight:700}
.rl .sel{padding:10px 12px;display:flex;flex-direction:column;gap:6px;border-bottom:1px solid #EDEEF0}
.rl .lab{font-size:11px;color:#737686;font-family:'JetBrains Mono',monospace;letter-spacing:.06em}
.ebox{height:38px;border:1px solid #C3C5D7;background:#F8F9FB;display:flex;align-items:center;padding:0 10px;font:700 18px 'JetBrains Mono',monospace;color:#003FB1}
.ebox.name{font:600 15px Inter,sans-serif;color:#191C1E}
.rlist{flex:1;padding:6px 0}
.rlist div{display:flex;gap:10px;align-items:center;padding:7px 12px;font-size:14px}
.rlist div .n{width:22px;height:22px;background:#E7E8EA;font:700 12px/22px 'JetBrains Mono',monospace;text-align:center}
.rlist div.on{background:#E8EEFB;color:#003FB1;font-weight:600}
.rlist div.on .n{background:#003FB1;color:#fff}
.rt{flex:1;background:#fff;border:1px solid #C3C5D7;display:flex;flex-direction:column;min-width:0}
table{border-collapse:collapse;width:100%}
th{font:700 11px 'JetBrains Mono',monospace;letter-spacing:.06em;color:#737686;text-align:left;padding:6px 12px;border-bottom:1px solid #C3C5D7;background:#F8F9FB}
td{padding:4px 12px;border-bottom:1px solid #EDEEF0;font-size:14px;height:38px}
td.a{font:500 12px 'JetBrains Mono',monospace;color:#737686}
td .ebox{height:30px;width:110px;font-size:16px;justify-content:flex-end}
td .now{font:700 16px 'JetBrains Mono',monospace;color:#434654;display:inline-block;width:90px;text-align:right}
td .now.diff{color:#A15C00}
td.u{color:#737686;font-size:12px;width:20px}
.ract{display:flex;gap:10px;padding:10px 12px;margin-top:auto;border-top:1px solid #EDEEF0;align-items:center}
.rbtn{height:48px;padding:0 16px;display:flex;align-items:center;gap:6px;font:700 14px 'JetBrains Mono',monospace;letter-spacing:.04em;border:1px solid #C3C5D7;border-radius:2px;background:#fff;color:#191C1E}
.rbtn.go{background:#003FB1;border-color:#003FB1;color:#fff}.rbtn.go .ms{color:#fff}
.rnote{font-size:12px;color:#737686;margin-left:auto;max-width:200px}
td:first-child{white-space:nowrap}
.rbtn{white-space:nowrap;padding:0 12px}
.rl .ebox.name{justify-content:flex-start;font:600 15px Inter,sans-serif;color:#191C1E}
.rl .ebox{justify-content:flex-end}
th{white-space:nowrap}

"""
rows = "".join(
    f'<tr><td>{n}</td><td class="a">{a}</td><td><div class="ebox" id="val-rcp-{i}"><span class="v">{v}</span></div></td>'
    f'<td><span class="now{" diff" if v != now else ""}" id="val-plc-{i}">{now}</span></td><td class="u">s</td></tr>'
    for i, (n, a, v, now) in enumerate(ROWS, 1))
lst = "".join(f'<div class="{"on" if k == 0 else ""}"><span class="n">{k + 1}</span>{r}</div>' for k, r in enumerate(RECIPES))
main = f"""<div class="wrap">
<main class="rc">
  <section class="rl">
    <h4>RECIPE</h4>
    <div class="sel"><span class="lab">NUMBER</span><div class="ebox" id="val-rcp-no"><span class="v">1</span></div>
      <span class="lab">NAME</span><div class="ebox name" id="val-rcp-name"><span class="v">{RECIPES[0]}</span></div></div>
    <div class="rlist">{lst}</div>
  </section>
  <section class="rt">
    <h4>TIMER SETTINGS · RECIPE 1</h4>
    <table><tr><th>SETTING</th><th>PLC</th><th>IN RECIPE</th><th>IN MACHINE NOW</th><th></th></tr>{rows}</table>
    <p class="rnote" style="margin:8px 12px;max-width:none">Amber = the machine differs from the recipe. LOAD TO MACHINE writes the recipe to D40-D47.</p>
    <div class="ract">
      <button class="rbtn go" id="btn-rcp-write"><span class="ms">download</span>LOAD TO MACHINE</button>
      <button class="rbtn" id="btn-rcp-read"><span class="ms">upload</span>READ FROM MACHINE</button>
    </div>
  </section>
</main>
{nav}
</div>
"""
html = head.replace("</style>", css + "</style>").replace("<title>Malelane home v5</title>", "<title>Recipes</title>")
html += "<body>\n" + header + "\n" + main + "</body></html>\n"
(H / "code.html").write_text(html, encoding="utf-8")
print("recipes/code.html written")
