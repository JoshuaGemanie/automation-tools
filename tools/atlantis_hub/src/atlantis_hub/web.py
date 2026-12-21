"""Read-only page of the signal list: python -m atlantis_hub.web --project <DIADesigner folder> [--folder <CSVs>]
[--hmi <.dpa>] [--qet <io.csv>] [--port 8765]. Binds 127.0.0.1 only; there is no route that writes anything."""
from __future__ import annotations

import argparse
import json
import sys
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import signals, sources

STATIC = Path(__file__).parent / "static"


class Hub:
    """Holds the built signal list; rebuilt on ?reload=1."""

    def __init__(self, args):
        self.args = args
        self.lock = threading.Lock()
        self.sl = None
        self.error = None
        self.reload()

    def reload(self):
        a = self.args
        with self.lock:
            try:
                self.sl = signals.build(project=a.project, folder=a.folder, hmi=a.hmi, qet=a.qet)
                self.error = None
            except Exception as e:  # shown on the page instead of a dead server
                self.sl, self.error = None, f"{type(e).__name__}: {e}"

    def signals_json(self) -> dict:
        with self.lock:
            if self.sl is None:
                return {"rows": [], "hmi_orphans": [], "sources": [], "notes": [self.error or "no data"],
                        "problem_codes": list(signals.PROBLEMS)}
            return signals.to_dict(self.sl)

    def live_json(self) -> dict:
        with self.lock:
            items = signals.live_items(self.sl) if self.sl else []
        try:
            values = sources.read_live([(a, None) for _, a in items],
                                       port=getattr(self.args, "sim_port", sources.SIM_PORT)) if items else {}
        except Exception:
            values = None
        now = datetime.now().isoformat(timespec="seconds")
        if values is None:
            return {"ok": False, "values": {}, "read_at": now}
        return {"ok": True, "values": {tag: values.get(a) for tag, a in items}, "read_at": now}


def _handler(hub: Hub):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body: bytes, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj):
            self._send(200, json.dumps(obj, default=str).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ("/", "/index.html"):
                self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif u.path == "/api/signals":
                if parse_qs(u.query).get("reload"):
                    hub.reload()
                self._json(hub.signals_json())
            elif u.path == "/api/live":
                self._json(hub.live_json())
            else:
                self._send(404, b"not found", "text/plain")

        def _refuse(self):
            self._send(405, b"this page is read only", "text/plain")

        do_POST = do_PUT = do_DELETE = do_PATCH = _refuse

    return H


def make_server(args, port: int = 8765) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer(("127.0.0.1", port), _handler(Hub(args)))
    srv.daemon_threads = True
    return srv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", help="DIADesigner project folder, .diade or DiaTag xml")
    ap.add_argument("--folder", help="import CSV folder")
    ap.add_argument("--hmi", help="DIAScreen .dpa")
    ap.add_argument("--qet", help="I/O list CSV from the drawings")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--open", action="store_true", help="open the page in the browser")
    a = ap.parse_args(argv)
    a.sim_port = sources.SIM_PORT
    if not any((a.project, a.folder, a.hmi, a.qet)):
        ap.error("give at least one of --project, --folder, --hmi, --qet")
    srv = make_server(a, a.port)
    url = f"http://127.0.0.1:{a.port}/"
    print(f"Signal list on {url} (read only). Ctrl+C to stop.")
    if a.open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
