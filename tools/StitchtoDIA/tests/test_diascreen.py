from s2s.diascreen import map_element, map_text


def test_button_maps_to_button_with_state_pictures():
    obj, settings = map_element("button", "btn-101a-hand", "HAND", ["E24_btn-101a-hand_button.svg", "E24_btn-101a-hand_button_pressed.svg"],
                                generated_pressed=False, boxes_differ=False)
    assert obj == "Button"
    assert "Momentary" in settings
    assert "State 0 picture = E24_btn-101a-hand_button.svg" in settings
    assert "State 1 picture = E24_btn-101a-hand_button_pressed.svg" in settings and "generated" not in settings


def test_button_type_hints_from_name():
    nav = map_element("button", "nav-alarms", "ALARMS", ["a.svg", "b.svg"], False, False)[1]
    plus = map_element("button", "btn-freq-plus1", "+1", ["a.svg", "b.svg"], False, False)[1]
    minus = map_element("button", "", "-1", ["a.svg", "b.svg"], False, False)[1]
    assert "Goto Screen" in nav and "Increment" in plus and "Decrement" in minus


def test_generated_pressed_and_touch_box_are_called_out():
    s = map_element("button", "b", "GO", ["a.svg", "b.svg"], generated_pressed=True, boxes_differ=True)[1]
    assert "generated" in s and "touch" in s.lower()


def test_other_kinds():
    assert map_element("lamp", "", "", ["l.svg"], None, False)[0] == "Indicator > Simple Indicator"
    assert map_element("slider", "", "", ["s.svg"], None, False)[0] == "Analog > Slider"
    for kind in ("panel", "icon", "indicator"):
        assert map_element(kind, "", "RUNNING", ["p.svg"], None, False)[0] == "Graphic > State Graphic"
    lamp = map_element("lamp", "", "", ["l.svg"], None, False)[1]
    assert "State 1 (ON) picture = l.svg" in lamp and "State 0" in lamp


def test_value_tile_is_flagged():
    obj, s = map_element("indicator", "", "3.20 BAR", ["t.svg"], None, False)
    assert obj == "Graphic > State Graphic" and "Numeric Display" in s


def test_text_rows():
    num = map_text("1,428.4 HRS", "Chivo", 14.0, "700", "#e0e3e5", "left")
    assert num[0] == "Data Display > Numeric Display"
    lab = map_text("HOURS:", "Chivo", 11.0, "400", "#8c909f", "left")
    assert lab[0] == "Drawing > Text" and "Chivo" in lab[1] and "11" in lab[1]


def test_time_and_date_displays():
    assert map_text("14:28:09 UTC", "Chivo", 12.0, "400", "#fff", "left")[0] == "Data Display > Time Display"
    assert map_text("2026-11-13", "Chivo", 12.0, "400", "#fff", "left")[0] == "Data Display > Date Display"
    assert map_text("12:45", "Chivo", 12.0, "400", "#fff", "left")[0] == "Data Display > Time Display"
    assert map_text("48.6 Hz", "Chivo", 12.0, "400", "#fff", "left")[0] == "Data Display > Numeric Display"
