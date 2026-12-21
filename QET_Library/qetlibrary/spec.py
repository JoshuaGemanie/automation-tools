"""Load and validate a PLC element spec (YAML).

A spec describes one PLC CPU: identity (brand, model, order number), the element key, names in three
languages, and the terminal blocks in the order printed on the unit. Every problem is a SpecError that names
the file and the field, never a traceback.
"""
import re
from dataclasses import dataclass, field

import yaml

EDGES = ("n", "s", "w", "e")
CATEGORIES = ("plc", "io", "drive")   # plc: 10_qet_auto/30_plc; io: I/O cards, boards, cables in 10_qet_auto/40_io;
                                      # drive: 10_qet_auto/40_drives
LAYOUTS = ("box", "mil_card")       # box: draw.build; mil_card: connectors side by side (mil_card.build)
REQUIRED = ("brand", "model", "order_no", "key", "names", "description", "supply", "source", "blocks")
KEY_RE = re.compile(r"^[a-z0-9_]+$")


class SpecError(ValueError):
    pass


@dataclass
class Pin:
    name: str
    label: str = ""
    address: str = ""

    def __post_init__(self):
        if not self.label:
            self.label = self.name


@dataclass
class Block:
    id: str
    edge: str
    pins: list
    title: str = ""        # optional heading drawn above the block (MIL cards: "CN1  X1 / X0")


@dataclass
class Spec:
    brand: str
    model: str
    order_no: str
    key: str
    names: dict
    description: str
    supply: str
    source: str
    blocks: list
    unverified: bool = False
    profile: dict = field(default_factory=dict)
    category: str = "plc"
    layout: str = "box"
    catalogue: dict = field(default_factory=dict)   # catalogue row overrides: letter_code, default_function, device, bridges

    def pin_names(self):
        return [p.name for b in self.blocks for p in b.pins]

    def brand_folder(self):
        return brand_folder(self.brand)


def brand_folder(brand):
    """Folder name for a brand: lower case, runs of non-alphanumerics -> '_'."""
    return re.sub(r"[^a-z0-9]+", "_", str(brand).lower()).strip("_")


def _text(v):
    return "" if v is None else str(v)


def load(path):
    def fail(msg):
        raise SpecError("%s: %s" % (path, msg))

    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        fail("YAML syntax error: %s" % str(e).replace("\n", " "))
    if not isinstance(data, dict):
        fail("the file must be a YAML mapping of fields")
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        fail("missing field(s): %s" % ", ".join(missing))
    key = _text(data["key"])
    if not KEY_RE.match(key):
        fail("key %r must be lower-case letters, digits and _ only" % key)
    brand = _text(data["brand"])
    if not brand_folder(brand):
        fail("brand %r has no letters or digits to make a folder name from" % brand)
    names = data["names"]
    if not isinstance(names, dict):
        fail("names must be a mapping like {en: ..., fr: ..., de: ...}")
    raw_blocks = data["blocks"]
    if not isinstance(raw_blocks, list) or not raw_blocks:
        fail("blocks must be a non-empty list")
    blocks, seen = [], set()
    for i, b in enumerate(raw_blocks):
        if not isinstance(b, dict):
            fail("block %d must be a mapping with id, edge and pins" % (i + 1))
        bid = _text(b.get("id", "")) or "block %d" % (i + 1)
        edge = _text(b.get("edge", ""))
        if edge not in EDGES:
            fail("block %s has unknown edge %r (use n, s, w or e)" % (bid, edge))
        raw_pins = b.get("pins")
        if not isinstance(raw_pins, list) or not raw_pins:
            fail("block %s needs a non-empty pins list" % bid)
        pins = []
        for p in raw_pins:
            if not isinstance(p, dict):
                fail("block %s: pin %r must be written as {name: ...}" % (bid, p))
            name = _text(p.get("name", "")).strip()
            if not name:
                fail("block %s has a pin without a name" % bid)
            if name in seen:
                fail("duplicate pin name %s (give the second one another name and a label)" % name)
            seen.add(name)
            pins.append(Pin(name=name, label=_text(p.get("label", "")), address=_text(p.get("address", ""))))
        blocks.append(Block(id=_text(b.get("id", "")), edge=edge, pins=pins, title=_text(b.get("title", ""))))
    prof = data.get("profile") or {}
    if not isinstance(prof, dict):
        fail("profile must be a mapping")
    category, layout = _text(data.get("category", "plc")), _text(data.get("layout", "box"))
    if category not in CATEGORIES:
        fail("category %r must be one of %s" % (category, ", ".join(CATEGORIES)))
    if layout not in LAYOUTS:
        fail("layout %r must be one of %s" % (layout, ", ".join(LAYOUTS)))
    cat = data.get("catalogue") or {}
    if not isinstance(cat, dict) or set(cat) - {"letter_code", "default_function", "device", "bridges"}:
        fail("catalogue may only give letter_code, default_function, device and bridges")
    return Spec(brand=brand, model=_text(data["model"]), order_no=_text(data["order_no"]), key=key,
                names={_text(k): _text(v) for k, v in names.items()}, description=_text(data["description"]),
                supply=_text(data["supply"]), source=_text(data["source"]), blocks=blocks,
                unverified=bool(data.get("unverified", False)), profile=prof, category=category, layout=layout,
                catalogue={_text(k): _text(v) for k, v in cat.items()})
