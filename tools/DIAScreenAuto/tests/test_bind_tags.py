"""bind-tags: element addresses -> DIADesigner DIA Tag names (and back), on fixtures/elementlist.dpa."""
from pathlib import Path

import pytest

import dpa_cli
from dpa_cli import Project, bind_text, key, load_dia_tags, main
from dpa_file import Dpa

FIX = Path(__file__).parent / "fixtures" / "elementlist.dpa"


def node(name, typ, addr):
    return f'<Node name="{name}" type="T_{typ}" access="ReadWrite" directaddress="{addr}"></Node>'


@pytest.fixture
def tags_xml(tmp_path):
    rows = [node("hmi_xL1", "BOOL", "M260"), node("lampA", "BOOL", "M201"), node("q_xOut1", "BOOL", "Y0.1"),
            node("hmi_xJog", "BOOL", "M220"), node("a1", "BOOL", "M230"), node("a2", "BOOL", "M230"),
            node("t_bit", "BOOL", "D0.0"), node("w_tag", "WORD", "W5000")]
    d = tmp_path / "Proj" / "DiaTag"
    d.mkdir(parents=True)
    p = d / "93c1aa0a.xml"
    p.write_text('<?xml version="1.0" encoding="utf-8"?>\n<Symbolconfiguration><Header /><NodeList>'
                 '<Node name="Controller_1"><Node name="Default_Tag_Table">' + "".join(rows) +
                 '</Node></Node></NodeList></Symbolconfiguration>', encoding="utf-8-sig")
    (d / "DeviceList.xml").write_text("<DeviceList />")
    return p




def element(path_or_text, eid, sid=1):
    d = Dpa.load(str(path_or_text))
    p = Project(d)
    for a, b in p.screen(sid)["elements"]:
        if key(d.text[a:b], "nPartsID") == str(eid):
            return d.text[a:b]
    raise KeyError(eid)


def test_load_dia_tags_from_xml_and_folder(tags_xml):
    t = load_dia_tags(tags_xml)
    assert ("Default_Tag_Table", "hmi_xL1", "M260") in t
    assert load_dia_tags(tags_xml.parent.parent) == t


def test_bind_all(tags_xml):
    d = Dpa.load(str(FIX))
    link = key(element(FIX, 3), "ReadVar").split("}")[0][1:]
    new, rep = bind_text(d.text, load_dia_tags(tags_xml))
    assert rep["bound"] == 4 and rep["already"] == 0
    assert rep["several"] == {"M230": ["a1", "a2"]}
    d.text = new
    p = Project(d)
    b3 = next(d.text[a:b] for a, b in p.screen(1)["elements"] if key(d.text[a:b], "nPartsID") == "3")
    assert key(b3, "ReadVar") == f"DIA_TAG@{{{link}}}1.Default_Tag_Table.hmi_xL1"
    b19 = next(d.text[a:b] for a, b in p.screen(1)["elements"] if key(d.text[a:b], "nPartsID") == "19")
    assert key(b19, "WriteVar") == f"DIA_TAG@{{{link}}}1.Default_Tag_Table.hmi_xJog"


def test_round_trip(tags_xml):
    d = Dpa.load(str(FIX))
    tags = load_dia_tags(tags_xml)
    bound, _ = bind_text(d.text, tags)
    back, rep = bind_text(bound, tags, to_address=True)
    assert rep["bound"] == 4
    assert back == d.text


def test_already_bound_counted(tags_xml):
    tags = load_dia_tags(tags_xml)
    once, _ = bind_text(Dpa.load(str(FIX)).text, tags)
    twice, rep = bind_text(once, tags)
    assert rep["bound"] == 0 and rep["already"] == 4 and twice == once


def test_several_tags_left_alone(tags_xml):
    new, rep = bind_text(Dpa.load(str(FIX)).text, load_dia_tags(tags_xml))
    assert "M230" in rep["several"] and "@M230" in new


def test_d_bit_not_matched(tags_xml):
    _, rep = bind_text(Dpa.load(str(FIX)).text, load_dia_tags(tags_xml))
    assert rep["no_tag"]["D0"] == 1


def test_unknown_name_on_to_address(tags_xml):
    tags = load_dia_tags(tags_xml)
    bound, _ = bind_text(Dpa.load(str(FIX)).text, tags)
    _, rep = bind_text(bound, [t for t in tags if t[1] != "hmi_xL1"], to_address=True)
    assert rep["unknown_name"] == {"hmi_xL1": 1}


def test_screens_filter(tags_xml):
    text = Dpa.load(str(FIX)).text
    new, rep = bind_text(text, load_dia_tags(tags_xml), screens={2})
    assert rep["bound"] == 0 and new == text


def test_cli_refuses_same_output(tags_xml, tmp_path):
    src = tmp_path / "a.dpa"
    src.write_bytes(FIX.read_bytes())
    with pytest.raises(SystemExit):
        main(["bind-tags", str(src), str(src), "--tags", str(tags_xml)])


def test_cli_dry_run_writes_nothing(tags_xml, tmp_path, capsys):
    out = tmp_path / "b.dpa"
    assert main(["bind-tags", str(FIX), str(out), "--tags", str(tags_xml), "--dry-run"]) == 0
    assert not out.exists()
    assert "4 bound" in capsys.readouterr().out


def test_cli_writes_and_list_shows_names(tags_xml, tmp_path, capsys):
    out = tmp_path / "b.dpa"
    assert main(["bind-tags", str(FIX), str(out), "--tags", str(tags_xml)]) == 0
    capsys.readouterr()
    main(["list", str(out), "--screen", "1"])
    text = capsys.readouterr().out
    assert "ReadVar=tag:hmi_xL1" in text and "WriteVar=tag:hmi_xJog" in text


def test_check_reads_dia_tag_names(tags_xml, tmp_path, capsys):
    out = tmp_path / "b.dpa"
    main(["bind-tags", str(FIX), str(out), "--tags", str(tags_xml)])
    plc = tmp_path / "plc"
    plc.mkdir()
    (plc / "GVL_HMI.csv").write_text("Class,Identifiers,Address,Type,Initial Value,Comment\n"
                                     "VAR,hmi_xL1,M260,BOOL,,lamp 1\nVAR,hmi_xJog,M220,BOOL,,jog\n")
    capsys.readouterr()
    main(["check", str(out), str(plc)])
    text = capsys.readouterr().out
    assert "tag:hmi_xL1 is not in any PLC table" not in text
    assert "tag:lampA is not in any PLC table" in text


def test_cli_refuses_existing_output(tags_xml, tmp_path):
    out = tmp_path / "exists.dpa"
    out.write_bytes(b"the user's file")
    with pytest.raises(SystemExit):
        main(["bind-tags", str(FIX), str(out), "--tags", str(tags_xml)])
    assert out.read_bytes() == b"the user's file"
    assert main(["bind-tags", str(FIX), str(out), "--tags", str(tags_xml), "--force"]) == 0
    assert out.read_bytes() != b"the user's file"


def test_warns_when_dpa_has_no_dia_tag_source(tags_xml, capsys):
    main(["bind-tags", str(FIX), "unused.dpa", "--tags", str(tags_xml), "--dry-run"])
    assert "DIATagResource=0" in capsys.readouterr().out


def test_dia_tag_warnings_path_and_link(tags_xml):
    other = str(Path("C:/other/DiaTag/x.xml"))
    crlf = chr(13) + chr(10)
    text = crlf.join(["", "[DIATag]", "DIATagResource=2", "DIATagLinkName=EtherLink9", "DiaTagXmlPath=" + other, ""])
    w = dpa_cli.dia_tag_warnings(text, str(tags_xml), {"EtherLink2_1"})
    assert any(other in x for x in w)
    assert any("EtherLink9" in x and "EtherLink2_1" in x for x in w)
    good = text.replace(other, str(tags_xml)).replace("EtherLink9", "EtherLink2_1")
    assert dpa_cli.dia_tag_warnings(good, str(tags_xml), {"EtherLink2_1"}) == []
