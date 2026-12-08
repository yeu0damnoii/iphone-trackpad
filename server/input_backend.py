"""
input_backend.py - picks the right "hands" for the computer the server runs on.

The rest of the server only talks to this file. On a Mac it uses mouse.py and
keyboard.py (Quartz); on Windows it uses windows_input.py (pynput). Both offer
the same function names, so ws_server.py does not care which OS it runs on.

It also defines "actions": jobs that exist on both systems but have different
shortcuts, such as Mission Control (Mac) / Task View (Windows). The phone only
says WHAT it wants ("mission_control"); this file decides HOW on this OS.
"""
import sys

if sys.platform == "darwin":
    from mouse import (BACKEND, move_cursor, drag_move, click, right_click, scroll,
                       mouse_down, mouse_up, open_notification_center)
    from keyboard import press_key, media_key

    OS_NAME = "mac"

    # OS-neutral action -> the macOS shortcut (key, modifiers)
    _SHORTCUTS = {
        "mission_control": ("up", ["ctrl"]),
        "app_expose": ("down", ["ctrl"]),
        "space_left": ("left", ["ctrl"]),
        "space_right": ("right", ["ctrl"]),
        "show_desktop": ("f11", []),
        "zoom_in": ("equal", ["meta"]),
        "zoom_out": ("minus", ["meta"]),
        "back": ("lbracket", ["meta"]),
        "forward": ("rbracket", ["meta"]),
        "look_up": ("d", ["ctrl", "meta"]),
        "spotlight": ("space", ["meta"]),
        "lock_screen": ("q", ["ctrl", "meta"]),
        "screenshot": ("5", ["shift", "meta"]),   # the screenshot toolbar
        "start_menu": ("space", ["meta"]),        # Windows key tapped alone: Spotlight is the closest
        # display_switch has no Mac shortcut, so it is ignored
    }

    def run_action(name):
        """Do an OS-neutral action the Mac way. Unknown names are ignored."""
        if name == "notification_center":
            open_notification_center()          # no shortcut on macOS: click the clock
            return
        shortcut = _SHORTCUTS.get(name)
        if shortcut:
            press_key(*shortcut)

elif sys.platform == "win32":
    from windows_input import (move_cursor, drag_move, click, right_click, scroll,
                               mouse_down, mouse_up, press_key, media_key, run_action)

    OS_NAME = "windows"
    BACKEND = "pynput"

else:
    raise SystemExit("iPhone Trackpad runs on macOS or Windows only.")

__all__ = ["OS_NAME", "BACKEND", "move_cursor", "drag_move", "click", "right_click", "scroll",
           "mouse_down", "mouse_up", "press_key", "media_key", "run_action"]
