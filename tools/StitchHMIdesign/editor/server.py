"""Screen editor: move markers, change text and border rectangles on the HMI pages, then generate new images.

    python server.py            -> opens http://127.0.0.1:8765 in the browser (Ctrl+C here to stop)
    python server.py --no-open

Local only (127.0.0.1). Serves the StitchHMIdesign pages, saves edits (edits_layer.py) and runs generate.py.
"""
import json
import pathlib
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import edits_layer  # noqa: E402

PORT = 8765
SETTINGS = HERE / "settings.json"
DEFAULTS = {"dpa_in": r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\projects\HMI_dpa_work\NewHMI2_home_v5.dpa",
            "dpa_out": r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\projects\HMI_dpa_work\NewHMI2_edited.dpa"}
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".png": "image/png",
         ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml", ".css": "text/css",
         ".json": "application/json", ".csv": "text/plain; charset=utf-8", ".txt": "text/plain; charset=utf-8",
         ".webp": "image/webp", ".gif": "image/gif"}
JOB = {"running": False, "log": "", "page": None, "ok": None}
LOCK = threading.Lock()


def settings():
    s = dict(DEFAULTS)
    if SETTINGS.exists():
        s.update(json.loads(SETTINGS.read_text(encoding="utf-8")))
    return s


def page_dir(rel):
    d = (ROOT / rel).resolve()
    if ROOT not in d.parents or not (d / "code.html").exists():
        raise ValueError(f"not a page: {rel}")
    return d


def run_job(rel, use_dpa):
    s = settings()
    cmd = [sys.executable, "-u", str(HERE / "generate.py"), str(page_dir(rel))]
    if use_dpa:
        cmd += ["--dpa-in", s["dpa_in"], "--dpa-out", s["dpa_out"]]
    JOB.update(running=True, log="", page=rel, ok=None)
    try:
        p = subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace")
        for line in p.stdout:
            JOB["log"] += line
        JOB["ok"] = p.wait() == 0
    except Exception as e:  # noqa: BLE001 - shown in the editor's log
        JOB["log"] += f"\n{e}\n"
        JOB["ok"] = False
    finally:
        JOB["running"] = False


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, ctype="application/json", code=200):
        if not isinstance(body, bytes):
            body = (json.dumps(body) if ctype == "application/json" else body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def fail(self, msg, code=400):
        self.send({"error": str(msg)}, code=code)

    def body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path in ("/", "/index.html"):
                return self.send((HERE / "editor.html").read_bytes(), TYPES[".html"])
            if u.path == "/apply_edits.js":
                return self.send((HERE / "apply_edits.js").read_bytes(), TYPES[".js"])
            if u.path == "/api/pages":
                return self.send([{"path": p, "edited": bool(edits_layer.load(ROOT / p)["items"])}
                                  for p in edits_layer.pages()])
            if u.path == "/api/page":
                d = page_dir(q["p"])
                import generate
                ed = edits_layer.load(d)
                html = (d / "code.html").read_text(encoding="utf-8")
                gen = d / "generated"
                return self.send({"edits": ed, "layer_ok": edits_layer.has_layer(html, ed),
                                  "screen": generate.screen_of(d)[1],
                                  "generated": sorted(f.name for f in gen.iterdir()) if gen.exists() else []})
            if u.path == "/api/job":
                return self.send(JOB)
            if u.path == "/api/settings":
                return self.send(settings())
            if u.path.startswith("/page/"):
                f = (ROOT / unquote(u.path[len("/page/"):])).resolve()
                if ROOT not in f.parents or not f.is_file():
                    return self.fail("not found", 404)
                if f.name == "code.html" and q.get("clean"):
                    return self.send(edits_layer.strip(f.read_text(encoding="utf-8")), TYPES[".html"])
                return self.send(f.read_bytes(), TYPES.get(f.suffix.lower(), "application/octet-stream"))
            return self.fail("not found", 404)
        except Exception as e:  # noqa: BLE001
            return self.fail(e)

    def do_POST(self):
        u = urlparse(self.path)
        try:
            b = self.body()
            if u.path == "/api/save":
                edits_layer.save(page_dir(b["p"]), b["edits"])
                return self.send({"ok": True})
            if u.path == "/api/settings":
                s = settings()
                s.update({k: b[k] for k in DEFAULTS if k in b})
                SETTINGS.write_text(json.dumps(s, indent=1), encoding="utf-8")
                return self.send(s)
            if u.path == "/api/generate":
                with LOCK:
                    if JOB["running"]:
                        return self.fail("a Generate is still running")
                    page_dir(b["p"])
                    JOB["running"] = True
                threading.Thread(target=run_job, args=(b["p"], bool(b.get("dpa"))), daemon=True).start()
                return self.send({"ok": True})
            return self.fail("not found", 404)
        except Exception as e:  # noqa: BLE001
            return self.fail(e)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"Screen editor on {url}  (Ctrl+C to stop)")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
