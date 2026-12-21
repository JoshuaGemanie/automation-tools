"""Delta I/O specs (specs/io/delta): AS64 MIL cards, AS02ADH-A, UB-10 boards, MIL cable."""
import os

from lxml import etree

from qetlibrary import check, draw, mil_card, spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IO = os.path.join(ROOT, "specs", "io", "delta")


def load(name):
    return spec.load(os.path.join(IO, name + ".yaml"))


def build(s):
    return mil_card.build(s) if s.layout == "mil_card" else draw.build(s)


def terms(d):
    return [(t.get("name"), int(float(t.get("x"))), int(float(t.get("y"))), t.get("orientation"))
            for t in d.iter("terminal")]


def column(d, x):
    return [n for n, tx, y, o in sorted(terms(d), key=lambda t: t[2]) if tx == x]


def test_as64_terminals():
    for name, com0, com1 in (("as64am10n_a", "S/S0", "S/S1"), ("as64an02t_a", "C0", "C1")):
        d = build(load(name))
        names = [t[0] for t in terms(d)]
        assert len(names) == 80 == len(set(names))
        for n in ("0.0", "3.15", com0 + ".4", com1 + ".1", "-.8"):
            assert n in names
        xs = sorted({x for _, x, _, _ in terms(d)})
        assert len(xs) == 4                                  # CN1 left/right, CN2 left/right
        assert column(d, xs[0])[:3] == ["-.1", com0 + ".1", "1.15"]
        assert column(d, xs[1])[:3] == ["-.2", com0 + ".2", "1.14"]
        assert column(d, xs[2])[:2] == ["2.0", "2.2"]
        assert column(d, xs[3])[-2:] == [com1 + ".4", "-.8"]


def test_as64_check_no_fail():
    for name in ("as64am10n_a", "as64an02t_a"):
        assert not [m for lv, m in check.check(build(load(name))) if lv == "FAIL"]


def test_as02adh_rows():
    d = build(load("as02adh_a"))
    ts = terms(d)
    left = [n for n, x, y, o in sorted(ts, key=lambda t: t[2]) if o == "w"]
    right = [n for n, x, y, o in sorted(ts, key=lambda t: t[2]) if o == "e"]
    assert left == ["S/S.1", "S/S.2", "NC.1", "V1+", "I1+", "SLD.1", "V2+", "I2+", "NC.3", "FE"]
    assert right == ["X0.0", "X0.1", "NC.2", "AG1", "VI1-", "SLD.2", "AG2", "VI2-", "24V", "0V"]
    model = [t for t in d.iter("text") if t.get("text") == "2 AI high speed"]
    order = [t for t in d.iter("text") if t.get("text") == "AS02ADH-A"]
    assert model and float(model[0].get("y")) == 14 and order and float(order[0].get("y")) == 26


def test_board_has_socket():
    for name, n, last in (("ub_10_id32a", 37, "S/S.4"), ("ub_10_ot32a", 35, "C0.2")):
        names = [t[0] for t in terms(build(load(name)))]
        assert len(names) == n and "CN" in names and last in names and ("X0.0" in names or "Y0.0" in names)


def test_cable_and_catalogue_overrides():
    c = load("uc_et_24b")
    assert c.key == "mil40_cable" and c.catalogue["letter_code"] == "W" and c.pin_names() == ["1", "2"]
    a = load("as64am10n_a")
    assert (a.category, a.layout, a.catalogue["device"]) == ("io", "mil_card", "as228r")


def test_every_io_spec_checks_clean():
    for f in os.listdir(IO):
        assert not [m for lv, m in check.check(build(spec.load(os.path.join(IO, f)))) if lv == "FAIL"], f


def test_box_siemens_unchanged():
    d = draw.build(spec.load(os.path.join(ROOT, "specs", "plc", "siemens", "s7_1214c_acdcrly.yaml")))
    with open(os.path.join(ROOT, "tests", "fixtures", "s7_1214c_acdcrly.elmt"), "rb") as f:
        assert etree.tostring(d) == f.read()


def dyn_infos(d):
    return [t.findtext("info_name") for t in d.iter("dynamic_text")]


def test_io_boxes_show_function_and_no_block_names():
    for name in ("ub_10_id32a", "ub_10_ot32a", "uc_et_24b", "as02adh_a"):
        d = build(load(name))
        assert "function" in dyn_infos(d), name
        texts = [t.get("text") for t in d.iter("text")]
        assert not {"upper", "lower", "A", "B", "L", "R"} & set(texts), (name, texts)
        s_ = load(name)
        assert texts.count(s_.model) == 1 and s_.model != s_.order_no, (name, texts)   # model / order no. not doubled


def test_plc_box_has_no_function_text():
    d = draw.build(spec.load(os.path.join(ROOT, "specs", "plc", "siemens", "s7_1214c_acdcrly.yaml")))
    assert "function" not in dyn_infos(d)
