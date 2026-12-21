from qetlibrary import check, draw


def test_good_element_clean(good_spec):
    assert check.check(draw.build(good_spec)) == []


def test_duplicate_terminal_fails(good_spec):
    d = draw.build(good_spec)
    d.findall(".//terminal")[1].set("name", "L+")
    assert ("FAIL", "duplicate terminal name L+") in check.check(d)


def test_off_grid_width_fails(good_spec):
    d = draw.build(good_spec)
    d.set("width", "123")
    assert any(l == "FAIL" and "width 123" in m for l, m in check.check(d))


def test_inside_terminal_warns(good_spec):
    d = draw.build(good_spec)
    t = d.findall(".//terminal")[0]
    t.set("y", str(float(t.get("y")) + 40))
    assert any(l == "WARN" and "inside the drawing" in m for l, m in check.check(d))


def test_newer_version_fails(good_spec):
    d = draw.build(good_spec)
    d.set("version", "0.100")
    assert any(l == "FAIL" and "newer" in m for l, m in check.check(d, "0.90"))


def test_missing_label_warns(good_spec):
    d = draw.build(good_spec)
    dt = d.find(".//dynamic_text")
    dt.getparent().remove(dt)
    assert ("WARN", "no dynamic text showing the label") in check.check(d)


def test_element_info_keys(good_spec):
    info = check.element_info(draw.build(good_spec))
    assert info["uuid"] == draw.quid("elmt-src", "plc_test") and info["has_label_text"]
    assert [t["name"] for t in info["terminals"]] == good_spec.pin_names()
