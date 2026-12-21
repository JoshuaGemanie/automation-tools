# Writes alarm_history.svg (paste into Figma with Ctrl+V) and code.html (same page, for the Stitch -> DIA flow).
ROWS = [("14:21:07","15 Dec 2026","High level - Silo 1","ACTIVE"),
 ("13:58:40","15 Dec 2026","Fill valve fault - Silo 2","ACK'D"),
 ("11:12:33","15 Dec 2026","Vent fan overload","CLEARED"),
 ("09:47:02","15 Dec 2026","Low air pressure","CLEARED"),
 ("06:30:15","15 Dec 2026","Level probe signal lost - Silo 3","CLEARED"),
 ("22:05:51","14 Dec 2026","Fill valve fault - Silo 1","CLEARED"),
 ("17:44:19","14 Dec 2026","High level - Silo 2","CLEARED"),
 ("08:03:28","14 Dec 2026","Emergency stop pressed","CLEARED"),
 ("19:36:44","13 Dec 2026","Vent fan overload","CLEARED")]
COL = {"ACTIVE":"#dc2626","ACK'D":"#003fb1","CLEARED":"#555f6d"}
M = "font-family=\"JetBrains Mono, monospace\""
I = "font-family=\"Inter, sans-serif\""
def t(x,y,s,size,fill,font=M,w=400,extra=""):
    return f'<text x="{x}" y="{y}" {font} font-size="{size}" font-weight="{w}" fill="{fill}" {extra}>{s}</text>'
o=['<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="600" viewBox="0 0 1024 600">',
 '<rect width="1024" height="600" fill="#f4f5f7"/>',
 '<rect width="1024" height="48" fill="#f8f9fb"/><rect y="47" width="1024" height="1" fill="#c3c5d7"/>',
 t(16,31,"MPACT Silo",20,"#191c1e",I,700),'<rect x="141" y="12" width="1" height="24" fill="#c3c5d7"/>',
 t(154,29,"Alarm History",18,"#003fb1",I,600),
 '<rect x="287.5" y="11.5" width="85" height="24" rx="4" fill="#edeef0" stroke="#c3c5d7"/><circle cx="301" cy="23.5" r="5" fill="#16a34a"/>',
 t(314,27.5,"LOADING",11,"#191c1e",M,700,'letter-spacing="0.55"'),
 t(940,29,"14:32:05",14,"#191c1e",M,500),
 '<rect x="804" y="48" width="220" height="552" fill="#edeef0"/><rect x="804" y="48" width="1" height="552" fill="#c3c5d7"/>',
 '<rect x="16.5" y="64.5" width="771" height="461" rx="4" fill="#fff" stroke="#c3c5d7"/>',
 t(29,95,"Alarm History",18,"#191c1e",I,600), t(775,92,"LAST 7 DAYS",11,"#555f6d",M,700,'text-anchor="end" letter-spacing="0.55"'),
 '<rect x="29.5" y="107.5" width="745" height="405" rx="2" fill="#fff" stroke="#edeef0"/><rect x="30" y="108" width="744" height="36" fill="#f8f9fb"/><rect x="30" y="143" width="744" height="1" fill="#edeef0"/>']
for x,s in ((38,"TIME"),(126,"DATE"),(226,"MESSAGE"),(670,"STATE")): o.append(t(x,130,s,11,"#555f6d",M,700,'letter-spacing="0.55"'))
for i,r in enumerate(ROWS):
    y=144+i*40; o.append(f'<rect x="30" y="{y+39}" width="744" height="1" fill="#edeef0"/>')
    for x,s,c,w in ((38,r[0],"#191c1e",400),(126,r[1],"#191c1e",400),(226,r[2],"#191c1e",400),(670,r[3],COL[r[3]],700)): o.append(t(x,y+24,s,12,c,M,w))
o.append('<rect x="16" y="536" width="172" height="48" rx="4" fill="#003fb1"/>'+t(102,565,"ALARMS",14,"#fff",M,700,'text-anchor="middle"'))
for x,s in ((200,"PREV"),(354,"NEXT")): o.append(f'<rect x="{x+.5}" y="536.5" width="141" height="47" rx="4" fill="#fff" stroke="#737686"/>'+t(x+71,565,s,14,"#191c1e",M,700,'text-anchor="middle"'))
o.append(t(510,564,"Showing 1-9 of 42 events",10.5,"#555f6d"))
o.append(t(861,89,"Silo Loading",15,"#191c1e",I,600)+'<rect x="821" y="68" width="32" height="32" rx="4" fill="#003fb1"/>')
for i,s in enumerate(("Home","Material","Fill Setpoint","Valve Position","Alarms")):
    y=116+i*44; act=s=="Alarms"
    if act: o.append(f'<rect x="817" y="{y}" width="195" height="40" rx="4" fill="#1a56db"/><rect x="1008" y="{y}" width="4" height="40" fill="#003fb1"/><circle cx="978" cy="{y+20}" r="6" fill="#dc2626"/><circle cx="994" cy="{y+20}" r="6" fill="#c3c5d7"/>')
    o.append(t(851,y+25,s,14,"#d4dcff" if act else "#191c1e",M,500))
o.append('<rect x="817.5" y="538.5" width="194" height="49" rx="4" fill="#fff" stroke="#c3c5d7"/><circle cx="836" cy="563" r="10" fill="#16a34a"/>'+t(854,558,"E-STOP",11,"#555f6d",M,700,'letter-spacing="0.55"')+t(854,575,"OK · HARDWIRED",14,"#191c1e",M,700))
o.append('</svg>')
svg="\n".join(o)
open("alarm_history.svg","w",encoding="utf-8").write(svg)
open("code.html","w",encoding="utf-8").write('<!DOCTYPE html><html><head><meta charset="utf-8"><title>Alarm History</title><style>body{margin:0}</style></head><body>'+svg+'</body></html>')
