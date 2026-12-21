"""Generate rotary valve SVGs (red = stopped, orange = tripped/fault) for the HMI."""
import math
from pathlib import Path

PALETTES = {
    "red":    {"light": "#ff7a6e", "mid": "#d8281c", "dark": "#7e0f08", "edge": "#5a0a05"},
    "orange": {"light": "#ffcf7a", "mid": "#f28a12", "dark": "#a35000", "edge": "#6e3600"},
    "green":  {"light": "#86e892", "mid": "#22a13a", "dark": "#0d5c1c", "edge": "#073d11"},
    "grey":   {"light": "#ececec", "mid": "#a8a8a8", "dark": "#5e5e5e", "edge": "#3c3c3c"},
}

# Rotor start angle per frame. 6 vanes repeat every 60 deg, so a 30 deg offset is the
# only distinct second position; toggling the two frames makes the rotor look like it turns.
FRAMES = {"": 30, "_rotated": 0}

def vane(angle_deg):
    a = math.radians(angle_deg)
    x2, y2 = 60 + 29 * math.cos(a), 70 + 29 * math.sin(a)
    return (f'<line x1="60" y1="70" x2="{x2:.1f}" y2="{y2:.1f}" stroke="url(#vane)" '
            f'stroke-width="5" stroke-linecap="round"/>')

def bolt(cx, cy):
    return f'<circle cx="{cx}" cy="{cy}" r="2.2" fill="#3a3a3a" stroke="#d0d0d0" stroke-width="0.6"/>'

def svg(p, start=30):
    vanes = "\n    ".join(vane(start + i * 60) for i in range(6))
    corner_bolts = "\n  ".join(bolt(x, y) for x, y in [(26, 34), (94, 34), (26, 106), (94, 106)])
    flange_bolts = "\n  ".join(bolt(x, y) for y in (8, 132) for x in (36, 84))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="120" height="140" viewBox="0 0 120 140">
  <defs>
    <linearGradient id="body" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{p["dark"]}"/>
      <stop offset="0.35" stop-color="{p["light"]}"/>
      <stop offset="0.6" stop-color="{p["mid"]}"/>
      <stop offset="1" stop-color="{p["dark"]}"/>
    </linearGradient>
    <linearGradient id="flange" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{p["light"]}"/>
      <stop offset="1" stop-color="{p["dark"]}"/>
    </linearGradient>
    <radialGradient id="bore" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#5a5a5a"/>
      <stop offset="0.85" stop-color="#2a2a2a"/>
      <stop offset="1" stop-color="#111111"/>
    </radialGradient>
    <linearGradient id="vane" gradientUnits="userSpaceOnUse" x1="31" y1="41" x2="89" y2="99">
      <stop offset="0" stop-color="#f4f4f4"/>
      <stop offset="0.5" stop-color="#c4c4c4"/>
      <stop offset="1" stop-color="#8a8a8a"/>
    </linearGradient>
    <linearGradient id="steel" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#f4f4f4"/>
      <stop offset="0.5" stop-color="#b8b8b8"/>
      <stop offset="1" stop-color="#7a7a7a"/>
    </linearGradient>
  </defs>
  <!-- inlet neck + flange -->
  <rect x="42" y="12" width="36" height="16" fill="url(#body)" stroke="{p["edge"]}" stroke-width="1"/>
  <rect x="28" y="3" width="64" height="10" rx="1.5" fill="url(#flange)" stroke="{p["edge"]}" stroke-width="1"/>
  <!-- outlet neck + flange -->
  <rect x="42" y="112" width="36" height="16" fill="url(#body)" stroke="{p["edge"]}" stroke-width="1"/>
  <rect x="28" y="127" width="64" height="10" rx="1.5" fill="url(#flange)" stroke="{p["edge"]}" stroke-width="1"/>
  {flange_bolts}
  <!-- valve body -->
  <rect x="18" y="26" width="84" height="88" rx="9" fill="url(#body)" stroke="{p["edge"]}" stroke-width="1.5"/>
  {corner_bolts}
  <!-- rotor housing -->
  <circle cx="60" cy="70" r="35" fill="{p["dark"]}" stroke="{p["edge"]}" stroke-width="1.5"/>
  <circle cx="60" cy="70" r="31" fill="url(#bore)"/>
  <!-- rotor -->
  <g>
    {vanes}
  </g>
  <circle cx="60" cy="70" r="8" fill="url(#steel)" stroke="#555555" stroke-width="1"/>
  <circle cx="60" cy="70" r="3" fill="#444444"/>
</svg>
'''

out = Path(__file__).parent
for name, pal in PALETTES.items():
    for suffix, start in FRAMES.items():
        path = out / f"rotary_valve_{name}{suffix}.svg"
        path.write_text(svg(pal, start), encoding="utf-8")
        print("wrote", path.name)
