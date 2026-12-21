"""The five INVT drive specs (specs/drive/invt): terminal names qet expand wires, INVT's printed labels."""
import os

import pytest

from qetlibrary import draw, spec

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "specs", "drive", "invt")
EXPAND = {"R/L1", "S/L2", "U/T1", "V/T2", "W/T3", "PE.1", "PE.2", "SG+", "SG-", "SGND"}
KEYS = ["vfd_gd27_3ph", "vfd_gd27_1ph", "vfd_gd27eu_3ph", "vfd_gd200a_3ph", "vfd_gd200a_3ph_dc"]


def load(key):
    return spec.load(os.path.join(ROOT, key + ".yaml"))


def labels(s):
    return {p.name: p.label for b in s.blocks for p in b.pins}


@pytest.mark.parametrize("key", KEYS)
def test_invt_spec_builds(key):
    s = load(key)
    assert (s.key, s.brand, s.category, s.layout) == (key, "INVT", "drive", "box")
    assert EXPAND <= set(s.pin_names())
    assert s.catalogue["bridges"] == "PE.1-PE.2" and s.catalogue["letter_code"] == "T"
    assert s.catalogue["default_function"] == "Variable speed drive"
    assert draw.build(s) is not None
    assert all(b.id == "" for b in s.blocks)          # no group names printed on the symbol


def test_gd27_1ph_input_labels():
    lb = labels(load("vfd_gd27_1ph"))
    assert (lb["R/L1"], lb["S/L2"]) == ("S/L", "T/N")
    assert "T/L3" not in lb


def test_three_phase_has_t_l3():
    for key in KEYS:
        if key != "vfd_gd27_1ph":
            lb = labels(load(key))
            assert (lb["R/L1"], lb["S/L2"], lb["T/L3"]) == ("R", "S", "T"), key


def test_gd27_eu_has_sto_not_ro2():
    eu, std = labels(load("vfd_gd27eu_3ph")), labels(load("vfd_gd27_3ph"))
    assert {"H1", "H2"} <= set(eu) and "RO2A" not in eu and eu["+24V.2"] == "+24V"
    assert "RO2A" in std and "H1" not in std


def test_gd200a_braking_terminals():
    small, big = labels(load("vfd_gd200a_3ph")), labels(load("vfd_gd200a_3ph_dc"))
    assert "PB" in small and "P1" not in small
    assert "P1" in big and "PB" not in big
    assert big["+"] == "(+)" and big["-"] == "(-)"


def test_rs485_labels():
    for key in KEYS:
        lb = labels(load(key))
        assert (lb["SG+"], lb["SG-"], lb["SGND"]) == ("485+", "485-", "GND"), key
