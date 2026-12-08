"""
mouse.py - controls the Mac pointer: move, click, right click, scroll, drag.

How it works: every function builds a Quartz CGEvent (a "fake" input event)
and posts it at the HID level, so macOS treats it exactly like input from a
real trackpad or mouse.
"""
import math
import os
import time

# PyObjC's Quartz module when it loads; otherwise (for example on macOS 10.15, where
# PyObjC fails with "Symbol not found") our own ctypes version with the same names.
# TRACKPAD_BACKEND=ctypes forces the ctypes version, to test it on a newer Mac.
try:
    if os.environ.get("TRACKPAD_BACKEND") == "ctypes":
        raise ImportError("ctypes backend requested")
    from Quartz import (
        CGEventCreate,
        CGEventGetLocation,
        CGEventCreateMouseEvent,
        CGEventCreateScrollWheelEvent,
        CGEventSetIntegerValueField,
        CGEventSetFlags,
        CGEventPost,
        CGMainDisplayID,
        CGDisplayBounds,
        kCGHIDEventTap,
        kCGEventMouseMoved,
        kCGEventLeftMouseDown,
        kCGEventLeftMouseUp,
        kCGEventLeftMouseDragged,
        kCGEventRightMouseDown,
        kCGEventRightMouseUp,
        kCGMouseButtonLeft,
        kCGMouseButtonRight,
        kCGMouseEventClickState,
        kCGScrollEventUnitPixel,
    )
    BACKEND = "PyObjC"
except (ImportError, OSError):
    from quartz_ctypes import (
        CGEventCreate,
        CGEventGetLocation,
        CGEventCreateMouseEvent,
        CGEventCreateScrollWheelEvent,
        CGEventSetIntegerValueField,
        CGEventSetFlags,
        CGEventPost,
        CGMainDisplayID,
        CGDisplayBounds,
        kCGHIDEventTap,
        kCGEventMouseMoved,
        kCGEventLeftMouseDown,
        kCGEventLeftMouseUp,
        kCGEventLeftMouseDragged,
        kCGEventRightMouseDown,
        kCGEventRightMouseUp,
        kCGMouseButtonLeft,
        kCGMouseButtonRight,
        kCGMouseEventClickState,
        kCGScrollEventUnitPixel,
    )
    BACKEND = "ctypes"

# ---------------- Tuning (change these, then restart the server) ----------------
SPEED = 1.0          # base speed: 1.0 means 1 phone pixel = 1 Mac point
ACCEL = 0.1          # extra speed when the finger moves fast (pointer acceleration)
MAX_FACTOR = 4.0     # upper limit for the multiplier, so a flick never "teleports" the cursor
SCROLL_SPEED = 1.5   # scroll multiplier
SCROLL_SIGN = 1      # flip to -1 if the scroll direction feels wrong
RESYNC_AFTER = 0.15  # seconds without phone movement before we re-read the real cursor position

# ---------------- Internal state ----------------
_pos = None          # where WE think the cursor is, as floats. None = ask macOS.
_last_move = 0.0     # time of our last move (time.monotonic())
_scroll_rem_x = 0.0  # leftover fractions of a scroll pixel (see scroll())
_scroll_rem_y = 0.0


def _post(event):
    """
    Send an event into macOS, as if it came from real hardware.
    Flags are set to 0 on purpose: a modifier left over from an earlier shortcut
    (e.g. Control from Ctrl+Left) must never ride along, because on a Mac
    Control + click = right click, and Control + scroll = zoom.
    """
    CGEventSetFlags(event, 0)
    CGEventPost(kCGHIDEventTap, event)


def get_cursor_position():
    """Ask macOS where the cursor is right now. Returns (x, y)."""
    loc = CGEventGetLocation(CGEventCreate(None))
    return loc.x, loc.y


def _current_position():
    """
    Where the cursor is, from our point of view.

    Why not always ask macOS? Posted events are handled a few milliseconds later.
    When Wi-Fi delivers several messages at once, we post a move and ask
    "where is the cursor?" straight away, and macOS can still answer with the
    OLD position. The next move then starts from the wrong place and part of the
    movement is lost, which feels jerky. So while the phone is moving the cursor
    we trust our own copy (_pos), and only re-read the real position after a short
    pause (in case you used the Mac's own trackpad in between).
    """
    global _pos
    if _pos is None or time.monotonic() - _last_move > RESYNC_AFTER:
        _pos = get_cursor_position()
    return _pos


def _clamp_to_main_display(x, y):
    """Keep (x, y) inside the main display so the cursor cannot leave the screen."""
    bounds = CGDisplayBounds(CGMainDisplayID())
    left, top = bounds.origin.x, bounds.origin.y
    right = left + bounds.size.width - 1
    bottom = top + bounds.size.height - 1
    return max(left, min(x, right)), max(top, min(y, bottom))


def apply_acceleration(dx, dy):
    """
    Pointer acceleration: a fast finger gets a bigger multiplier, a slow finger
    stays precise. The phone sends one message per screen frame (about 16 ms),
    so the length of (dx, dy) is a good stand-in for finger speed.
    """
    magnitude = math.hypot(dx, dy)
    factor = SPEED * min(1 + ACCEL * magnitude, MAX_FACTOR)
    return dx * factor, dy * factor


def _move(dx, dy, event_type):
    """Shared code for a normal move and a drag move."""
    global _pos, _last_move
    x, y = _current_position()
    dx, dy = apply_acceleration(dx, dy)
    x, y = _clamp_to_main_display(x + dx, y + dy)
    _pos = (x, y)
    _last_move = time.monotonic()
    _post(CGEventCreateMouseEvent(None, event_type, (x, y), kCGMouseButtonLeft))


def move_cursor(dx, dy):
    """1 finger: move the cursor (no button held)."""
    _move(dx, dy, kCGEventMouseMoved)


def drag_move(dx, dy):
    """
    3 fingers: move while the left button is held.
    macOS needs the 'Dragged' event type here. With a plain 'Moved' event it would
    think the button is up, so it would not select text or move windows.
    """
    _move(dx, dy, kCGEventLeftMouseDragged)


def click(count=1):
    """Left click at the cursor. count=2 makes it a double click."""
    pos = _current_position()
    down = CGEventCreateMouseEvent(None, kCGEventLeftMouseDown, pos, kCGMouseButtonLeft)
    up = CGEventCreateMouseEvent(None, kCGEventLeftMouseUp, pos, kCGMouseButtonLeft)
    # The click state tells apps "this is click number N in a row" (2 = double click).
    CGEventSetIntegerValueField(down, kCGMouseEventClickState, count)
    CGEventSetIntegerValueField(up, kCGMouseEventClickState, count)
    _post(down)
    _post(up)


def right_click():
    """2-finger tap: right click. No click state needed (there is no right double click)."""
    pos = _current_position()
    _post(CGEventCreateMouseEvent(None, kCGEventRightMouseDown, pos, kCGMouseButtonRight))
    _post(CGEventCreateMouseEvent(None, kCGEventRightMouseUp, pos, kCGMouseButtonRight))


def mouse_down():
    """Start of a 3-finger drag: press and HOLD the left button."""
    pos = _current_position()
    _post(CGEventCreateMouseEvent(None, kCGEventLeftMouseDown, pos, kCGMouseButtonLeft))


def mouse_up():
    """End of a 3-finger drag: release the left button."""
    pos = _current_position()
    _post(CGEventCreateMouseEvent(None, kCGEventLeftMouseUp, pos, kCGMouseButtonLeft))


def open_notification_center():
    """
    Workaround for "swipe left from the right edge with 2 fingers".
    macOS has no shortcut for Notification Center, but clicking the date and time
    (always the last item on the right of the menu bar) opens it.
    So: jump to the clock, click, then put the cursor back where it was.
    """
    global _pos, _last_move
    old = _current_position()
    bounds = CGDisplayBounds(CGMainDisplayID())
    clock = (bounds.origin.x + bounds.size.width - 30, bounds.origin.y + 10)
    _post(CGEventCreateMouseEvent(None, kCGEventMouseMoved, clock, kCGMouseButtonLeft))
    _post(CGEventCreateMouseEvent(None, kCGEventLeftMouseDown, clock, kCGMouseButtonLeft))
    _post(CGEventCreateMouseEvent(None, kCGEventLeftMouseUp, clock, kCGMouseButtonLeft))
    _post(CGEventCreateMouseEvent(None, kCGEventMouseMoved, old, kCGMouseButtonLeft))
    _pos = old
    _last_move = time.monotonic()


def scroll(dx, dy):
    """
    2 fingers: scroll. A scroll event only accepts whole numbers, so we keep the
    leftover fraction for next time (like keeping the change in a till).
    Without this, slow scrolling (0.4 px per frame) would round to 0 and be lost.
    """
    global _scroll_rem_x, _scroll_rem_y
    total_x = dx * SCROLL_SPEED * SCROLL_SIGN + _scroll_rem_x
    total_y = dy * SCROLL_SPEED * SCROLL_SIGN + _scroll_rem_y
    whole_x, whole_y = int(total_x), int(total_y)
    _scroll_rem_x, _scroll_rem_y = total_x - whole_x, total_y - whole_y
    if whole_x == 0 and whole_y == 0:
        return
    # 2 wheels: wheel 1 = vertical (y), wheel 2 = horizontal (x). Note the order.
    _post(CGEventCreateScrollWheelEvent(None, kCGScrollEventUnitPixel, 2, whole_y, whole_x))


if __name__ == "__main__":
    # Quick manual test: python3 mouse.py -> the cursor should jump to the right.
    print("before:", get_cursor_position())
    move_cursor(50, 0)
    time.sleep(0.1)
    print("after: ", get_cursor_position())