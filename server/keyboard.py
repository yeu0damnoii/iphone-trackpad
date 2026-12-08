"""
keyboard.py - fake key presses (with modifiers) and media keys on the Mac.

Two kinds of keys:
1. Normal keys (letters, arrows, F-keys...): we send a *key code*, the number of a
   physical key. macOS turns it into a character using the Mac's own input source.
   So if the Mac is set to Vietnamese (Telex), typing from the phone is Vietnamese too.
2. Media keys (volume, play/pause, brightness): on a Mac these are not normal keys.
   They are "system defined" events, so we build them with AppKit's NSEvent.
   (AppKit comes with pyobjc-framework-Quartz, nothing new to install.)

Like mouse.py, this uses PyObjC when it loads, and quartz_ctypes.py otherwise
(for example on macOS 10.15). TRACKPAD_BACKEND=ctypes forces the ctypes version.
"""
import os

try:
    if os.environ.get("TRACKPAD_BACKEND") == "ctypes":
        raise ImportError("ctypes backend requested")
    from AppKit import NSEvent
    from Quartz import (
        CGEventCreateKeyboardEvent,
        CGEventSetFlags,
        CGEventSetType,
        CGEventPost,
        kCGEventFlagsChanged,
        kCGHIDEventTap,
        kCGEventFlagMaskShift,
        kCGEventFlagMaskControl,
        kCGEventFlagMaskAlternate,
        kCGEventFlagMaskCommand,
        kCGEventFlagMaskSecondaryFn,
        kCGEventFlagMaskNumericPad,
    )
    BACKEND = "PyObjC"

    def _post_aux_key(key, state):
        """One media key event, built with NSEvent (see media_key below)."""
        event = NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(
            NX_SYSDEFINED, (0, 0), state << 8, 0, 0, None, NX_SUBTYPE_AUX_KEY,
            (key << 16) | (state << 8), -1,
        )
        CGEventPost(kCGHIDEventTap, event.CGEvent())

except (ImportError, OSError):
    from quartz_ctypes import (
        CGEventCreateKeyboardEvent,
        CGEventSetFlags,
        CGEventSetType,
        CGEventPost,
        kCGEventFlagsChanged,
        kCGHIDEventTap,
        kCGEventFlagMaskShift,
        kCGEventFlagMaskControl,
        kCGEventFlagMaskAlternate,
        kCGEventFlagMaskCommand,
        kCGEventFlagMaskSecondaryFn,
        kCGEventFlagMaskNumericPad,
        post_aux_key as _post_aux_key,
    )
    BACKEND = "ctypes"

# macOS virtual key codes (ABC / US layout). A key code is a POSITION on the keyboard,
# not a letter: code 0 means "the key where A is printed".
KEYCODES = {
    # letters
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9,
    "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "o": 31, "u": 32,
    "i": 34, "p": 35, "l": 37, "j": 38, "k": 40, "n": 45, "m": 46,
    # number row
    "1": 18, "2": 19, "3": 20, "4": 21, "5": 23, "6": 22, "7": 26, "8": 28, "9": 25, "0": 29,
    # symbol keys (Shift gives the upper symbol, e.g. Shift + "1" = "!")
    "grave": 50, "minus": 27, "equal": 24, "lbracket": 33, "rbracket": 30,
    "backslash": 42, "semicolon": 41, "quote": 39, "comma": 43, "period": 47, "slash": 44,
    # editing and navigation
    "space": 49, "return": 36, "tab": 48, "delete": 51, "forwarddelete": 117, "esc": 53,
    "left": 123, "right": 124, "down": 125, "up": 126,
    "home": 115, "end": 119, "pageup": 116, "pagedown": 121,
    "insert": 114,                        # the Mac "Help" key sits where Insert is
    # function keys
    "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97,
    "f7": 98, "f8": 100, "f9": 101, "f10": 109, "f11": 103, "f12": 111,
}

# Modifier name (sent by the phone) -> flag bit inside the key event.
# "alt" and "meta" are the OS-neutral names: meta = Command here, the Windows key on
# Windows. "opt" and "cmd" are kept so older pages still work.
MOD_FLAGS = {
    "shift": kCGEventFlagMaskShift,
    "ctrl": kCGEventFlagMaskControl,
    "alt": kCGEventFlagMaskAlternate,
    "opt": kCGEventFlagMaskAlternate,
    "meta": kCGEventFlagMaskCommand,
    "cmd": kCGEventFlagMaskCommand,
}

# On a real Mac keyboard these keys always carry a hidden "fn" flag, and the arrows
# also carry a "numeric pad" flag. macOS shortcuts such as Control + Left (switch
# Space) are registered WITH those flags, so we copy them, or the shortcut won't match.
ARROW_KEYS = {"left", "right", "up", "down"}
FN_FLAG_KEYS = ARROW_KEYS | {"home", "end", "pageup", "pagedown", "forwarddelete", "insert"} \
    | {f"f{i}" for i in range(1, 13)}

# Media key name -> macOS "NX_KEYTYPE" number
MEDIA_KEYS = {
    "volume_up": 0, "volume_down": 1,
    "brightness_up": 2, "brightness_down": 3,
    "mute": 7, "play": 16, "next": 17, "previous": 18,
}
NX_SYSDEFINED = 14        # event type "system defined" (NSEventTypeSystemDefined)
NX_SUBTYPE_AUX_KEY = 8    # subtype used for media keys


def _flags_for(name, mods):
    """Combine the modifier names into one number of flag bits."""
    flags = 0
    for m in mods:
        flags |= MOD_FLAGS.get(m, 0)      # unknown names add nothing
    if name in FN_FLAG_KEYS:
        flags |= kCGEventFlagMaskSecondaryFn
    if name in ARROW_KEYS:
        flags |= kCGEventFlagMaskNumericPad
    return flags


def _release_modifiers():
    """
    Tell macOS that no modifier key is held any more (a "flags changed" event
    with no flags, like letting go of Control on a real keyboard).
    Without it, Control from Ctrl+Left could stay "on" and turn the next
    click into a right click.
    """
    event = CGEventCreateKeyboardEvent(None, 59, False)   # 59 = Control key
    CGEventSetType(event, kCGEventFlagsChanged)
    CGEventSetFlags(event, 0)
    CGEventPost(kCGHIDEventTap, event)


def press_key(name, mods=()):
    """Press and release one key. Example: press_key("c", ["cmd"]) = Cmd+C."""
    code = KEYCODES.get(name)
    if code is None:
        return                            # unknown key name: ignore it (input validation)
    flags = _flags_for(name, mods)
    for is_down in (True, False):         # one key press = key down, then key up
        event = CGEventCreateKeyboardEvent(None, code, is_down)
        CGEventSetFlags(event, flags)     # always set, so an old modifier can never "stick"
        CGEventPost(kCGHIDEventTap, event)
    if mods:
        _release_modifiers()              # a shortcut was used: let go of its modifiers


def media_key(name):
    """Press a media key: volume, mute, play/pause, next/previous, brightness."""
    key = MEDIA_KEYS.get(name)
    if key is None:
        return
    for state in (0xA, 0xB):              # 0xA = key down, 0xB = key up
        _post_aux_key(key, state)


if __name__ == "__main__":
    # Manual test: python3 keyboard.py, then click into a text box within 3 seconds.
    import time
    time.sleep(3)
    for ch in "hello":
        press_key(ch)
    press_key("1", ["shift"])             # should type "!"