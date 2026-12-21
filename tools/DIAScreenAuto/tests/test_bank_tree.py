"""pictures.find_in_tree: the picker's bank tree only shows (and UIA only lists) the names in view, so a bank
lower down is found by scrolling (no DIAScreen needed: a fake tree)."""
from pictures import find_in_tree

NAMES = ["Private", "ACK button", "BMTEST", "Conveyor01", "MODE TOGGLE WASH", "Pumps", "SPEEDTEST", "Zeta"]


class Item:
    def __init__(self, name):
        self.name = name

    def window_text(self):
        return self.name


class Tree:
    """Shows `view` names at a time; scroll() moves the view down by `step`."""
    def __init__(self, names, view=4, step=2):
        self.names, self.view, self.step, self.top, self.scrolls = names, view, step, 0, 0

    def items(self):
        return {n: Item(n) for n in self.names[self.top:self.top + self.view]}

    def scroll(self):
        self.scrolls += 1
        self.top = min(self.top + self.step, max(0, len(self.names) - self.view))


def test_a_bank_in_view_needs_no_scrolling():
    t = Tree(NAMES)
    it = find_in_tree(t.items, "BMTEST", t.scroll)
    assert "BMTEST" in it and t.scrolls == 0


def test_a_bank_below_the_view_is_scrolled_to():
    t = Tree(NAMES)
    it = find_in_tree(t.items, "SPEEDTEST", t.scroll)
    assert it["SPEEDTEST"].window_text() == "SPEEDTEST"
    assert t.scrolls >= 1


def test_a_missing_bank_stops_when_the_list_stops_moving():
    t = Tree(NAMES)
    it = find_in_tree(t.items, "NOPE", t.scroll)
    assert "NOPE" not in it
    assert t.scrolls <= len(NAMES)            # gave up at the bottom, didn't loop for ever
    assert "Zeta" in it                       # everything seen is reported


def test_private_counts_as_open_when_banks_are_listed_under_it():
    # seen 2026-12-05: the picker remembers Private open, DIAScreen reports no open/closed state, and
    # clicking the arrow then closed it
    from pictures import is_open
    assert is_open(["100 Series", "SVG", "Private", "ACK button", "BMTEST"]) is True
    assert is_open(["100 Series", "SVG", "Private"]) is False
    assert is_open(["100 Series", "SVG"]) is False


def test_scrolling_is_capped():
    calls = []
    it = find_in_tree(lambda: {f"x{len(calls)}": Item("x")}, "NOPE", lambda: calls.append(1), limit=5)
    assert len(calls) == 5 and "NOPE" not in it
