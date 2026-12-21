"""Render HMI mock-up pages to screen.png, several at once, plus one overview sheet to approve them together.

    python render.py sample_home_v4 sample_manual_v3                     # every code.html under these
    python render.py sample_manual_v3 --sheet sample_manual_v3/overview.png
    python render.py sample_manual_v3/4station/code.html                  # one page

Each page is rendered by headless Edge at 1024 x 600 (Chrome isn't installed) into a temp folder, because Edge
can't write inside StitchHMIdesign, then copied to screen.png next to its code.html. If screen.png is open in
an image viewer (locked), the render goes to screen_new.png instead and the run says so. Only files named
code.html are pages (backups like code_before_v4.html are skipped).
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
SIZE = (1024, 600)
THUMB = (512, 300)
GAP, LABEL = 12, 24


def find_pages(paths):
    """The code.html pages in these folders (searched below them) or files, sorted per folder."""
    out = []
    for p in map(Path, paths):
        if p.is_file() and p.name == "code.html":
            out.append(p)
        elif p.is_dir():
            out.extend(sorted(p.rglob("code.html")))
    if not out:
        raise SystemExit(f"nothing to render: no code.html in {', '.join(map(str, paths))}")
    return list(dict.fromkeys(out))


def edge_command(html, png, profile):
    return [str(EDGE), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={SIZE[0]},{SIZE[1]}",
            "--virtual-time-budget=8000", f"--user-data-dir={profile}", f"--screenshot={png}",
            Path(html).resolve().as_uri()]


def place(src, folder, copy=shutil.copyfile):
    """Copy the render to folder/screen.png; to screen_new.png if screen.png is locked. Returns where it went."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("screen.png", "screen_new.png"):
        try:
            copy(src, folder / name)
            return folder / name
        except PermissionError:
            continue
    raise SystemExit(f"{folder}: screen.png and screen_new.png are both locked (close the image viewer)")


def render_one(html, tmp):
    html = Path(html)
    png = Path(tmp) / f"{abs(hash(str(html)))}.png"
    profile = Path(tmp) / f"profile_{png.stem}"
    r = subprocess.run(edge_command(html, png, profile), capture_output=True, text=True, timeout=120)
    if not png.exists():
        return html, None, (r.stderr or r.stdout or "no image").strip().splitlines()[-1:]
    return html, place(png, html.parent), []


def sheet(shots, out, cols=3):
    """One image with every page (label above each), to approve them in one go."""
    from PIL import Image, ImageDraw
    rows = (len(shots) + cols - 1) // cols
    w = cols * THUMB[0] + (cols + 1) * GAP
    h = rows * (THUMB[1] + LABEL) + (rows + 1) * GAP
    img = Image.new("RGB", (w, h), "#F4F5F7")
    d = ImageDraw.Draw(img)
    for i, (label, path) in enumerate(shots):
        r, c = divmod(i, cols)
        x = GAP + c * (THUMB[0] + GAP)
        y = GAP + r * (THUMB[1] + LABEL + GAP)
        d.text((x, y + 4), label, fill="#191C1E")
        with Image.open(path) as s:
            img.paste(s.convert("RGB").resize(THUMB), (x, y + LABEL))
    img.save(out)
    return Path(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="+", type=Path, help="page folders (searched below) or code.html files")
    ap.add_argument("--sheet", type=Path, help="also write one overview image of all pages here")
    ap.add_argument("--jobs", type=int, default=4, help="pages rendered at the same time (default 4)")
    a = ap.parse_args()
    if not EDGE.exists():
        sys.exit(f"Edge not found at {EDGE}")
    pages = find_pages(a.paths)
    tmp = tempfile.mkdtemp(prefix="hmi_render_")
    shots, bad = [], 0
    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
        for html, out, err in pool.map(lambda p: render_one(p, tmp), pages):
            name = html.parent.relative_to(Path.cwd()) if html.parent.is_relative_to(Path.cwd()) else html.parent
            if out is None:
                bad += 1
                print(f"  ! {name}: not rendered ({' '.join(err)})")
                continue
            shots.append((str(name), out))
            print(f"  {name} -> {out.name}" + ("   (screen.png is open: close it, then rename)"
                                                 if out.name == "screen_new.png" else ""))
    shutil.rmtree(tmp, ignore_errors=True)
    if a.sheet and shots:
        print(f"Overview: {sheet(shots, a.sheet)}")
    print(f"{len(shots)} rendered" + (f", {bad} failed" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
