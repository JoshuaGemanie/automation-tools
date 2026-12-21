"""Find the Stitch screens in a .zip export, a folder, or a single .html file."""
import argparse
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

GENERIC_STEMS = {"code", "index", "screen"}


@dataclass
class Screen:
    name: str
    html: Path


def parse_wh(s: str) -> tuple[int, int]:
    m = re.fullmatch(r"\s*(\d+)\s*[xX*]\s*(\d+)\s*", s or "")
    if not m:
        raise argparse.ArgumentTypeError(f"expected WIDTHxHEIGHT, got {s!r}")
    return int(m.group(1)), int(m.group(2))


def _clean(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")[:64] or "screen"


def collect_screens(src: Path, work: Path) -> list[Screen]:
    src = Path(src)
    root, root_name = src, src.stem
    if src.is_file() and src.suffix.lower() == ".zip":
        root = Path(work) / "src"
        root.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(src) as z:
            z.extractall(root)          # zipfile strips absolute and ../ member paths
    if root.is_file():
        files = [root]
        root = root.parent
    else:
        files = sorted(p for p in root.rglob("*.htm*")
                       if p.is_file() and "__MACOSX" not in p.parts)
        if src.is_dir():
            root_name = src.name
    if not files:
        sys.exit(f"No .html files found in {src}")

    screens, used = [], set()          # lower-case: NTFS treats Pump and pump as one file
    for f in files:
        if f.stem.lower() in GENERIC_STEMS:
            base = root_name if f.parent == root else f.parent.name
        else:
            base = f.stem
        name, n = _clean(base), 1
        candidate = name
        while candidate.lower() in used:
            n += 1
            candidate = f"{name}_{n}"
        used.add(candidate.lower())
        screens.append(Screen(candidate, f))
    return screens
