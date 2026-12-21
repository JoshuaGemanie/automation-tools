"""build_screen.Timer: where a build's time goes (no DIAScreen needed)."""
import time

from build_screen import Timer


def test_steps_are_summed_per_row_and_in_total():
    t = Timer()
    t.start("draw")
    time.sleep(0.02)
    t.start("cells")
    time.sleep(0.02)
    t.stop()
    assert set(t.row) == {"draw", "cells"}
    first = dict(t.row)
    t.new_row()
    assert t.row == {}
    t.start("cells")
    time.sleep(0.01)
    t.stop()
    assert t.total["cells"] > first["cells"]
    assert t.total["draw"] == first["draw"]


def test_text_lists_steps_in_build_order():
    t = Timer()
    assert t.text({"coords": 1.0, "draw": 2.5}) == "3.5 s (draw 2.5, coords 1.0)"
    assert t.text({}) == "0.0 s"


def test_stop_twice_counts_once():
    t = Timer()
    t.start("draw")
    t.stop()
    d = t.row["draw"]
    t.stop()
    assert t.row["draw"] == d
