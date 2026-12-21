"""Tests for dpa_pictures.py and the pictures / set-picture / prune-pictures / set-level commands."""
import re
import struct
from pathlib import Path

from PIL import Image

import dpa_pictures as dp
from dpa_cli import Project, key, main
from dpa_file import Dpa

FIX = Path(__file__).parent / "fixtures" / "elementlist.dpa"


def state_graphic(text):
    """(element id, first state value) of the first State Graphic on screen 1 that has a picture."""
    p = Project(Dpa.load(str(FIX)))
    for a, b in p.screen(1)["elements"]:
        blk = text[a:b]
        if (key(blk, "Type"), key(blk, "SubType")) == ("7", "1") and "PictureOffset=" in blk:
            return key(blk, "nPartsID"), key(blk.split("[State]")[1], "Value")
    raise AssertionError("fixture has no State Graphic with a picture")


def all_refs_resolve(text):
    offs = {o for o, _, _ in dp.records(text)}
    return all(o in offs for o in dp.uses(text))


def test_records_walk_the_whole_blob():
    t = Dpa.load(str(FIX)).text
    recs = dp.records(t)
    assert recs and all_refs_resolve(t)


def test_dib_layout(tmp_path):
    png = tmp_path / "p.png"
    im = Image.new("RGBA", (3, 2), (10, 20, 30, 255))
    im.putpixel((0, 0), (1, 2, 3, 255))      # top-left
    im.save(png)
    data, w, h = dp.dib(png)
    assert (w, h) == (3, 2) and struct.unpack("<IiiHHI", data[:20]) == (40, 3, 2, 1, 32, 0)
    assert data[40 + 3 * 4:40 + 3 * 4 + 4] == bytes((3, 2, 1, 255))   # bottom-up: top row stored second, BGRA


def test_set_picture_and_prune(tmp_path, capsys):
    t = Dpa.load(str(FIX)).text
    eid, val = state_graphic(t)
    png = tmp_path / "green.png"
    Image.new("RGB", (12, 8), (22, 163, 74)).save(png)
    out = tmp_path / "out.dpa"
    assert main(["set-picture", str(FIX), str(out), "--screen", "1", "--element", eid, "--state", val,
                 "--png", str(png), "--transparent", "--name", "green.png"]) == 0
    t2 = Dpa.load(str(out)).text
    assert all_refs_resolve(t2)
    m = re.search(r"PictureWidth=12\r\nPictureHeight=8\r\nSvgPropCount=0\r\nPictureOffset=(\d+)\r\n"
                  r"PIB Name=[^\r\n]+\r\nPicture Name=green.png\r\nPictureAlign=\d+\r\nTransEffect=1", t2)
    assert m
    _, _, blob = dp._blob(t2)
    off = int(m.group(1))
    n = struct.unpack("<I", blob[off:off + 4].encode("latin-1"))[0]
    assert blob[off + 4:off + 4 + n].encode("latin-1") == dp.dib(png)[0]
    assert all(c > 0 for c in dp.uses(t2).values()) and len(dp.records(t2)) == len(dp.uses(t2))  # nothing unused


def test_prune_keeps_used_and_is_stable(tmp_path):
    out = tmp_path / "p.dpa"
    assert main(["prune-pictures", str(FIX), str(out)]) == 0
    t1, t2 = Dpa.load(str(FIX)).text, Dpa.load(str(out)).text
    assert all_refs_resolve(t2) and len(dp.uses(t2)) == len(dp.records(t2))
    assert sum(dp.uses(t1).values()) == sum(dp.uses(t2).values())


def test_set_level(tmp_path):
    t = Dpa.load(str(FIX)).text
    eid, _ = state_graphic(t)
    out = tmp_path / "l.dpa"
    assert main(["set-level", str(FIX), str(out), "--screen", "1", "--elements", eid, "--level", "3"]) == 0
    p = Project(Dpa.load(str(out)))
    levels = {key(p.d.text[a:b], "nPartsID"): key(p.d.text[a:b], "Level") for a, b in p.screen(1)["elements"]}
    assert levels[eid] == "3" and sum(v == "3" for v in levels.values()) == 1
