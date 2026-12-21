"""Tests for dpa_cli.py on a small real project (fixtures/elementlist.dpa: 2 screens, 22 elements on screen 1)."""
from pathlib import Path

import pytest

import dpa_cli
from dpa_cli import Project, key, main
from dpa_file import Dpa

FIX = Path(__file__).parent / "fixtures" / "elementlist.dpa"


def screen_blocks(path, sid):
    p = Project(Dpa.load(str(path)))
    s = p.screen(sid)
    return [p.d.text[a:b] for a, b in s["elements"]]


def test_parse_screens():
    p = Project(Dpa.load(str(FIX)))
    assert [(s["id"], s["name"], len(s["elements"])) for s in p.screens] == [(1, "Screen_1", 22), (2, "Screen_2", 0)]


def test_headers_sharing_a_crlf():
    """An empty [AuxKeyElement] right before [Screen] shares one CRLF; the next screen must still be found."""
    d = Dpa.load(str(FIX))
    t = d.text
    i = t.index("\r\n[Screen]\r\nVER=16\r\nID=2")
    d.text = t[:i] + "\r\n[AuxKeyElement]" + t[i:]
    assert [s["id"] for s in Project(d).screens] == [1, 2]


def test_list(capsys):
    assert main(["list", str(FIX), "--screen", "1"]) == 0
    out = capsys.readouterr().out
    assert "Screen 1  Screen_1  (22 elements)" in out
    assert "WriteVar=M207" in out


def test_replace_filters_and_keeps_input(tmp_path, capsys):
    out = tmp_path / "r.dpa"
    before = FIX.read_bytes()
    assert main(["replace", str(FIX), str(out), "M207=M299", "M203=M298", "--type", "1/3", "--at", "595,4"]) == 0
    assert FIX.read_bytes() == before
    blocks = screen_blocks(out, 1)
    writes = [key(b, "WriteVar") for b in blocks if key(b, "WriteVar")]
    assert "{EtherLink2_1}1@M299" in writes          # the filtered element changed
    assert "{EtherLink2_1}1@M203" in writes          # M203 is not at 595,4: unchanged
    assert "1 address changes" in capsys.readouterr().out


def test_replace_refuses_to_overwrite_input(tmp_path):
    f = tmp_path / "a.dpa"
    f.write_bytes(FIX.read_bytes())
    with pytest.raises(SystemExit):
        main(["replace", str(f), str(f), "M207=M208"])


def test_copy_screen(tmp_path):
    out = tmp_path / "c.dpa"
    assert main(["copy-screen", str(FIX), str(out), "--from", "1", "--to", "3", "--name", "Copy Test",
                 "--replace", "M207=M297", "--delete", "22", "--set", "1:X=500"]) == 0
    p = Project(Dpa.load(str(out)))
    assert [(s["id"], s["name"]) for s in p.screens] == [(1, "Screen_1"), (2, "Screen_2"), (3, "Copy Test")]
    new = screen_blocks(out, 3)
    assert len(new) == 21
    assert "{EtherLink2_1}1@M297" in [key(b, "WriteVar") for b in new]
    pill = [b for b in new if key(b, "nPartsID") == "1"][0]
    src = [b for b in screen_blocks(FIX, 1) if key(b, "nPartsID") == "1"][0]
    shift = 500 - int(key(src, "X"))
    assert key(pill, "X") == "500"
    old_px = [int(x) for x in dpa_cli.re.findall(r"\r\nPictureCoordX=(-?\d+)", src)]
    new_px = [int(x) for x in dpa_cli.re.findall(r"\r\nPictureCoordX=(-?\d+)", pill)]
    assert new_px == [x + shift for x in old_px]
    assert len(screen_blocks(out, 1)) == 22           # source screen untouched


def test_copy_screen_unknown_element(tmp_path):
    with pytest.raises(SystemExit):
        main(["copy-screen", str(FIX), str(tmp_path / "x.dpa"), "--from", "1", "--to", "3", "--name", "X",
              "--delete", "99"])


def test_compare(tmp_path, capsys):
    assert main(["compare", str(FIX), str(FIX)]) == 0
    out = tmp_path / "r.dpa"
    main(["replace", str(FIX), str(out), "M207=M299"])
    capsys.readouterr()
    assert main(["compare", str(FIX), str(out)]) == 1
    assert "M299" in capsys.readouterr().out


def _placeholder_project(tmp_path):
    """The fixture with two placeholder addresses, as a fresh stitch2table build has them."""
    d = Dpa.load(str(FIX))
    d.text = d.text.replace("\r\nReadVar={EtherLink2_1}1@M260\r\n", "\r\nReadVar=$1000.0\r\n", 1)
    d.text = d.text.replace("\r\nWriteVar={EtherLink2_1}1@M207\r\n", "\r\nWriteVar=$1000.1\r\n", 1)
    f = tmp_path / "built.dpa"
    d.save(str(f))
    return f


TRACK_HEAD = "Row,Element,Type,What,Source,Uses,Kind,Placeholder,Variable,Address,From,In screen,Status"


def test_set_addresses(tmp_path, capsys):
    built = _placeholder_project(tmp_path)
    (tmp_path / "GVL_HMI.csv").write_text("Class,Identifiers,Address,Type,Initial Value,Comment\r\n"
                                          "VAR,hmi_xLamp,M260,BOOL,,\r\n", encoding="utf-8")
    track = tmp_path / "s_addresses.csv"
    track.write_text("\r\n".join([
        TRACK_HEAD,
        "2,,State Graphic,Lamp,E01 lamp-a,Read,bit,$1000.0,hmi_xLamp,,,,placeholder",
        "3,,Momentary,Start,E02 btn-start,Write,bit,$1000.1,,M299,,,placeholder",
        "4,,Momentary,Gone,E03 btn-gone,Write,bit,$1000.9,,M298,,,placeholder",
        "5,,Goto Screen,Back,E04 nav-back,-,-,,,,,,-"]) + "\r\n", encoding="utf-8-sig")
    out = tmp_path / "bound.dpa"
    rc = main(["set-addresses", str(built), str(out), str(track), "--screen", "1", "--link", "EtherLink2_1",
               "--variables", str(tmp_path / "GVL_HMI.csv")])
    assert rc == 1                                    # row 4's placeholder is on no element
    blocks = screen_blocks(out, 1)
    assert "{EtherLink2_1}1@M260" in [key(b, "ReadVar") for b in blocks]
    assert "{EtherLink2_1}1@M299" in [key(b, "WriteVar") for b in blocks]
    assert "$1000.0" not in [key(b, "ReadVar") for b in blocks]
    from addresses import read_tracking
    rows = {r["Row"]: r for r in read_tracking(track)}
    assert rows["2"]["Status"] == "set" and rows["2"]["In screen"] == "M260"
    assert rows["3"]["Status"] == "set" and rows["3"]["Element"] == "State Graphic_013"
    assert rows["4"]["Status"].startswith("not found in the .dpa")
    assert "2 set" in capsys.readouterr().out
    # a rerun on the bound file finds the elements by their new address: nothing to change
    rc = main(["set-addresses", str(out), str(tmp_path / "again.dpa"), str(track), "--screen", "1",
               "--link", "EtherLink2_1", "--variables", str(tmp_path / "GVL_HMI.csv")])
    assert "0 set, 2 already right" in capsys.readouterr().out
    assert not (tmp_path / "again.dpa").exists()      # nothing changed: no new file


def test_set_addresses_needs_link(tmp_path):
    built = _placeholder_project(tmp_path)
    track = tmp_path / "s_addresses.csv"
    track.write_text(TRACK_HEAD + "\r\n3,,Momentary,Start,E02,Write,bit,$1000.1,,M299,,,placeholder\r\n",
                     encoding="utf-8-sig")
    with pytest.raises(SystemExit, match="--link"):
        main(["set-addresses", str(built), str(tmp_path / "o.dpa"), str(track), "--screen", "1"])


def test_check(tmp_path, capsys):
    plc = tmp_path / "plc"
    plc.mkdir()
    rows = ["Class,Identifiers,Address,Type,Initial Value,Comment"]
    p = Project(Dpa.load(str(FIX)))
    adrs = sorted({dpa_cli.short(v) for s in p.screens for a, b in s["elements"]
                   for k, v in dpa_cli.addresses(p.d.text[a:b]) if k in ("ReadVar", "WriteVar")})
    for i, adr in enumerate(a for a in adrs if a != "M260"):     # leave one address out
        rows.append(f"VAR,hmi_x{i},{adr},BOOL,,test")
    rows.append("VAR,hmi_xUnused,M999,BOOL,,never on a screen")
    (plc / "GVL_HMI.csv").write_text("\r\n".join(rows) + "\r\n", encoding="utf-8")
    rc = main(["check", str(FIX), str(plc), "-o", str(tmp_path / "r.md")])
    report = (tmp_path / "r.md").read_text(encoding="utf-8")
    assert rc == 1
    assert "## Problems (1)" in report and "ReadVar M260 is not in any PLC table" in report
    assert "M999 hmi_xUnused" in report
