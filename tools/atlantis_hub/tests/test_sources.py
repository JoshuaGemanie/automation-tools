from helpers import DPA, FIXTURE_DPA, XML, needs_files

from atlantis_hub.sources import QetRow, read_hmi, read_live, read_project, read_qet_io


@needs_files
def test_read_project_real():
    tags, note = read_project(XML)
    assert len(tags) == 165
    assert {t.name: t.address for t in tags}["hmi_xCV01_Jog"] == "M220"


@needs_files
def test_read_hmi_real_has_one_name_ref():
    refs = read_hmi(DPA)
    named = [r for r in refs if r.by == "name"]
    assert [(r.key, r.ref) for r in named] == [("ReadVar", "hmi_xCV01_Jog")]
    assert all(r.link == "EtherLink2_1" and r.station == "1" for r in refs)


def test_read_hmi_fixture():
    refs = read_hmi(FIXTURE_DPA)
    assert refs and all(r.by == "address" for r in refs)
    r = refs[0]
    assert r.screen >= 1 and r.w > 0 and r.h > 0 and r.ref.upper() == r.ref


def test_read_qet_io_detects_columns(tmp_path):
    p = tmp_path / "io.csv"
    p.write_text("Address;Device;Function\nX0.13;B113;X-ray ready\n", encoding="utf-8")
    assert read_qet_io(p) == [QetRow("X0.13", "B113", "X-ray ready")]


def test_read_qet_io_comma(tmp_path):
    p = tmp_path / "io.csv"
    p.write_text("PLC address,Device tag,Description\ny0.3,K3,VSD1 run\n", encoding="utf-8")
    assert read_qet_io(p) == [QetRow("Y0.3", "K3", "VSD1 run")]


def test_read_live_no_sim():
    assert read_live([("M220", None)], port=1) is None


def test_read_live_silent_sim_returns_none():
    """A simulator that accepts the connection but never answers (hung) must not raise."""
    import socket
    import threading
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(5)
    conns = []
    def accept_quietly():
        try:
            while True:
                conns.append(srv.accept())
        except OSError:          # the socket closed at the end of the test
            pass
    threading.Thread(target=accept_quietly, daemon=True).start()
    try:
        assert read_live([("M220", None)], port=srv.getsockname()[1]) is None
    finally:
        srv.close()
