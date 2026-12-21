"""PLC profile: what QET_Automation needs to wire a CPU, derived from its spec.

The spec's `profile:` section gives the address style, the supply terminals, the input commons and the ports.
The channel lists and the relay output groups come from the pins: an addressed pin is a channel; in a block
with outputs, a pin without an address is a common that serves the outputs after it, up to the next common.
Written to QET_Automation\\library\\plc_profiles\\<key>.yaml (src: qetlib), next to the catalogue row.
"""
import os
import re

import yaml

MARK = "src: qetlib"
STYLES = {"siemens": (r"^I\d+\.[0-7]$", r"^Q\d+\.[0-7]$"),
          "delta": (r"^X\d+\.([0-9]|1[0-5])$", r"^Y\d+\.([0-9]|1[0-5])$")}
RAILS = ("L1", "N", "PE", "24V", "0V")
DIGITAL = re.compile(r"^[A-Z]\d+\.\d+$")


def _patterns(style):
    pi, po = STYLES.get(style, (r"^$", r"^$"))
    return re.compile(pi), re.compile(po)


RAIL_TOP = 320          # qet expand's CPU page: the box is centred above this (supply rails from y=640, routes 600)


def derive(s, height=None):
    """The profile dict of spec s (validate() says whether it is usable). height: the element's height; it gives
    cpu_y, where qet expand puts the element's hotspot on the CPU page (centred in the space above the rails)."""
    sec = s.profile or {}
    style = str(sec.get("address_style", ""))
    pin, pout = _patterns(style)
    pins = [p for b in s.blocks for p in b.pins]
    commons = {}
    for b in s.blocks:
        if not any(pout.match(p.address) for p in b.pins):
            continue
        group = None
        for p in b.pins:
            if not p.address:
                group = commons.setdefault(p.name, {"rail": "24V", "outputs": []})
            elif pout.match(p.address) and group is not None:
                group["outputs"].append(p.address)
    prof = {"src": "qetlib", "symbols": [s.key], "brand": s.brand, "address_style": style,
            "inputs": [p.address for p in pins if pin.match(p.address)],
            "outputs": [p.address for p in pins if pout.match(p.address)],
            "supply": dict(sec.get("supply") or {}), "input_commons": dict(sec.get("input_commons") or {}),
            "output_commons": commons, "ethernet": sec.get("ethernet"), "rs485": sec.get("rs485"),
            "modules": False}
    if height:
        prof["cpu_y"] = max(40, int(RAIL_TOP - int(height) / 2) // 10 * 10)
    return prof


def validate(s, prof):
    """Problems that make the profile unusable: [] when clean."""
    if not s.profile:
        return ["no profile section"]
    out = []
    style = prof["address_style"]
    if style not in STYLES:
        out.append("address_style %r is not one of %s" % (style, ", ".join(STYLES)))
    names = set(s.pin_names())
    for what, mapping in (("supply", prof["supply"]), ("input_commons", prof["input_commons"])):
        for a, b in mapping.items():
            rail, term = (a, b) if what == "supply" else (b, a)
            if str(term) not in names:
                out.append("profile %s: terminal %s is not a pin of the element" % (what, term))
            if str(rail) not in RAILS:
                out.append("profile %s: rail %s is not one of %s" % (what, rail, ", ".join(RAILS)))
    if prof["ethernet"] is not None and str(prof["ethernet"]) not in names:
        out.append("profile ethernet: terminal %s is not a pin of the element" % prof["ethernet"])
    pin, pout = _patterns(style)
    grouped = {a for g in prof["output_commons"].values() for a in g["outputs"]}
    for b in s.blocks:
        for p in b.pins:
            if not p.address:
                continue
            if DIGITAL.match(p.address) and not (pin.match(p.address) or pout.match(p.address)):
                out.append("address %s (pin %s) does not fit address_style %s" % (p.address, p.name, style))
            elif pout.match(p.address) and p.address not in grouped:
                out.append("%s has no common before it in block %s" % (p.address, b.id))
    return out


def path(catalogue_path, key):
    return os.path.join(os.path.dirname(os.path.abspath(catalogue_path)), "plc_profiles", key + ".yaml")


def foreign(p):
    """True when p exists and QET_Library did not write it."""
    if not os.path.exists(p):
        return False
    with open(p, encoding="utf-8", errors="replace") as f:
        return MARK not in f.read().splitlines()


def write(p, prof, spec_rel):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    text = ("# Written by QET_Library from %s. Do not edit: edit the spec.\n" % spec_rel.replace("\\", "/")
            + yaml.safe_dump(prof, sort_keys=False, allow_unicode=True, default_flow_style=None))
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return p
