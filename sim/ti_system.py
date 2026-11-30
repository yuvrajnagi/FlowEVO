"""Desktop TI-84 Evo `ti_system` simulator with thread-safe deterministic key queue.

Supports both:
- Interactive Tkinter GUI (worker thread blocks in `wait_key()` while GUI pushes keys).
- Headless automated testing (`push_keys([...])`, zero-delay `sleep()`, deterministic queue).
"""

import queue
import sys
import threading
import time

# Resolve single shared ti_draw module whether imported as `ti_system` or `sim.ti_system`
_ti_draw = sys.modules.get("ti_draw") or sys.modules.get("sim.ti_draw")
if _ti_draw is None:
    if __package__:
        from . import ti_draw as _ti_draw
    else:
        import ti_draw as _ti_draw
sys.modules.setdefault("ti_draw", _ti_draw)
if __package__:
    sys.modules.setdefault(__package__ + ".ti_draw", _ti_draw)
sys.modules.setdefault("ti_system", sys.modules[__name__])

_lock = threading.RLock()
_key_queue = queue.Queue()
_lists = {}
_values = {}
_strings = {}
_disp_rows = {}
_escape_flag = False
_headless = False
_stop_on_empty = False
_aborted = False
_wait_key_hook = None


class SimulatorAbort(BaseException):
    """Raised internally to cleanly unwind a running calculator script on reset/close."""


class HeadlessQueueEmpty(StopIteration):
    """Raised by `wait_key()` in headless stop-on-empty mode when no more scripted keys remain."""


# --- Simulator control helpers ---

def reset(headless=None):
    """Reset key queue, storage variables/lists, escape flag, and console rows."""
    global _escape_flag, _aborted, _stop_on_empty, _headless, _wait_key_hook
    with _lock:
        while not _key_queue.empty():
            try:
                _key_queue.get_nowait()
            except queue.Empty:
                break
        _lists.clear()
        _values.clear()
        _strings.clear()
        _disp_rows.clear()
        _escape_flag = False
        _aborted = False
        _stop_on_empty = False
        _wait_key_hook = None
        if headless is not None:
            _headless = bool(headless)


def set_headless(flag=True):
    """Enable/disable headless mode (disables `sleep()` delays)."""
    global _headless
    with _lock:
        _headless = bool(flag)


def is_headless():
    with _lock:
        return _headless


def set_stop_on_empty(flag=True):
    """When True, `wait_key()` raises `HeadlessQueueEmpty` instead of blocking on an empty queue."""
    global _stop_on_empty
    with _lock:
        _stop_on_empty = bool(flag)


def set_wait_key_hook(fn):
    """Optional hook `fn()` invoked each time `wait_key()` is called (useful for scripted captures)."""
    global _wait_key_hook
    with _lock:
        _wait_key_hook = fn


def abort():
    """Unblock any pending `wait_key()` call with `SimulatorAbort`."""
    global _aborted
    with _lock:
        _aborted = True
    _key_queue.put(_ABORT_SENTINEL)


_ABORT_SENTINEL = object()


def push_key(key):
    """Enqueue a single key token (canonical string or TI integer code)."""
    global _escape_flag
    if key in ("on", "esc", "escape", "quit"):
        with _lock:
            _escape_flag = True
    _key_queue.put(key)


def push_keys(keys):
    """Enqueue a sequence of keys (or a single key string)."""
    if isinstance(keys, (str, int)):
        push_key(keys)
        return
    for k in keys:
        push_key(k)


def clear_keys():
    """Discard any queued keys."""
    while not _key_queue.empty():
        try:
            _key_queue.get_nowait()
        except queue.Empty:
            break


def pending_keys():
    """Return approximate number of queued keys."""
    return _key_queue.qsize()


def set_escape(flag=True):
    global _escape_flag
    with _lock:
        _escape_flag = bool(flag)


def get_disp_rows():
    """Return a copy of the row->text dictionary written via `disp_at()`."""
    with _lock:
        return dict(_disp_rows)


# --- TI-Python `ti_system` public API ---

def wait_key():
    """Block until a key arrives in the queue and return it."""
    with _lock:
        hook = _wait_key_hook
    if hook is not None:
        hook()
    while True:
        with _lock:
            if _aborted:
                raise SimulatorAbort("Simulator aborted")
            stop_empty = _stop_on_empty
        if stop_empty:
            try:
                item = _key_queue.get_nowait()
            except queue.Empty:
                raise HeadlessQueueEmpty("No more scripted keys in queue")
        else:
            try:
                item = _key_queue.get(timeout=0.05)
            except queue.Empty:
                continue
        if item is _ABORT_SENTINEL:
            raise SimulatorAbort("Simulator aborted")
        return item


def get_key(wait=0):
    """Non-blocking key poll returning '' when empty, or blocking if `wait` is truthy."""
    if wait:
        return wait_key()
    with _lock:
        if _aborted:
            raise SimulatorAbort("Simulator aborted")
    try:
        item = _key_queue.get_nowait()
    except queue.Empty:
        return ""
    if item is _ABORT_SENTINEL:
        raise SimulatorAbort("Simulator aborted")
    return item


def escape():
    """Return True if an escape/break key ('on'/'esc'/'quit') was triggered."""
    with _lock:
        return _escape_flag


def disp_clr():
    """Clear the text console and framebuffer."""
    with _lock:
        _disp_rows.clear()
    _ti_draw.clear()


def disp_at(row, text, align="left"):
    """Display text on 1-based console row (1..13) aligned left/center/right."""
    r = max(1, min(15, int(row)))
    s = str(text)
    al = str(align).lower()
    with _lock:
        _disp_rows[r] = s
    w, _ = _ti_draw.measure_text(s, size=11)
    y = (r - 1) * 18 + 4
    if al == "center":
        x = max(2, (320 - w) // 2)
    elif al == "right":
        x = max(2, 316 - w)
    else:
        x = 4
    _ti_draw.set_color(255, 255, 255)
    _ti_draw.fill_rect(0, y - 2, 320, 17)
    _ti_draw.set_color(0, 0, 0)
    _ti_draw.draw_text(x, y, s)


def disp_wait():
    """Wait until 'clear' or 'enter' is pressed (no-op if headless queue is empty)."""
    while True:
        try:
            k = wait_key()
        except HeadlessQueueEmpty:
            return
        if k in ("clear", "enter", "esc", "quit", 9, 5):
            return


def sleep(sec):
    """Sleep `sec` seconds in interactive mode; immediate no-op in headless mode."""
    with _lock:
        if _headless:
            return
    if sec and sec > 0:
        end = time.monotonic() + float(sec)
        while time.monotonic() < end:
            with _lock:
                if _aborted:
                    raise SimulatorAbort("Simulator aborted")
            rem = end - time.monotonic()
            if rem > 0:
                time.sleep(min(0.05, rem))


def store_list(name, lst):
    """Store a numeric/value list under `name` (e.g. '1'..'6' or 'L1'..'L6')."""
    key = str(name)
    with _lock:
        _lists[key] = list(lst)


def recall_list(name):
    """Recall a stored list by `name` (returns [] if not yet stored)."""
    key = str(name)
    with _lock:
        return list(_lists.get(key, []))


def store_value(name, val):
    """Store a scalar value under `name`."""
    key = str(name)
    with _lock:
        _values[key] = val


def recall_value(name):
    """Recall a scalar value under `name` (defaults to 0.0 if not yet stored)."""
    key = str(name)
    with _lock:
        return _values.get(key, 0.0)


def store_str(name, val):
    """Store a string under `name`."""
    key = str(name)
    with _lock:
        _strings[key] = str(val)


def recall_str(name):
    """Recall a string under `name` (defaults to '')."""
    key = str(name)
    with _lock:
        return _strings.get(key, "")


def get_platform():
    return "TI-84 Evo"


def get_time_ms():
    return int(time.monotonic() * 1000)


def read_rgb(x, y):
    """Read (r, g, b) pixel from the visible framebuffer."""
    img = _ti_draw.get_framebuffer_image()
    ix, iy = int(x), int(y)
    if 0 <= ix < _ti_draw.SCREEN_W and 0 <= iy < _ti_draw.SCREEN_H:
        return img.getpixel((ix, iy))
    return (0, 0, 0)
