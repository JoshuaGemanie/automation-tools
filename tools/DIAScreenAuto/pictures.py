"""Give a selected DIAScreen element its state pictures from a Picture Bank, choose dropdown values (Style,
Data Type ...) the safe way, and keep the canvas zoom where it was. Steps proven on DIAScreen 1.9,
2026-11-25 (see set_pictures.py for the command line, build_screen.py for whole tables).

Facts these steps rely on (1366x768, DIAScreen maximised):
- the Picture Name row's value shows a '...' button that opens the picker: an untitled #32770 top-level window
  of DIAScreen's process. Its tree has Private > <bank>; a bank's tiles load only after a REAL click on it.
- tiles are UIA ListItems in the bank's order (= the import list's order); state slots are the 2nd List.
- a picture goes into a slot by clicking the slot, then double-clicking the tile. OK = first Button,
  Cancel = last Button; invoke() them (their lower half is under the taskbar).
- choosing a dropdown entry with pywinauto ComboBox.select() zooms the canvas to 202 %: open the list with
  its arrow and click the entry instead.
- zoom reset (50 % only): the status bar's 100 % button, then zoom out five times.
"""
import ctypes
import ctypes.wintypes as wt
import time
from pathlib import Path

from PIL import Image

from build_screen import Stop
from draw_buttons import ORIGIN
from pace import scaled

HERE = Path(__file__).parent
u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32
# zoom slider in the status bar (maximised on 1366x768). Its +/- buttons lag and queue clicks, so zoom by
# dragging the knob. Knob top edge = a 7-11 px dark run on row SLIDER_TOP; ~3.2 % per px (55 % at x 1232).
SLIDER_Y, SLIDER_TOP, SLIDER_X0, SLIDER_X1 = 708, 701, 1214, 1314
PCT_PER_PX, KNOB_AT_55 = 3.2, 1232
CANVAS_GREY = 171                                    # DIAScreen's canvas around the page
SEND_TO_BACK = (60, 54)                              # Order menu entry, from the Order button's left/bottom
TILE_BOTTOM = 715                                   # below this a tile is under the taskbar


# -- pure parts -----------------------------------------------------------------------------------------
def tile_index(import_list, file):
    """Position of `file`'s tile in the bank: the bank holds the import list's files in its order."""
    try:
        return list(import_list).index(file)
    except ValueError:
        raise Stop(f"{file} is not in the import list") from None


def fit_states(tiles, slots):
    """(tiles to set, dropped state numbers): an element has as many picture slots as DIAScreen gives it
    (Goto Screen: 1), so pictures for states beyond that are reported, not set."""
    if slots < 1:
        raise Stop("the picture picker shows no state slots for this element")
    return list(tiles[:slots]), list(range(slots, len(tiles)))


def at_zoom_image(img, zoom, origin):
    """Does this capture of DIAScreen's window (top-left at screen `origin`) show the page at `zoom` %?
    Beyond the page's right edge (ORIGIN.x + 1024*zoom) is the canvas grey; just inside it is the page or
    whatever covers it (white page, or e.g. a full-page element), never that grey."""
    edge = ORIGIN[0] + int(1024 * zoom / 100)
    y = ORIGIN[1] + 100 - origin[1]
    if not 20 <= edge + 20 - origin[0] < img.width:
        return False

    def canvas(p):
        return all(abs(c - CANVAS_GREY) <= 3 for c in p)
    return canvas(img.getpixel((edge + 20 - origin[0], y))) and not canvas(img.getpixel((edge - 20 - origin[0], y)))


# -- window helpers -----------------------------------------------------------------------------------------
def capture(h):
    """Image of window h (even if partly covered), with its screen top-left."""
    r = wt.RECT()
    u32.GetWindowRect(h, ctypes.byref(r))
    W, H = r.right - r.left, r.bottom - r.top
    hdc = u32.GetWindowDC(h)
    mdc = g32.CreateCompatibleDC(hdc)
    bmp = g32.CreateCompatibleBitmap(hdc, W, H)
    g32.SelectObject(mdc, bmp)
    u32.PrintWindow(h, mdc, 2)

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                    ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                    ("biSizeImage", wt.DWORD), ("a", ctypes.c_long), ("b", ctypes.c_long),
                    ("c", wt.DWORD), ("d", wt.DWORD)]
    bi = BIH(ctypes.sizeof(BIH), W, -H, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(W * H * 4)
    g32.GetDIBits(mdc, bmp, 0, H, buf, ctypes.byref(bi), 0)
    img = Image.frombuffer("RGBA", (W, H), buf, "raw", "BGRA", 0, 1).convert("RGB")
    g32.DeleteObject(bmp)
    g32.DeleteDC(mdc)
    u32.ReleaseDC(h, hdc)
    return img, (r.left, r.top)


def _getpos():
    p = wt.POINT()
    u32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def pause(seconds, getpos=_getpos, setpos=None, step=0.08, reach=12):
    """Wait, moving the mouse a little left and right (the user's sign that a run still uses the mouse),
    then put it back where it was. It never clicks. The time is scaled by --pace (pace.py)."""
    pause_until(lambda: None, scaled(seconds), getpos, setpos, step, reach)


def pause_until(ready, seconds, getpos=_getpos, setpos=None, step=0.08, reach=12):
    """pause(), but go on as soon as ready() gives something truthy, and return that (else ready()'s last
    result after `seconds`, which --pace does not shorten: it is the old fixed wait)."""
    setpos = setpos or (lambda x, y: u32.SetCursorPos(int(x), int(y)))
    x, y = getpos()
    end, n, got = time.monotonic() + seconds, 0, None
    try:
        while True:
            n += 1
            setpos(x + (reach if n % 2 else -reach), y)
            time.sleep(step)
            got = ready()
            if got or time.monotonic() >= end:
                break
    finally:
        setpos(x, y)
    return got


def pane_find(b, control_type, pred):
    """Controls inside DIAScreen's Properties pane (Builder.pane_find: no whole-window search)."""
    if hasattr(b, "pane_find"):
        return b.pane_find(control_type, pred)
    return [c for c in b.w.descendants(control_type=control_type) if pred(c)]


def in_front(b, *allowed):
    """Is DIAScreen (or one of `allowed`, e.g. its picker) the window in front? The drawing view, once it has
    keyboard focus, is the foreground window itself: a child of DIAScreen's, so its root counts too."""
    fg = u32.GetForegroundWindow()
    return fg in (b.w.handle, *allowed) or u32.GetAncestor(fg, 2) in (b.w.handle, *allowed)


def front(b, *allowed):
    """Stop unless DIAScreen (or one of `allowed`, e.g. its picker) is the window in front."""
    if not in_front(b, *allowed):
        raise Stop("DIAScreen is no longer the window in front (another window was clicked)")


def at_zoom(b, zoom, log=None):
    img, origin = capture(b.w.handle)
    ok = at_zoom_image(img, zoom, origin)
    if log:
        print(f"  [zoom {'unchanged' if ok else 'CHANGED'}] {log}")
        if not ok:
            img.save(HERE / f"zoom_changed_{log.replace(' ', '_')}.png")
    return ok


def knob_x(img, origin):
    """Screen x of the zoom slider knob's centre, or None."""
    y = SLIDER_TOP - origin[1]
    dark = [sum(img.getpixel((x - origin[0], y))[:3]) < 360 for x in range(SLIDER_X0, SLIDER_X1)]
    run = 0
    for i, d in enumerate(dark + [False]):
        if d:
            run += 1
            continue
        if 7 <= run <= 11:
            return SLIDER_X0 + i - (run + 1) // 2
        run = 0
    return None


def page_zoom(img, origin):
    """The zoom DIAScreen shows now, from where the page ends and the canvas grey starts (None if not seen)."""
    y = ORIGIN[1] + 100 - origin[1]
    xs = range(ORIGIN[0] + 50 - origin[0], img.width - 12)

    def canvas(x):
        return all(abs(c - CANVAS_GREY) <= 3 for c in img.getpixel((x, y))[:3])
    for x in xs:
        if all(canvas(x + k) for k in range(10)):
            return (x + origin[0] - ORIGIN[0]) * 100 / 1024
    return None


def drag_x(x0, x1, y):
    from pywinauto import mouse
    mouse.press(button="left", coords=(x0, y))
    for k in range(1, 6):
        mouse.move(coords=(x0 + (x1 - x0) * k // 5, y))
        time.sleep(0.05)
    mouse.release(button="left", coords=(x1, y))


def reset_zoom(b, zoom, tries=4):
    """Set the editor zoom by dragging the status-bar slider knob, measure the result from the page edge and
    correct (the +/- buttons lag and queue up). Stops if another window comes in front. True when at `zoom`."""
    for _ in range(tries):
        front(b)                                 # the drag is at a fixed place: never into another window
        img, origin = capture(b.w.handle)
        if at_zoom_image(img, zoom, origin):
            return True
        k = knob_x(img, origin)
        if k is None:
            raise Stop("zoom slider knob not found in the status bar (DIAScreen not maximised?)")
        now = page_zoom(img, origin)
        target = k + (zoom - now) / PCT_PER_PX if now else KNOB_AT_55 + (zoom - 55) / PCT_PER_PX
        target = round(min(max(target, SLIDER_X0 + 4), SLIDER_X1 - 4))
        if now is None and abs(target - k) <= 1:
            # shortcut: above ~75 % the page edge is off screen, so the zoom is set by calibration, not checked
            print(f"  [zoom] about {zoom} % (knob at {k}); page edge not visible, not checked")
            return False
        drag_x(k, target, SLIDER_Y)
        pause(1.5)
    return at_zoom(b, zoom, "after zoom reset")


def back_to_code():
    from pywinauto import Desktop
    code = [x for x in Desktop(backend="win32").windows(visible_only=True)
            if "Visual Studio Code" in x.window_text()]
    if code:
        code[0].set_focus()


# -- the picture picker -------------------------------------------------------------------------------------
def _thumb(img, origin, rect):
    """The picture inside a tile/slot (inner area, without the rounded frame), shrunk to compare."""
    pad = 14
    box = (rect.left - origin[0] + pad, rect.top - origin[1] + pad,
           rect.right - origin[0] - pad, rect.bottom - origin[1] - pad)
    return img.crop(box).resize((24, 24))


def _differ(a, c):
    pa, pc = list(a.getdata()), list(c.getdata())
    return sum(abs(x - y) for p, q in zip(pa, pc) for x, y in zip(p, q)) / (len(pa) * 3)


def _top_handles(pid):
    from pywinauto import Desktop
    return {w.handle for w in Desktop(backend="win32").windows(process=pid)}


def _picker_window(pid, before):
    from pywinauto import Desktop
    for w in Desktop(backend="win32").windows(process=pid, visible_only=True):
        if w.handle not in before and w.class_name() == "#32770":
            return Desktop(backend="uia").window(handle=w.handle)
    return None


def _value_cell(b, prop, rows):
    _, e = b.find_row(prop, 0, rows)
    if e is None:
        raise Stop(f"no '{prop}' row in its Properties")
    rr = e.rectangle()
    return rr, (rr.left + (rr.right - rr.left) * 3 // 4, (rr.top + rr.bottom) // 2)


def open_picker(b, rows):
    """Click the Picture Name value, then its '...' button; return the picker (UIA window)."""
    _, at = _value_cell(b, "Picture Name", rows)
    front(b)
    b.click_at(*at)
    dots = pause_until(lambda: pane_find(b, "Button", lambda c: c.window_text() == "..."), 0.8)
    if not dots:
        raise Stop("the Picture Name '...' button didn't appear")
    before = _top_handles(b.w.process_id())
    front(b)
    dots[0].click_input()
    for _ in range(20):
        pause(0.3)
        pk = _picker_window(b.w.process_id(), before)
        if pk:
            pause(1.0)
            return pk
    raise Stop("the picture picker didn't open")


def _cancel(pk, why):
    try:
        pk.descendants(control_type="Button")[-1].invoke()
    except Exception:
        fg = u32.GetForegroundWindow()
        if fg == pk.handle or u32.GetAncestor(fg, 2) == pk.handle:   # ESC only ever goes to the picker
            from pywinauto.keyboard import send_keys
            send_keys("{ESC}")
        else:
            raise Stop(f"{why}; the picture picker is still open: press its Cancel") from None
    pause(0.6)
    raise Stop(f"cancelled the picture picker: {why}")


def shows_tile(d, others):
    """Slot vs tile colour difference `d` is small enough. (The other tiles aren't compared: a pressed picture
    can look like the normal one at thumbnail size, and Picture Name is read back for every state anyway.)"""
    return d < 12


def is_open(names, node="Private"):
    """Is `node` open, i.e. are names listed after it (its banks)? `names` in the tree's order. DIAScreen's
    tree reports no open/closed state, and the picker remembers Private open from the last time: clicking
    its arrow then closed it (seen 2026-12-05)."""
    return node in names and names.index(node) < len(names) - 1


def find_in_tree(items, name, scroll, limit=40):
    """{name: item} of the tree, scrolling (scroll()) until `name` shows, the names stop changing (the
    bottom), or `limit` scrolls. The picker's tree lists only the names in view (seen 2026-12-05: banks after
    'MODE TOGGLE WASH' were missing). Returns every name seen, for the error message."""
    seen = dict(items())
    last = None
    for _ in range(limit):
        if name in seen:
            break
        now = items()
        if last is not None and set(now) == last:
            break
        last = set(now)
        scroll()
        now = items()
        seen.update(now)
        if name in now:                          # return the live item in view, not an old one
            seen[name] = now[name]
    return seen


def _open_bank(b, pk, bank):
    """Private > bank, clicked for real; return (tiles, slots)."""
    ph = pk.handle
    tree = pk.descendants(control_type="Tree")[0]

    def items():
        return {t.window_text(): t for t in tree.descendants(control_type="TreeItem")}
    it = items()
    if bank not in it and "Private" in it:
        try:
            it["Private"].iface_expand_collapse.Expand()
        except Exception:
            pass
        pause(0.8)
        it = items()
    if bank not in it and "Private" in it and not is_open(list(it)):   # the arrow left of it
        pr = it["Private"].rectangle()
        front(b, ph)
        b.click_at(pr.left - 11, (pr.top + pr.bottom) // 2)
        pause(1.0)
        it = items()
    if bank not in it and "Private" in it:              # lower down the list: only names in view are listed
        def scroll():
            r = tree.rectangle()
            front(b, ph)
            from pywinauto import mouse
            mouse.scroll(coords=((r.left + r.right) // 2, (r.top + r.bottom) // 2), wheel_dist=-3)
            pause(0.4)
        it = find_in_tree(items, bank, scroll)
    if bank not in it:
        _cancel(pk, f"bank '{bank}' is not under Private (the tree shows {', '.join(it)})")
    try:
        it[bank].iface_scroll_item.ScrollIntoView()
    except Exception:
        pass
    pause(0.4)
    front(b, ph)
    it[bank].click_input()                              # a real click loads the bank's pictures
    for _ in range(20):
        pause(0.3)
        if pk.descendants(control_type="List")[0].children():
            break
    pause(0.5)
    lists = pk.descendants(control_type="List")
    return lists[0].children(), lists[1].children()


def _show_tile(b, pk, tile):
    """Scroll a tile that is below the visible list (under the taskbar) into view: UIA ScrollIntoView does
    nothing in this picker (2026-11-25), so turn the mouse wheel over the tile list, one notch at a time."""
    from pywinauto import mouse
    lst = pk.descendants(control_type="List")[0].rectangle()
    top = lst.top
    for _ in range(15):
        r = tile.rectangle()
        if r.top >= top and r.bottom <= TILE_BOTTOM:
            return
        front(b, pk.handle)
        mouse.scroll(coords=((lst.left + lst.right) // 2, min(lst.bottom, TILE_BOTTOM) - 40),
                     wheel_dist=-1 if r.bottom > TILE_BOTTOM else 1)
        pause(0.4)
    _cancel(pk, "a tile below the visible part of the picker couldn't be scrolled into view")


def set_pictures(b, rows, bank, tiles, bank_size=None):
    """Picture Name of the selected element: state n <- tile tiles[n] of Private/<bank> (None = leave that
    slot). Checks each slot shows its tile (colour match) before OK; on any failure the picker is cancelled
    and Stop raised. Returns the states that had a picture but no slot (see fit_states)."""
    pk = open_picker(b, rows)
    ph = pk.handle
    tl, slots = _open_bank(b, pk, bank)
    print(f"  bank {bank}: {len(tl)} pictures, {len(slots)} state slots")
    if bank_size is not None and len(tl) != bank_size:
        _cancel(pk, f"bank {bank} has {len(tl)} pictures but the import list has {bank_size}: "
                    "import exactly the listed files, in order")
    try:
        tiles, dropped = fit_states(tiles, len(slots))
    except Stop as ex:
        _cancel(pk, str(ex))
    given = [t for t in tiles if t is not None]
    if not given:
        _cancel(pk, "no picture for any of the element's state slots")
    if max(given) >= len(tl):
        _cancel(pk, f"tile {max(given)} doesn't exist (the bank has {len(tl)})")
    try:
        for state, ti in enumerate(tiles):
            if ti is None:
                continue
            front(b, ph)
            slots[state].click_input()
            pause(0.5)
            _show_tile(b, pk, tl[ti])
            front(b, ph)
            tl[ti].double_click_input()
            pause(0.8)
    except Stop as ex:                       # e.g. another window was clicked: don't leave the picker open
        if str(ex).startswith("cancelled the picture picker"):
            raise                            # _show_tile already cancelled it
        _cancel(pk, str(ex))
    img, origin = capture(ph)
    for state, ti in enumerate(tiles):
        if ti is None:
            continue
        slot = _thumb(img, origin, slots[state].rectangle())
        d = _differ(slot, _thumb(img, origin, tl[ti].rectangle()))
        others = [_differ(slot, _thumb(img, origin, tl[o].rectangle())) for o in given if o != ti]
        if not shows_tile(d, others):
            img.save(HERE / "set_pictures_check.png")
            _cancel(pk, f"state {state} doesn't show tile {ti} (difference {d:.1f}, see set_pictures_check.png)")
    try:
        pk.descendants(control_type="Button")[0].invoke()
    except Exception:
        r = pk.descendants(control_type="Button")[0].rectangle()
        front(b, ph)
        b.click_at((r.left + r.right) // 2, r.top + 8)
    for _ in range(10):
        pause(0.3)
        if not u32.IsWindow(ph) or not u32.IsWindowVisible(ph):
            break
    else:
        raise Stop("the picture picker is still open after OK")
    pause(0.6)
    return dropped


def state_arrows(r):
    """(up, down) click points of the state box's spin arrows, from the box's rectangle."""
    x = r.right - 7
    return (x, r.top + 6), (x, r.bottom - 6)


def _state_box(b):
    dd = b.dropdown().rectangle()
    boxes = pane_find(b, "Edit", lambda c: abs(c.rectangle().top - dd.top) < 8 and c.rectangle().left >= dd.right - 4)
    if not boxes:
        raise Stop("the state box right of the Properties dropdown wasn't found")
    return boxes[0].rectangle()


def show_state(b, state, states=2):
    """Switch the Properties pane to `state` with the state box's arrows (its number isn't readable, so go
    down to 0 first: the box stops at 0)."""
    up, down = state_arrows(_state_box(b))
    for xy in [down] * states + [up] * state:
        front(b)
        b.click_at(*xy)
        pause(0.3)
    pause(0.4)


def picture_name(b, rows, state=0, states=2):
    """The Picture Name row's text for `state` (e.g. 'Private/E09_x.svg'). The row shows the state chosen in
    the state box (after the picker that is the last state, seen 2026-11-25); it is put back to 0."""
    show_state(b, state, states)
    got = b.value_of("Picture Name", 0, rows)
    if state:
        show_state(b, 0, states)
    return got


def close_list(b):
    """Esc an open dropdown, only while DIAScreen is in front (else Windows closes it on the focus loss, and
    an Esc would go to the other program). True if Esc was sent."""
    from pywinauto.keyboard import send_keys
    if not in_front(b):
        return False
    send_keys("{ESC}")
    pause(0.4)
    return True


def choose_screen(b, rows, prop, value):
    """Goto Screen's target: its value cell has a '...' button that opens the Screen Selection dialog (a list
    of '<n> - <name>' entries, OK / Cancel; seen 2026-12-01). Pick `value` there; return the value read back."""
    rr, at = _value_cell(b, prop, rows)
    front(b)
    b.click_at(rr.left + 40, at[1])                 # select the row: its '...' button appears
    dots = pause_until(lambda: pane_find(b, "Button", lambda c: c.window_text() == "..."
                                         and rr.top - 3 <= c.rectangle().top <= rr.bottom), 0.6)
    if not dots:
        raise Stop(f"the {prop} '...' button didn't appear")
    front(b)
    dots[0].click_input()
    dlg = None
    for _ in range(20):
        pause(0.3)
        dlg = next((c for c in b.w.children() if c.window_text() == "Screen Selection"), None)
        if dlg:
            break
    if dlg is None:
        raise Stop("the Screen Selection dialog didn't open")
    item = next((c for c in dlg.descendants(control_type="ListItem") if c.window_text() == value), None)
    if item is None:
        names = [c.window_text() for c in dlg.descendants(control_type="ListItem")]
        next(c for c in dlg.descendants(control_type="Button") if c.window_text() == "Cancel").click_input()
        raise Stop(f"screen '{value}' is not in the Screen Selection list ({', '.join(names)})")
    item.click_input()
    pause(0.4)
    next(c for c in dlg.descendants(control_type="Button") if c.window_text() == "OK").click_input()
    pause(0.8)
    got = b.value_of(prop, 0, rows)
    if (got or "").lower() != value.lower():
        raise Stop(f"{prop} didn't change to {value} (shows {got})")
    return got


def choose(b, rows, prop, value):
    """Pick `value` in the dropdown row `prop` the way a person does (arrow, then the entry); return the
    value read back. Never ComboBox.select(): that zooms the canvas."""
    from pywinauto import Desktop
    rr, at = _value_cell(b, prop, rows)
    combo = []
    for _ in (1, 2):
        front(b)
        b.click_at(*at)
        combo = pause_until(lambda: pane_find(b, "ComboBox", lambda c: rr.top - 3 <= c.rectangle().top <= rr.bottom
                                              and c.rectangle().left > rr.left + 100), 0.6)
        if combo:
            break
    if not combo:
        raise Stop(f"clicking the {prop} value opened no dropdown")
    cr = combo[0].rectangle()
    front(b)
    b.click_at(cr.right - 8, (cr.top + cr.bottom) // 2)
    try:                                         # the list is open: close it on any stop
        entry = None
        for _ in range(10):
            pause(0.3)
            entry = next((li for li in Desktop(backend="uia").window(handle=b.w.handle).descendants(
                control_type="ListItem") if li.window_text() == value
                and li.rectangle().top >= cr.bottom - 2 and li.rectangle().left >= cr.left - 5), None)
            if entry:
                break
        if entry is None:
            raise Stop(f"the {prop} list didn't show '{value}'")
        er = entry.rectangle()
        front(b)
    except Stop:
        close_list(b)
        raise
    b.click_at((er.left + er.right) // 2, (er.top + er.bottom) // 2)
    pause(0.7)
    b.dismiss()
    got = b.value_of(prop, 0, rows)
    if (got or "").lower() != value.lower():
        raise Stop(f"{prop} didn't change to {value} (shows {got})")
    return got


def send_to_back(b, at=None):
    """General tab > Order > Send to Back for the selected element (or the one under screen point `at`).
    The caller checks it worked (e.g. clicking an element that was under it now selects that element)."""
    from draw_buttons import select_at
    if at is not None:
        front(b)
        select_at(*at)
        pause(0.8)
    if not b.selected_id():
        raise Stop(f"nothing got selected at {at}")
    print(f"  selected {b.selected()}")
    tab = [c for c in b.w.descendants(control_type="TabItem") if c.window_text() == "General"]
    if tab:
        front(b)
        tab[0].click_input()
        pause(0.6)
    order = [c for c in b.w.descendants() if c.window_text() == "Order"
             and c.element_info.control_type in ("Button", "SplitButton", "MenuItem")]
    if not order:
        raise Stop("no 'Order' button on the General tab")
    front(b)
    order[0].click_input()
    pause(0.8)
    # The menu ("Order Elements": Bring to Front, Send to Back, Bring Forward, Send Backward; seen 2026-11-25)
    # exposes no names to UIA: click Send to Back by its place under the Order button.
    r = order[0].rectangle()
    front(b)
    b.click_at(r.left + SEND_TO_BACK[0], r.bottom + SEND_TO_BACK[1])
    pause(0.8)
    tab = [c for c in b.w.descendants(control_type="TabItem") if c.window_text() == "Elements"]
    if tab:                                   # drawing works from the Elements tab
        front(b)
        tab[0].click_input()
        pause(0.5)
    return "Send to Back"
