"""pace.py: scaled settle waits and wait-until-ready polling (no DIAScreen needed)."""
import time

import pytest

import pace


@pytest.fixture(autouse=True)
def normal_pace():
    pace.set_pace(1.0)
    yield
    pace.set_pace(1.0)


def test_wait_until_returns_as_soon_as_ready():
    calls = []

    def ready():
        calls.append(1)
        return "editor" if len(calls) >= 3 else None

    t0 = time.monotonic()
    got = pace.wait_until(ready, 2.0, step=0.01)
    assert got == "editor"
    assert len(calls) == 3
    assert time.monotonic() - t0 < 0.5


def test_wait_until_gives_up_after_timeout():
    t0 = time.monotonic()
    got = pace.wait_until(lambda: [], 0.1, step=0.01)
    assert not got
    assert time.monotonic() - t0 >= 0.1


def test_wait_until_checks_once_more_at_the_deadline():
    # the old code slept the full time and then looked: the last look must still happen
    calls = []
    got = pace.wait_until(lambda: calls.append(1) or len(calls) >= 2, 0.0, step=0.01)
    assert got and len(calls) == 2


def test_wait_until_timeout_is_not_scaled_by_pace():
    pace.set_pace(0.5)
    t0 = time.monotonic()
    pace.wait_until(lambda: False, 0.1, step=0.01)
    assert time.monotonic() - t0 >= 0.1


def test_wait_is_scaled_by_pace():
    slept = []
    pace.set_pace(0.5)
    pace.wait(0.8, sleep=slept.append)
    assert slept == [pytest.approx(0.4)]


def test_wait_at_normal_pace_is_unchanged():
    slept = []
    pace.wait(0.7, sleep=slept.append)
    assert slept == [pytest.approx(0.7)]


@pytest.mark.parametrize("bad", [0, -1, 0.1, 2.5])
def test_pace_out_of_range_is_refused(bad):
    with pytest.raises(ValueError):
        pace.set_pace(bad)


def test_scaled():
    pace.set_pace(0.6)
    assert pace.scaled(1.0) == pytest.approx(0.6)
