"""The Properties pane controls are found once and reused, not searched for in the whole window on every
step (no DIAScreen needed: fake UIA controls)."""
import pytest

import draw_buttons
from build_screen import Builder


class R:
    def __init__(self, left, top, right, bottom):
        self.left, self.top, self.right, self.bottom = left, top, right, bottom


class Ctl:
    def __init__(self, rect, kind, children=(), text="", parent=None):
        self.rect, self.kind, self.kids, self.text, self.dead = rect, kind, list(children), text, False
        self._parent = parent
        for c in self.kids:
            c._parent = self

    def rectangle(self):
        if self.dead:
            raise RuntimeError("element not available")
        return self.rect

    def is_visible(self):
        if self.dead:
            raise RuntimeError("element not available")
        return True

    def window_text(self):
        return self.text

    def selected_text(self):                     # a ComboBox's shown entry
        return self.text

    def parent(self):
        return self._parent

    def children(self, control_type=None):
        return [c for c in self.kids if control_type in (None, c.kind)]

    def descendants(self, control_type=None):
        out = []
        for c in self.kids:
            if control_type in (None, c.kind):
                out.append(c)
            out.extend(c.descendants(control_type))
        return out


class Win(Ctl):
    def __init__(self, children, handle=1):
        super().__init__(R(0, 0, 1920, 1040), "Window", children)
        self.handle, self.searches = handle, 0

    def descendants(self, control_type=None):
        self.searches += 1
        return super().descendants(control_type)


def window(handle=1):
    rows = [Ctl(R(1600, 300 + 20 * i, 1900, 320 + 20 * i), "ListItem", text=t)
            for i, t in enumerate(["Text", "Write Address"])]
    lst = Ctl(R(1600, 280, 1900, 900), "List", rows)
    edit = Ctl(R(1750, 320, 1900, 340), "Edit")
    combo = Ctl(R(1600, 150, 1900, 170), "ComboBox", text="Momentary_003 {START}")
    grid = Ctl(R(1600, 140, 1900, 900), "Pane", [combo, lst, edit])
    canvas = Ctl(R(0, 0, 1500, 1000), "Pane", [Ctl(R(10, 10, 50, 30), "Edit")])
    return Win([canvas, grid], handle), lst, edit, combo


@pytest.fixture(autouse=True)
def fresh_cache():
    draw_buttons.forget_pane()
    yield
    draw_buttons.forget_pane()


def test_props_rows_searches_the_window_only_once():
    w, lst, _, _ = window()
    first = draw_buttons.props_rows(w)
    n = w.searches
    for _ in range(5):
        again = draw_buttons.props_rows(w)
    assert again[0] is first[0] is lst
    assert [r.window_text() for r in again[1]] == ["Text", "Write Address"]
    assert w.searches == n


def test_props_rows_rows_are_read_fresh_each_time():
    w, lst, _, _ = window()
    draw_buttons.props_rows(w)
    lst.kids.append(Ctl(R(1600, 360, 1900, 380), "ListItem", text="Read Address"))
    assert [r.window_text() for r in draw_buttons.props_rows(w)[1]][-1] == "Read Address"


def test_a_vanished_pane_is_searched_for_again():
    w, lst, _, _ = window()
    draw_buttons.props_rows(w)
    lst.dead = True
    new = Ctl(R(1600, 280, 1900, 900), "List", [Ctl(R(1600, 300, 1900, 320), "ListItem", text="Text")])
    w.kids[1].kids[1] = new
    assert draw_buttons.props_rows(w)[0] is new


def test_another_window_gets_its_own_search():
    w1, l1, _, _ = window(handle=1)
    w2, l2, _, _ = window(handle=2)
    assert draw_buttons.props_rows(w1)[0] is l1
    assert draw_buttons.props_rows(w2)[0] is l2


def builder(w):
    b = Builder.__new__(Builder)
    b.w, b.right = w, w.rectangle().right
    return b


def test_dropdown_is_found_once():
    w, _, _, combo = window()
    b = builder(w)
    assert b.selected() == "Momentary_003 {START}"
    n = w.searches
    assert b.selected_id() == "Momentary_003"
    assert w.searches == n


def test_pane_find_looks_inside_the_properties_pane_only():
    w, _, edit, _ = window()
    b = builder(w)
    draw_buttons.props_rows(w)
    n = w.searches
    got = b.pane_find("Edit", lambda c: c.rectangle().left > 1700)
    assert got == [edit]
    assert w.searches == n                       # the canvas edit was never looked at


def test_pane_find_falls_back_to_the_whole_window():
    w, _, edit, _ = window()
    b = builder(w)
    draw_buttons.props_rows(w)
    w.kids[1].kids.remove(edit)                  # DIAScreen put the text box outside the pane
    w.kids.append(edit)
    assert b.pane_find("Edit", lambda c: c.rectangle().left > 1700, fallback=False) == []
    assert b.pane_find("Edit", lambda c: c.rectangle().left > 1700) == [edit]
    # learnt: later searches go to the whole window straight away
    assert b.pane_find("Edit", lambda c: c.rectangle().left > 1700, fallback=False) == [edit]
