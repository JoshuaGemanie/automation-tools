"""CSV files and check images for exported elements."""
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .elements import Element, TextRun

ELEMENT_COLS = ["id", "kind", "tag", "html_id", "text", "x", "y", "w", "h", "hit_x", "hit_y", "hit_w", "hit_h",
                "states", "files", "generated_pressed", "qt5_mismatch", "problems"]
TEXT_COLS = ["text", "font_family", "font_px", "font_weight", "color", "align", "x", "y", "w", "h"]
KIND_COLOURS = {"button": (37, 99, 235), "slider": (14, 165, 233), "lamp": (22, 163, 74), "indicator": (234, 88, 12),
                "icon": (168, 85, 247), "panel": (120, 120, 120)}


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def write_elements_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=ELEMENT_COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def write_text_csv(path: Path, texts: list[TextRun]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=TEXT_COLS)
        w.writeheader()
        for t in texts:
            x, y, bw, bh = t.box
            w.writerow(dict(text=t.text, font_family=t.font_family, font_px=t.font_px, font_weight=t.font_weight,
                            color=t.color, align=t.align, x=x, y=y, w=bw, h=bh))


def write_elements_map(path: Path, ref: Image.Image, elements: list[Element]) -> None:
    base = ref.convert("RGBA")
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = _font(11)
    for el in sorted(elements, key=lambda e: e.kind != "panel"):      # panels first so controls draw on top
        x, y, w, h = el.box
        c = KIND_COLOURS.get(el.kind, (0, 0, 0))
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=c + (40,), outline=c + (255,), width=2)
        tw = d.textlength(el.id, font=f)
        d.rectangle((x, y, x + tw + 6, y + 14), fill=c + (235,))
        d.text((x + 3, y + 1), el.id, fill=(255, 255, 255, 255), font=f)
    Image.alpha_composite(base, ov).convert("RGB").save(path)


def write_states_sheet(path: Path, pngs: dict[str, Image.Image]) -> None:
    """Side-by-side states on a neutral grey, each labelled."""
    items = list(pngs.items())
    w = max(img.size[0] for _, img in items)
    h = max(img.size[1] for _, img in items)
    pad = 8
    sheet = Image.new("RGB", (len(items) * (w + pad) + pad, h + 24 + pad), (128, 128, 128))
    d = ImageDraw.Draw(sheet)
    f = _font(11)
    for i, (name, img) in enumerate(items):
        x = pad + i * (w + pad)
        d.text((x, 4), name, fill=(255, 255, 255), font=f)
        sheet.paste(img.convert("RGBA"), (x, 20), img.convert("RGBA"))
    sheet.save(path)
