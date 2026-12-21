"""How long the DIAScreen scripts wait between steps.

Two kinds of wait:
- wait(s): a settle time with nothing to watch for (a menu opening, a click landing). Scaled by the pace:
  --pace 1 (the default) keeps the times that were tested; --pace 0.5 halves them. Try a lower pace on a
  test screen first: if DIAScreen falls behind, the run stops with a clear message, and --from carries on.
- wait_until(ready, timeout): watch for something (a text box opening, a dialog closing) and go on the moment
  it is there. The timeout is the old fixed wait and is NOT scaled, so it is never slower than before.
"""
import time

PACE = 1.0
MIN_PACE, MAX_PACE = 0.2, 2.0


def set_pace(p):
    global PACE
    p = float(p)
    if not MIN_PACE <= p <= MAX_PACE:
        raise ValueError(f"--pace must be between {MIN_PACE} and {MAX_PACE} (1 = the tested speed)")
    PACE = p


def scaled(seconds):
    return seconds * PACE


def wait(seconds, sleep=time.sleep):
    sleep(scaled(seconds))


def wait_until(ready, timeout, step=0.05):
    """Call ready() until it gives something truthy (returned at once) or `timeout` s pass; then one last look.
    Returns the last result (falsy when it never got ready)."""
    end = time.monotonic() + timeout
    while True:
        got = ready()
        if got:
            return got
        if time.monotonic() >= end:
            break
        time.sleep(step)
    return ready()


def add_argument(ap):
    """The --pace option, shared by build_screen, set_addresses and import_pictures."""
    ap.add_argument("--pace", type=float, default=1.0, metavar="P",
                    help="scale the fixed waits: 1 = tested speed (default), 0.5 = twice as fast. "
                         "Waits that watch for DIAScreen are never slowed or cut short by it.")
