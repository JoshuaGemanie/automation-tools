import copy
import os

from qetlibrary import cli, profile, spec

S = spec.load(os.path.join(cli.ROOT, "specs", "plc", "siemens", "s7_1214c_acdcrly.yaml"))


def test_derive_1214c():
    p = profile.derive(S)
    assert p["inputs"] == ["I0.%d" % i for i in range(8)] + ["I1.%d" % i for i in range(6)]
    assert p["outputs"] == ["Q0.%d" % i for i in range(8)] + ["Q1.0", "Q1.1"]
    assert p["output_commons"] == {"1L": {"rail": "24V", "outputs": ["Q0.0", "Q0.1", "Q0.2", "Q0.3", "Q0.4"]},
                                   "2L": {"rail": "24V", "outputs": ["Q0.5", "Q0.6", "Q0.7", "Q1.0", "Q1.1"]}}
    assert p["supply"] == {"L1": "L1", "N": "N", "PE": "PE"} and p["input_commons"] == {"1M": "0V"}
    assert p["ethernet"] == "PN" and p["rs485"] is None and p["modules"] is False
    assert p["symbols"] == ["plc_s7_1214c_acdcrly"] and p["src"] == "qetlib" and p["brand"] == "Siemens"
    assert list(p) == ["src", "symbols", "brand", "address_style", "inputs", "outputs", "supply", "input_commons",
                       "output_commons", "ethernet", "rs485", "modules"]
    assert profile.validate(S, p) == []


def test_output_without_common_fails():
    s = copy.deepcopy(S)
    x12 = next(b for b in s.blocks if b.id == "X12")
    x12.pins = x12.pins[1:]                       # drop 1L
    assert any("Q0.0 has no common" in m for m in profile.validate(s, profile.derive(s)))


def test_unknown_terminal_fails():
    s = copy.deepcopy(S)
    s.profile["supply"] = {"L1": "L9"}
    assert any("L9" in m for m in profile.validate(s, profile.derive(s)))


def test_bad_rail_and_style_fail():
    s = copy.deepcopy(S)
    s.profile["input_commons"] = {"1M": "12V"}
    s.profile["address_style"] = "omron"
    probs = profile.validate(s, profile.derive(s))
    assert any("12V" in m for m in probs) and any("omron" in m for m in probs)


def test_missing_profile_section():
    s = copy.deepcopy(S)
    s.profile = {}
    assert "no profile section" in profile.validate(s, profile.derive(s))


def test_spec_profile_must_be_mapping(tmp_path):
    import pytest
    f = tmp_path / "x.yaml"
    f.write_text(open(os.path.join(cli.ROOT, "specs", "plc", "siemens", "s7_1214c_acdcrly.yaml"),
                      encoding="utf-8").read().replace("profile:\n", "profile: 3\nold_profile:\n"), encoding="utf-8")
    with pytest.raises(spec.SpecError, match="profile must be a mapping"):
        spec.load(str(f))


def test_cpu_y_centres_the_box_above_the_rails():
    from qetlibrary import draw
    h = int(draw.build(S).get("height"))
    assert h == 130
    assert profile.derive(S, height=h)["cpu_y"] == 250        # 320 - 130/2, down to the 10 grid
    assert profile.derive(S, height=900)["cpu_y"] == 40        # a tall box starts at the top, as on Delta
    assert "cpu_y" not in profile.derive(S)
