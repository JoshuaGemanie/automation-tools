"""pictures.pause follows --pace; pause_until goes on as soon as DIAScreen is ready (no DIAScreen needed)."""
import time

import pytest

import pace
from pictures import pause, pause_until


@pytest.fixture(autouse=True)
def normal_pace():
    pace.set_pace(1.0)
    yield
    pace.set_pace(1.0)


def mouse():
    at, moves = [(500, 400)], []
    return (lambda: at[0]), (lambda x, y: moves.append((x, y))), moves


def test_pause_is_scaled_by_pace():
    getpos, setpos, _ = mouse()
    pace.set_pace(0.5)
    t0 = time.monotonic()
    pause(0.4, getpos=getpos, setpos=setpos, step=0.01)
    took = time.monotonic() - t0
    assert 0.18 <= took < 0.35


def test_pause_until_returns_early_and_puts_the_mouse_back():
    getpos, setpos, moves = mouse()
    n = []
    t0 = time.monotonic()
    got = pause_until(lambda: n.append(1) or (["dots"] if len(n) >= 3 else []), 2.0,
                      getpos=getpos, setpos=setpos, step=0.01)
    assert got == ["dots"]
    assert time.monotonic() - t0 < 0.5
    assert moves[-1] == (500, 400)


def test_pause_until_gives_up_after_the_full_time():
    getpos, setpos, moves = mouse()
    pace.set_pace(0.5)                           # the timeout is the old wait: not cut by the pace
    t0 = time.monotonic()
    got = pause_until(lambda: [], 0.15, getpos=getpos, setpos=setpos, step=0.01)
    assert got == []
    assert time.monotonic() - t0 >= 0.15
    assert moves[-1] == (500, 400)
