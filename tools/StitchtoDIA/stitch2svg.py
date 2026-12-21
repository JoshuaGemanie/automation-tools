#!/usr/bin/env python3
"""stitch2svg - turn Google Stitch screens into vector SVG pictures for Delta DIAScreen (DOP-300).

  python stitch2svg.py <stitch .zip | folder | code.html> [-o svg_out] [--size 1024x600]

Each screen becomes one <name>.svg sized to the panel (the reference layer) plus, in <name>/elements/,
one SVG per button / lamp / indicator / icon / panel in every state, with elements.csv giving each
one's X/Y/W/H on the panel. Everything uses only SVG features DIAScreen's renderer draws correctly.
check/ holds browser references, Qt5 (DIAScreen-like) renders and side-by-side comparisons.
"""
import argparse
import io
import shutil
import sys
import tempfile
from pathlib import Path

import pymupdf  # noqa: F401  load before PyQt5 (see s2s/check.py)
from PIL import Image
from playwright.sync_api import sync_playwright

from s2s.check import chromium_svg_png, pct_diff, qt5_png, write_compare
from s2s.checklist import write_checklist
from s2s.elements import find_elements
from s2s.flatten import flatten_masks
from s2s.inputs import collect_screens, parse_wh
from s2s.pieces import export_element
from s2s.render import capture, open_screen
from s2s.report import write_elements_csv, write_elements_map, write_states_sheet, write_text_csv
from s2s.vectorise import audit, fix_mask_backdrops, pdf_to_svg


def _as_kind(s: str) -> tuple[str, str]:
    if "=" not in s:
        raise argparse.ArgumentTypeError("expected KIND=CSS, e.g. lamp=.status-dot")
    k, sel = s.split("=", 1)
    return k.strip(), sel.strip()


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("input", type=Path, help="Stitch download .zip, a folder of screens, or one .html")
    ap.add_argument("-o", "--out", type=Path, default=Path("svg_out"), help="output folder (default svg_out)")
    ap.add_argument("--size", type=parse_wh, default=(1024, 600), help="panel resolution (default 1024x600)")
    ap.add_argument("--design", type=parse_wh, help="lay out at this size, then scale to --size")
    ap.add_argument("--threshold", type=float, default=3.0, help="warn above this mismatch %% (default 3.0)")
    ap.add_argument("--scale", type=float, default=2, help="resolution of flattened glow images (default 2x)")
    ap.add_argument("--keep-intermediate", action="store_true", help="also write check/<name>.pdf and _raw.svg")
    ap.add_argument("--timeout", type=int, default=30, help="seconds to wait for CDNs (default 30)")
    g = ap.add_argument_group("individual elements")
    g.add_argument("--no-elements", action="store_true", help="only write the full-screen SVG")
    g.add_argument("--hover", action="store_true", help="also export the hover state of buttons/indicators")
    g.add_argument("--text", choices=["native", "bake"], default="native",
                   help="native: labels outside controls go to text.csv, not into panel pieces (default); bake: keep them drawn")
    g.add_argument("--include", action="append", default=[], metavar="CSS", help="CSS selector to export as a piece (repeatable)")
    g.add_argument("--exclude", action="append", default=[], metavar="CSS", help="CSS selector never to export (repeatable)")
    g.add_argument("--as", dest="as_kind", action="append", default=[], type=_as_kind, metavar="KIND=CSS",
                   help="force a kind, e.g. --as lamp=.status-dot (repeatable)")
    return ap


def full_screen(browser, o, screen, a, check_dir: Path) -> tuple[str, Image.Image]:
    r = capture(o, a.size)
    raw = pdf_to_svg(r.pdf, a.size)
    svg, _ = fix_mask_backdrops(raw)
    svg, n_masks = flatten_masks(browser, svg, a.size, scale=a.scale)
    problems = audit(svg)

    out = a.out / f"{screen.name}.svg"
    out.write_text(svg, encoding="utf-8")
    ref = Image.open(io.BytesIO(r.png)).convert("RGB")
    ref.save(check_dir / f"{screen.name}_reference.png")
    if a.keep_intermediate:
        (check_dir / f"{screen.name}.pdf").write_bytes(r.pdf)
        (check_dir / f"{screen.name}_raw.svg").write_text(raw, encoding="utf-8")

    renders, parts = {}, []
    q = qt5_png(out, a.size)
    if q is not None:
        q.save(check_dir / f"{screen.name}_qt5.png")
        renders["qt5 (DIAScreen-like)"] = q
        parts.append(f"qt5 mismatch {pct_diff(ref, q):.2f}%")
    c = chromium_svg_png(browser, out, a.size)
    renders["chromium"] = c
    parts.append(f"chromium mismatch {pct_diff(ref, c):.2f}%")
    write_compare(check_dir / f"{screen.name}_compare.png", ref, renders)

    line = f"  {screen.name}: {n_masks} masks flattened, {out.stat().st_size / 1024:.0f} KB, " + ", ".join(parts)
    if problems:
        line += "  ! unsupported SVG features left: " + ", ".join(problems)
    worst = max(pct_diff(ref, img) for img in renders.values())
    if worst > a.threshold:
        line += f"  ! above {a.threshold}% - compare check/{screen.name}_compare.png"
    return line, ref


def states_for(el, hover: bool) -> list[str]:
    st = ["normal"]
    if el.kind == "button":
        st.append("pressed")
    if hover and el.kind in ("button", "indicator"):
        st.append("hover")
    return st


def elements(browser, o, screen, a, ref: Image.Image) -> str:
    sdir = a.out / screen.name
    edir, cdir = sdir / "elements", sdir / "check"
    edir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)
    els, texts = find_elements(o.page, o.dw, o.dh, o.scale, a.include, a.exclude, dict(a.as_kind), a.text)
    rows, n_pieces, n_generated, n_failed = [], 0, 0, 0
    try:
        for el in els:
            try:
                n_pieces, n_generated = _export_one(browser, o, el, a, edir, cdir, rows, n_pieces, n_generated)
            except Exception as e:  # one bad element must not lose the others' CSV rows
                n_failed += 1
                hx, hy, hw, hh = el.box
                rows.append(dict(id=el.id, kind=el.kind, tag=el.tag, html_id=el.html_id, text=el.text,
                                 x=hx, y=hy, w=hw, h=hh, hit_x=hx, hit_y=hy, hit_w=hw, hit_h=hh,
                                 problems=f"export failed: {e}"))
                print(f"    {el.id:4s} {el.kind:9s} ! export failed: {e}")
    finally:
        write_elements_csv(sdir / "elements.csv", rows)
        write_text_csv(sdir / "text.csv", texts)
        write_elements_map(cdir / "elements_map.png", ref, els)   # boxes are panel px; ref is panel size
        write_checklist(sdir / f"{screen.name}_checklist.xlsx", screen.name, els, rows, texts)
    return (f"  {screen.name}: {len(els)} elements, {n_pieces} pieces, {n_generated} generated pressed, "
            f"{len(texts)} text runs" + (f", {n_failed} FAILED" if n_failed else "") + f" -> {sdir}")


def _export_one(browser, o, el, a, edir, cdir, rows, n_pieces, n_generated):
    if True:
        st = states_for(el, a.hover)
        pieces = export_element(browser, o.page, el, st, o.dw, o.dh, a.size, a.text)
        base = f"{el.id}{'_' + el.html_id if el.html_id else ''}_{el.kind}"
        files, pngs, worst, problems = [], {}, 0.0, []
        for name, pc in pieces.items():
            fn = base + ("" if name == "normal" else f"_{name}") + ".svg"
            (edir / fn).write_text(pc.svg, encoding="utf-8")
            files.append(fn)
            n_pieces += 1
            problems += [f"{name}: {p}" for p in pc.problems]
            size = (pc.box[2], pc.box[3])
            cimg = chromium_svg_png(browser, edir / fn, size)
            q = qt5_png(edir / fn, size)
            if q is not None:
                worst = max(worst, pct_diff(cimg, q))
                pngs[name] = q
            else:
                pngs[name] = cimg
        write_states_sheet(cdir / f"{el.id}_states.png", pngs)
        gen = pieces.get("pressed").generated if "pressed" in pieces else None
        n_generated += bool(gen)
        x, y, w, h = next(iter(pieces.values())).box          # picture box: includes glows/shadows
        hx, hy, hw, hh = el.box                                # touch box: the control's own layout box
        rows.append(dict(id=el.id, kind=el.kind, tag=el.tag, html_id=el.html_id, text=el.text, x=x, y=y, w=w, h=h,
                         hit_x=hx, hit_y=hy, hit_w=hw, hit_h=hh,
                         states="|".join(pieces), files="|".join(files),
                         generated_pressed="" if gen is None else ("yes" if gen else "no"),
                         qt5_mismatch=f"{worst:.2f}", problems="; ".join(problems)))
        flag = "  ! " + "; ".join(problems) if problems else ("  (generated pressed)" if gen else "")
        if worst > a.threshold:
            flag += f"  ! qt5 differs {worst:.1f}%"
        print(f"    {el.id:4s} {el.kind:9s} {(el.html_id or el.text)[:28]:28s} {' '.join(pieces):15s} ({x},{y} {w}x{h}){flag}")
        return n_pieces, n_generated


def convert_one(browser, screen, a, check_dir: Path) -> list[str]:
    lines = []
    with open_screen(browser, screen, a.size, a.design, a.timeout) as o:
        for w in o.warnings:
            print(f"  ! {w}")
        line, ref = full_screen(browser, o, screen, a, check_dir)
        lines.append(line)
        print(line)
        if not a.no_elements:
            lines.append(elements(browser, o, screen, a, ref))
    return lines


def _configure_stdout() -> None:
    """Windows consoles are often cp1252: never let a 'Δ' in a label kill a run."""
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass


def main(argv: list[str] | None = None) -> int:
    _configure_stdout()
    a = build_parser().parse_args(argv)
    if not a.input.exists():
        print(f"Not found: {a.input}")
        return 1
    check_dir = a.out / "check"
    check_dir.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="stitch2svg_"))
    failed = 0
    try:
        screens = collect_screens(a.input, work)
        print(f"{len(screens)} screen(s) -> {a.out}  at {a.size[0]}x{a.size[1]}")
        if not _qt_available():
            print("  ! PyQt5 not installed - skipping the DIAScreen-like Qt5 check (pip install pyqt5)")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                for s in screens:
                    try:
                        lines = convert_one(browser, s, a, check_dir)
                        if len(lines) > 1:
                            print(lines[-1])
                    except Exception as e:  # one broken screen must not stop the rest
                        failed += 1
                        print(f"  X {s.name}: failed - {e}")
            finally:
                browser.close()
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("DIAScreen: Picture Bank -> import the .svg files. Place <name>.svg as a Picture at 0,0 sized "
          f"{a.size[0]}x{a.size[1]}; place each element at the X/Y/W/H in <name>/elements.csv "
          "(Button: state 0 = normal file, state 1 = _pressed file).")
    return 1 if failed else 0


def _qt_available() -> bool:
    from s2s import check
    return bool(check._load_qt())


if __name__ == "__main__":
    sys.exit(main())
