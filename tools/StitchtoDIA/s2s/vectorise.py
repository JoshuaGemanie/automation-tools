"""PDF -> SVG (outlined text), PyMuPDF mask-backdrop repair, and a DIAScreen-safety audit."""
import re

import pymupdf

# PyMuPDF writes each soft mask's backdrop as white (fully visible). The PDF's backdrop is black,
# so the masked shape leaks out as a faint box. Only the first child of a mask-contents group.
_BACKDROP = re.compile(
    r'(<g id="mask_\d+_contents">\s*<rect x="0" y="0" width="100%" height="100%" fill=")white("/>)')

# feature -> regex; anything here is drawn wrong (or not at all) by DIAScreen's Qt5 SVG renderer
FORBIDDEN = {
    "<style": r"<style\b",
    "rgba(": r"rgba\(",
    "filter": r"\sfilter=\"|<filter\b",
    "mask": r"\smask=\"|<mask\b",
    "<text": r"<text\b",
}


def pdf_to_svg(pdf: bytes, size: tuple[int, int]) -> str:
    page = pymupdf.open(stream=pdf, filetype="pdf")[0]
    svg = page.get_svg_image(text_as_path=True)
    start = svg.index("<svg")
    end = svg.index(">", start)
    head = svg[start:end]
    head = re.sub(r'\swidth="[^"]*"', f' width="{size[0]}"', head, count=1)
    head = re.sub(r'\sheight="[^"]*"', f' height="{size[1]}"', head, count=1)
    return svg[:start] + head + svg[end:]


def fix_mask_backdrops(svg: str) -> tuple[str, int]:
    return _BACKDROP.subn(r"\1black\2", svg)


def audit(svg: str) -> list[str]:
    out = []
    for name, rx in FORBIDDEN.items():
        n = len(re.findall(rx, svg))
        if n:
            out.append(f"{n}x {name}")
    return out
