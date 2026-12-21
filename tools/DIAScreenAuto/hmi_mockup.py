"""Mock-up of an HMI page with a new control, without touching the page or the .dpa.

    python hmi_mockup.py --page <folder with code.html> --block <block.html> --before "<text>" --out <name.png>

Copies <page>/code.html, puts the HTML in --block in front of the first match of --before (the text must
occur exactly once), and renders it at 1024x600 with headless Edge. Pictures and logos still load from the
page's folder (a <base href> is added). Writes <out>.html next to <out>.png. Nothing else is changed.
"""
import argparse, pathlib, subprocess, sys, time

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

ap = argparse.ArgumentParser()
ap.add_argument("--page", required=True)
ap.add_argument("--block", required=True)
ap.add_argument("--before", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

page = pathlib.Path(a.page).resolve()
src = (page / "code.html").read_text(encoding="utf-8")
n = src.count(a.before)
if n != 1:
    sys.exit(f"--before text found {n} times in {page / 'code.html'}; it must occur exactly once")
block = pathlib.Path(a.block).read_text(encoding="utf-8")
src = src.replace("<head>", f'<head><base href="{page.as_uri()}/">', 1).replace(a.before, block + a.before, 1)

png = pathlib.Path(a.out).resolve()
html = png.with_suffix(".html")
html.write_text(src, encoding="utf-8")
png.unlink(missing_ok=True)
subprocess.run([EDGE, "--headless", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=4000",
                "--window-size=1024,600", f"--screenshot={png}", html.as_uri()],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(20):
    if png.exists():
        break
    time.sleep(0.5)
print(f"ok: {png}" if png.exists() else "FAILED: no screenshot written")
