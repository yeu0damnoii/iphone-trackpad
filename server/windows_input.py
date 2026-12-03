"""
windows_input.py - the Windows version of mouse.py + keyboard.py.

It uses pynput, a library that sends input through Windows' SendInput API, the
same road a real mouse and keyboard driver takes. The function names match
mouse.py and keyboard.py, so ws_server.py works the same way on both systems.

Limits (Windows rules, not bugs):
- A normal program cannot control a window that runs "as administrator"
  (Task Manager, installers) unless this server also runs as administrator.
- Windows has no key for screen brightness, so the brightness keys do nothing.
"""
import ctypes
import math
import time

from pynput.keyboard import Controller as KeyboardController, Key, KeyCode
from pynput.mouse import Button, Controller as MouseController

_mouse = MouseController()
_keyboard = KeyboardController()
_user32 = ctypes.windll.user32

# ---------------- Tuning (change these, then restart the server) ----------------
SPEED = 1.0          # base speed: 1.0 means 1 phone pixel = 1 screen pixel
ACCEL = 0.1          # extra speed when the finger moves fast
MAX_FACTOR = 4.0     # upper limit for the speed multiplier
PX_PER_NOTCH = 40    # finger pixels for one mouse-wheel notch (smaller = faster scrolling)
SCROLL_SIGN = 1      # flip to -1 if scrolling goes the wrong way
RESYNC_AFTER = 0.15  # seconds without phone movement before we re-read the real cursor position

# ---------------- Internal state ----------------
_pos = None          # where WE think the cursor is, as floats (keeps sub-pixel movement)
_last_move = 0.0
_wheel_rem_x = 0.0   # leftover fractions of a wheel step (see scroll())
_wheel_rem_y = 0.0


# =========================== Mouse ===========================

def _screen_bounds():
    """The whole desktop across all monitors, as (left, y0, right, bottom)."""
    left = _user32.GetSystemMetrics(76)     # SM_XVIRTUALSCREEN
    y0 = _user32.GetSystemMetrics(77)       # SM_YVIRTUALSCREEN
    width = _user32.GetSystemMetrics(78)    # SM_CXVIRTUALSCREEN
    height = _user32.GetSystemMetrics(79)   # SM_CYVIRTUALSCREEN
    return left, y0, left + width - 1, y0 + height - 1


def _current_position():
    """Our own copy of the cursor position while moving (same idea as mouse.py)."""
    global _pos
    if _pos is None or time.monotonic() - _last_move > RESYNC_AFTER:
        _pos = _mouse.position
    return _pos


def apply_acceleration(dx, dy):
    """A fast finger gets a bigger multiplier, a slow finger stays precise."""
    magnitude = math.hypot(dx, dy)
    factor = SPEED * min(1 + ACCEL * magnitude, MAX_FACTOR)
    return dx * factor, dy * factor


def _move(dx, dy):
    global _pos, _last_move
    x, y = _current_position()
    dx, dy = apply_acceleration(dx, dy)
    left, y0, right, bottom = _screen_bounds()
    x = max(left, min(x + dx, right))
    y = max(y0, min(y + dy, bottom))
    _pos = (x, y)
    _last_move = time.monotonic()
    _mouse.position = (round(x), round(y))


def move_cursor(dx, dy):
    """1 finger: move the cursor."""
    _move(dx, dy)


def drag_move(dx, dy):
    """3 fingers: move while the left button is held. On Windows a drag is just
    a normal move while the button is down, so no special event type is needed."""
    _move(dx, dy)


def click(count=1):
    """
    Left click. Windows itself turns two quick clicks in the same place into a
    double click, so the second tap (count=2) only needs to be one more click.
    """
    _mouse.click(Button.left, 1)


def right_click():
    _mouse.click(Button.right, 1)


def mouse_down():
    _mouse.press(Button.left)


def mouse_up():
    _mouse.release(Button.left)


def scroll(dx, dy):
    """
    2 fingers: scroll, with natural scrolling (the page follows the fingers).
    pynput counts in wheel notches; Windows accepts parts of a notch in steps of
    1/120, so we keep the leftover for next time, like mouse.py does.
    """
    global _wheel_rem_x, _wheel_rem_y
    notches_y = dy / PX_PER_NOTCH * SCROLL_SIGN + _wheel_rem_y
    notches_x = -dx / PX_PER_NOTCH * SCROLL_SIGN + _wheel_rem_x
    whole_y = int(notches_y * 120)
    whole_x = int(notches_x * 120)
    _wheel_rem_y = notches_y - whole_y / 120
    _wheel_rem_x = notches_x - whole_x / 120
    if whole_x or whole_y:
        _mouse.scroll(whole_x / 120, whole_y / 120)


# =========================== Keyboard ===========================

# Windows virtual-key codes for the symbol keys (US layout positions)
_SYMBOL_VK = {
    "grave": 0xC0, "minus": 0xBD, "equal": 0xBB, "lbracket": 0xDB, "rbracket": 0xDD,
    "backslash": 0xDC, "semicolon": 0xBA, "quote": 0xDE, "comma": 0xBC,
    "period": 0xBE, "slash": 0xBF,
}

KEYS = {
    # letters and digits: their virtual-key code is the upper-case character code
    **{c: KeyCode.from_vk(ord(c.upper())) for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
    **{name: KeyCode.from_vk(vk) for name, vk in _SYMBOL_VK.items()},
    "space": Key.space, "return": Key.enter, "tab": Key.tab, "esc": Key.esc,
    "delete": Key.backspace,            # "delete" = delete to the left, like the Mac key
    "forwarddelete": Key.delete,
    "left": Key.left, "right": Key.right, "up": Key.up, "down": Key.down,
    "home": Key.home, "end": Key.end, "pageup": Key.page_up, "pagedown": Key.page_down,
    "insert": Key.insert, "printscreen": Key.print_screen,
    **{f"f{i}": getattr(Key, f"f{i}") for i in range(1, 13)},
}

# "meta" is the Windows key (Command on a Mac). "cmd"/"opt" are the Mac layout's names.
MODS = {
    "shift": Key.shift, "ctrl": Key.ctrl,
    "alt": Key.alt, "opt": Key.alt,
    "meta": Key.cmd, "cmd": Key.cmd,
}

MEDIA = {
    "volume_up": Key.media_volume_up, "volume_down": Key.media_volume_down,
    "mute": Key.media_volume_mute, "play": Key.media_play_pause,
    "next": Key.media_next, "previous": Key.media_previous,
    # brightness_up / brightness_down: no key on Windows, so they are ignored
}


def press_key(name, mods=()):
    """Press one key while holding the modifiers, then let go of everything."""
    key = KEYS.get(name)
    if key is None:
        return                          # unknown key name: ignore it (input validation)
    held = []
    for m in mods:
        mod_key = MODS.get(m)
        if mod_key is not None and mod_key not in held:
            held.append(mod_key)
    for mod_key in held:
        _keyboard.press(mod_key)
    try:
        _keyboard.press(key)
        _keyboard.release(key)
    finally:
        for mod_key in reversed(held):  # always let go, so no modifier can stick
            _keyboard.release(mod_key)


def media_key(name):
    key = MEDIA.get(name)
    if key is not None:
        _keyboard.press(key)
        _keyboard.release(key)


# =========================== Actions ===========================

# OS-neutral action -> the Windows shortcut that does that job
_SHORTCUTS = {
    "mission_control": ("tab", ["meta"]),        # Task View
    "app_expose": ("d", ["meta"]),               # Windows: swipe down = show desktop
    "space_left": ("left", ["ctrl", "meta"]),    # previous virtual desktop
    "space_right": ("right", ["ctrl", "meta"]),  # next virtual desktop
    "show_desktop": ("d", ["meta"]),
    "zoom_in": ("equal", ["ctrl"]),
    "zoom_out": ("minus", ["ctrl"]),
    "back": ("left", ["alt"]),
    "forward": ("right", ["alt"]),
    "notification_center": ("n", ["meta"]),     # Windows 11 (Windows 10 uses Win+A)
    "spotlight": ("s", ["meta"]),                # Windows Search
    "screenshot": ("printscreen", []),           # Snipping Tool on Windows 11
    "display_switch": ("p", ["meta"]),           # Project: choose a second screen
    # look_up has no Windows equivalent, so it is ignored
}


def run_action(name):
    """Do an OS-neutral action the Windows way. Unknown names are ignored."""
    if name == "lock_screen":
        # Windows refuses a fake Win+L, so ask Windows to lock directly
        _user32.LockWorkStation()
        return
    if name == "start_menu":
        # the Windows key tapped on its own opens Start
        _keyboard.press(Key.cmd)
        _keyboard.release(Key.cmd)
        return
    shortcut = _SHORTCUTS.get(name)
    if shortcut:
        press_key(*shortcut)
