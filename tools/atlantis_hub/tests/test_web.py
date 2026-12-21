import json
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest
from helpers import make_dia_project, node

from atlantis_hub.web import make_server


@pytest.fixture
def server(tmp_path):
    prj = make_dia_project(tmp_path, {"T": [node("hmi_xA", "BOOL", "M220"), node("hmi_wB", "WORD", "D4")]})
    args = SimpleNamespace(project=str(prj), folder=None, hmi=None, qet=None, sim_port=1)
    srv = make_server(args, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", srv
    srv.shutdown()
    srv.server_close()


def get(url):
    with urllib.request.urlopen(url, timeout=5) as r:
        return r.status, r.headers.get("Content-Type"), r.read()


def test_index_served(server):
    base, _ = server
    status, ctype, body = get(base + "/")
    assert status == 200 and ctype.startswith("text/html") and b"<table" in body


def test_signals_json(server):
    base, _ = server
    _, ctype, body = get(base + "/api/signals")
    d = json.loads(body)
    assert ctype.startswith("application/json")
    assert len(d["rows"]) == 2 and "notes" in d and d["sources"][0]["name"] == "project"


def test_signals_reload(server):
    base, _ = server
    assert len(json.loads(get(base + "/api/signals?reload=1")[2])["rows"]) == 2


def test_live_sim_down(server):
    base, _ = server
    status, _, body = get(base + "/api/live")
    d = json.loads(body)
    assert status == 200 and d["ok"] is False and d["values"] == {}


def test_unknown_path_404(server):
    base, _ = server
    with pytest.raises(urllib.error.HTTPError) as e:
        get(base + "/nope")
    assert e.value.code == 404


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
def test_writes_refused(server, method):
    base, _ = server
    req = urllib.request.Request(base + "/api/signals", data=b"{}", method=method)
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req, timeout=5)
    assert e.value.code == 405


def test_binds_localhost_only(server):
    _, srv = server
    assert srv.server_address[0] == "127.0.0.1"
