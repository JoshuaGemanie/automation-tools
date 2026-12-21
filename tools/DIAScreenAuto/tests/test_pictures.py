"""pictures.py: the pure parts (no DIAScreen needed)."""
from pathlib import Path

import pytest
from PIL import Image

from build_screen import Stop
from pictures import at_zoom_image, tile_index

FIX = Path(__file__).parent / "fixtures"
WINDOW_AT = (-8, -8)          # a maximised window's top-left, where its capture starts


def test_tile_index_follows_import_list():
    files = ["E09_a.svg", "E09_a_pressed.svg", "E10_b.svg", "screen.svg"]
    assert tile_index(files, "E10_b.svg") == 2


def test_tile_index_unknown_file_stops():
    with pytest.raises(Stop, match="not in the import list"):
        tile_index(["a.svg"], "b.svg")


def test_at_zoom_reads_the_canvas():
    assert at_zoom_image(Image.open(FIX / "zoom50.png").convert("RGB"), 50, WINDOW_AT) is True
    assert at_zoom_image(Image.open(FIX / "zoom202.png").convert("RGB"), 50, WINDOW_AT) is False


def test_at_zoom_other_zoom_is_not_50():
    assert at_zoom_image(Image.open(FIX / "zoom50.png").convert("RGB"), 100, WINDOW_AT) is False


def test_fit_states_drops_pictures_the_element_has_no_slot_for():
    """A Goto Screen button has one state slot (seen 2026-11-25): its pressed picture is reported, not set."""
    from pictures import fit_states
    assert fit_states([14, 15], 1) == ([14], [1])
    assert fit_states([0, 1], 2) == ([0, 1], [])
    assert fit_states([None, 8], 2) == ([None, 8], [])


def test_fit_states_never_drops_a_picture_the_element_needs():
    from pictures import fit_states
    with pytest.raises(Stop, match="no state slots"):
        fit_states([3], 0)


def test_pause_wiggles_the_mouse_and_puts_it_back():
    """The user's sign that a run still uses the mouse: it moves left and right while waiting."""
    from pictures import pause
    at, seen = [(500, 300)], []

    def setpos(x, y):
        at[0] = (x, y)
        seen.append(x)
    pause(0.3, getpos=lambda: at[0], setpos=setpos)
    assert at[0] == (500, 300)
    assert min(seen) < 500 < max(seen)


def test_at_zoom_with_an_element_covering_the_page():
    """A full-page element (grey 180, 2026-11-25) covers the white page: still 50 %."""
    assert at_zoom_image(Image.open(FIX / "zoom50_covered.png").convert("RGB"), 50, WINDOW_AT) is True


def test_state_box_arrows():
    """The state box right of the Properties dropdown (L1303 T169 R1363 B191, 2026-11-25): its up/down arrows
    are on its right end, top and bottom half; clicked at (1356,175) up and (1356,185) down."""
    from types import SimpleNamespace
    from pictures import state_arrows
    up, down = state_arrows(SimpleNamespace(left=1303, top=169, right=1363, bottom=191))
    assert up == (1356, 175) and down == (1356, 185)


class _FakeUser32:
    """Foreground window `fg`, whose top-level (root) window is `root`."""
    def __init__(self, fg, root):
        self.fg, self.root = fg, root

    def GetForegroundWindow(self):
        return self.fg

    def GetAncestor(self, h, flag):
        return self.root if h == self.fg else h


class _B:
    class w:
        handle = 100


def test_front_accepts_diascreens_own_child_window(monkeypatch):
    import pictures
    monkeypatch.setattr(pictures, "u32", _FakeUser32(fg=201, root=100))   # the drawing view has focus
    pictures.front(_B())


def test_front_stops_for_another_program(monkeypatch):
    import pictures
    monkeypatch.setattr(pictures, "u32", _FakeUser32(fg=300, root=300))
    with pytest.raises(Stop, match="no longer the window in front"):
        pictures.front(_B())


def test_tile_check_accepts_a_pressed_picture_like_the_normal_one():
    from pictures import shows_tile
    assert shows_tile(3.0, [3.0]) is True          # normal and pressed look the same at thumbnail size
    assert shows_tile(15.0, [40.0]) is False        # the slot doesn't show the tile


def test_cancel_never_sends_esc_to_another_program(monkeypatch):
    import pictures
    sent = []
    monkeypatch.setattr(pictures, "u32", _FakeUser32(fg=300, root=300))
    monkeypatch.setattr(pictures, "pause", lambda s: None)
    monkeypatch.setattr("pywinauto.keyboard.send_keys", lambda k: sent.append(k))

    class Picker:
        handle = 555

        def descendants(self, **kw):
            raise RuntimeError("UIA gone")
    with pytest.raises(Stop):
        pictures._cancel(Picker(), "test")
    assert sent == []


# ---- deferred minors (pictures plan)
def test_reset_zoom_stops_when_another_window_comes_in_front(monkeypatch):       # minor 4
    import pictures
    fake = _FakeUser32(fg=100, root=100)
    monkeypatch.setattr(pictures, "u32", fake)
    monkeypatch.setattr(pictures, "pause", lambda s: None)
    monkeypatch.setattr(pictures, "capture", lambda h: (None, (0, 0)))
    monkeypatch.setattr(pictures, "at_zoom_image", lambda *a: False)
    monkeypatch.setattr(pictures, "knob_x", lambda *a: 1250)
    monkeypatch.setattr(pictures, "page_zoom", lambda *a: 100)
    drags = []

    def drag(*a):
        drags.append(a)
        fake.fg = fake.root = 300                # the user clicked another program after the 1st drag
    monkeypatch.setattr(pictures, "drag_x", drag)
    with pytest.raises(Stop):
        pictures.reset_zoom(_B(), 50)
    assert drags == [(1250, round(1250 - 50 / pictures.PCT_PER_PX), pictures.SLIDER_Y)]


def _status_bar(knob, page_edge):
    """A fake 1382x736 window capture (origin -8,-8): page white up to page_edge, canvas grey after it,
    and a 9 px dark knob top centred at `knob` on the slider row."""
    import pictures
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1382, 736), (pictures.CANVAS_GREY,) * 3)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, page_edge + 8 - 1, 600), fill=(255, 255, 255))
    d.rectangle((1190, 690, 1381, 735), fill=(200, 200, 200))
    d.line((knob - 4 + 8, pictures.SLIDER_TOP + 8, knob + 4 + 8, pictures.SLIDER_TOP + 8), fill=(40, 40, 40))
    return img, (-8, -8)


def test_knob_and_page_zoom_are_read_from_a_capture():
    import pictures
    from draw_buttons import ORIGIN
    img, o = _status_bar(1232, ORIGIN[0] + 565)
    assert pictures.knob_x(img, o) == 1232
    assert round(pictures.page_zoom(img, o)) == 55


def test_open_list_is_closed_only_while_diascreen_is_in_front(monkeypatch):      # minor 6
    import pictures
    sent = []
    monkeypatch.setattr(pictures, "pause", lambda s: None)
    monkeypatch.setattr("pywinauto.keyboard.send_keys", lambda k: sent.append(k))
    monkeypatch.setattr(pictures, "u32", _FakeUser32(fg=100, root=100))
    assert pictures.close_list(_B()) is True and sent == ["{ESC}"]
    monkeypatch.setattr(pictures, "u32", _FakeUser32(fg=300, root=300))
    assert pictures.close_list(_B()) is False and sent == ["{ESC}"]
