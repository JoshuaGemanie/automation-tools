import pytest

from qetlibrary import spec
from tests.conftest import GOOD


def write(tmp_path, text):
    p = tmp_path / "a.yaml"
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_load_good(tmp_path):
    s = spec.load(write(tmp_path, GOOD))
    assert s.key == "plc_test" and s.unverified is True
    assert s.pin_names() == ["L+", "M", "L+.OUT", "DQa.0"]
    assert s.blocks[0].pins[2].label == "L+" and s.blocks[0].pins[0].label == "L+"
    assert s.blocks[1].pins[0].address == "Q0.0"
    assert s.blocks[0].pins[0].address == ""


def test_duplicate_pin_rejected(tmp_path):
    with pytest.raises(spec.SpecError, match="L\\+"):
        spec.load(write(tmp_path, GOOD.replace("name: M}", "name: L+}")))


def test_unknown_edge_rejected(tmp_path):
    with pytest.raises(spec.SpecError, match="edge"):
        spec.load(write(tmp_path, GOOD.replace("edge: s", "edge: x")))


def test_missing_field_rejected(tmp_path):
    with pytest.raises(spec.SpecError, match="order_no"):
        spec.load(write(tmp_path, GOOD.replace("order_no: 6ES7214-1AG40-0XB0\n", "")))


def test_yaml_syntax_error_is_spec_error(tmp_path):
    with pytest.raises(spec.SpecError, match="YAML"):
        spec.load(write(tmp_path, "brand: [unclosed\n"))


def test_bare_string_pin_rejected(tmp_path):
    with pytest.raises(spec.SpecError, match="pin"):
        spec.load(write(tmp_path, GOOD.replace("{name: M}", "M")))


def test_empty_blocks_rejected(tmp_path):
    with pytest.raises(spec.SpecError, match="blocks"):
        spec.load(write(tmp_path, GOOD.split("blocks:")[0] + "blocks:\n"))


def test_names_as_list_rejected(tmp_path):
    with pytest.raises(spec.SpecError, match="names"):
        spec.load(write(tmp_path, GOOD.replace("names: {en: A, fr: B, de: C}", "names: [A, B, C]")))


def test_key_must_be_safe(tmp_path):
    with pytest.raises(spec.SpecError, match="key"):
        spec.load(write(tmp_path, GOOD.replace("key: plc_test", "key: ../../evil")))
    with pytest.raises(spec.SpecError, match="key"):
        spec.load(write(tmp_path, GOOD.replace("key: plc_test", "key: 'plc:test'")))


def test_brand_without_ascii_rejected(tmp_path):
    with pytest.raises(spec.SpecError, match="brand"):
        spec.load(write(tmp_path, GOOD.replace("brand: Siemens", "brand: 西门子")))


def test_brand_folder():
    assert spec.brand_folder("Schneider Electric") == "schneider_electric"
    assert spec.brand_folder("Siemens") == "siemens"
