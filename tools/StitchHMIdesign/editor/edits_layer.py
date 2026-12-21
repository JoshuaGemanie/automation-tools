"""The screen editor's edits: edits.json next to a page's code.html, and the <script> layer that puts them on it.

    python edits_layer.py apply PAGE_FOLDER...    put edits.json back into code.html (e.g. after gen.py rewrote it)
    python edits_layer.py strip PAGE_FOLDER...    take the layer out of code.html (edits.json is kept)

The layer sits just before </body>, between two comments, so it can be replaced or removed without touching the
rest of the page. Pages written by a gen.py lose it when regenerated: run "apply" (or open the page in the editor
and Save) to put it back.
"""
import json
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent                                     # StitchHMIdesign
START, END = "<!-- screen-editor:start -->", "<!-- screen-editor:end -->"
LAYER_RE = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.S)
SKIP_DIRS = ("build", "svg_out", "_snap", "generated", "editor", "__pycache__", "check")


def empty():
    return {"version": 1, "items": []}


def load(folder):
    f = pathlib.Path(folder) / "edits.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else empty()


def strip(html):
    """The page without the edit layer."""
    return LAYER_RE.sub("", html, count=1) if START in html else html


def layer(edits):
    js = (HERE / "apply_edits.js").read_text(encoding="utf-8")
    data = json.dumps(edits, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'{START}\n<script id="screen-edits">\n{js}\napplyScreenEdits(document, {data});\n</script>\n{END}\n'


def inject(html, edits):
    """The page with this edit layer (none if there are no edits), replacing any older layer."""
    html = strip(html)
    if not edits.get("items"):
        return html
    i = html.lower().rfind("</body>")
    return html[:i] + layer(edits) + html[i:] if i >= 0 else html + "\n" + layer(edits)


def has_layer(html, edits):
    return strip(html) == html if not edits.get("items") else inject(html, edits) == html


def save(folder, edits):
    """Write edits.json and the layer into code.html. The first time, the page is kept as code_before_editor.html."""
    folder = pathlib.Path(folder)
    page = folder / "code.html"
    html = page.read_text(encoding="utf-8")
    keep = folder / "code_before_editor.html"
    if not keep.exists():
        shutil.copyfile(page, keep)
    (folder / "edits.json").write_text(json.dumps(edits, indent=1, ensure_ascii=False), encoding="utf-8")
    new = inject(html, edits)
    if new != html:
        page.write_text(new, encoding="utf-8")


def pages(root=ROOT):
    """Every page folder (one with a code.html) under root, as paths relative to it; build output skipped."""
    out = []
    for f in root.rglob("code.html"):
        rel = f.parent.relative_to(root)
        if any(p.startswith(SKIP_DIRS) for p in rel.parts):
            continue
        out.append(rel.as_posix())
    return sorted(out, key=lambda p: (not p.startswith("bagmaker_test_v1/"), not p.startswith("sample_"), p))


def main(argv):
    if len(argv) < 2 or argv[0] not in ("apply", "strip"):
        raise SystemExit(__doc__)
    for folder in map(pathlib.Path, argv[1:]):
        page = folder / "code.html"
        html = page.read_text(encoding="utf-8")
        new = inject(html, load(folder)) if argv[0] == "apply" else strip(html)
        if new != html:
            page.write_text(new, encoding="utf-8")
        print(f"{page}: {'changed' if new != html else 'already up to date'}")


if __name__ == "__main__":
    main(sys.argv[1:])
