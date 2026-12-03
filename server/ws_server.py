"""
ws_server.py - the live channel between the phone and the Mac.

The phone sends small JSON messages, for example {"type": "move", "dx": 3.5, "dy": -1}.
This server checks every message (never trust data from the network) and turns it
into a Mac input event using mouse.py and keyboard.py.

Run:  cd ~/Desktop/iphone-trackpad/server && python3 ws_server.py
"""
import asyncio
import json
import math

import websockets

from mouse import (move_cursor, drag_move, click, right_click, scroll,
                   mouse_down, mouse_up, open_notification_center)
from keyboard import press_key, media_key

PORT = 8765
MAX_DELTA = 500   # ignore any single movement bigger than this (broken or malicious data)
DEBUG = True      # print every message except the many small move/scroll/drag ones


def read_delta(msg):
    """
    Return (dx, dy) if both are normal, finite numbers, otherwise None.
    Careful: json.loads accepts NaN and Infinity, and True/False count as int in Python.
    """
    dx, dy = msg.get("dx"), msg.get("dy")
    for v in (dx, dy):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return None
        if not math.isfinite(v) or abs(v) > MAX_DELTA:
            return None
    return dx, dy


def read_mods(msg):
    """Return the modifier list (e.g. ["cmd", "shift"]), keeping only strings."""
    mods = msg.get("mods", [])
    if not isinstance(mods, list):
        return []
    return [m for m in mods if isinstance(m, str)]


async def handler(websocket):
    """Runs once for every phone that connects. Each loop turn = one message."""
    print("Phone connected:", websocket.remote_address[0])
    dragging = False   # True while the left button is held by a 3-finger drag
    try:
        async for message in websocket:
            try:
                msg = json.loads(message)
            except ValueError:
                continue                    # not JSON: ignore it
            if not isinstance(msg, dict):
                continue
            kind = msg.get("type")
            if DEBUG and kind not in ("move", "scroll", "drag"):
                print("got:", msg)          # shows whether a button/gesture reached the Mac

            # ---- trackpad ----
            if kind == "move":
                delta = read_delta(msg)
                if delta is not None:
                    move_cursor(*delta)
            elif kind == "click":
                click(2 if msg.get("count") == 2 else 1)
            elif kind == "rightclick":
                right_click()
            elif kind == "scroll":
                delta = read_delta(msg)
                if delta is not None:
                    scroll(*delta)
            elif kind == "dragstart":
                if not dragging:
                    mouse_down()
                    dragging = True
            elif kind == "drag":
                delta = read_delta(msg)
                if dragging and delta is not None:
                    drag_move(*delta)
            elif kind == "dragend":
                if dragging:
                    mouse_up()
                    dragging = False
            elif kind == "notification_center":
                open_notification_center()

            # ---- keyboard ----
            elif kind == "key":
                name = msg.get("name")
                if isinstance(name, str):
                    press_key(name, read_mods(msg))   # unknown names are ignored inside
            elif kind == "media":
                name = msg.get("name")
                if isinstance(name, str):
                    media_key(name)
    except websockets.exceptions.ConnectionClosed:
        pass                                # Wi-Fi dropped: not an error, just stop
    finally:
        # If the phone disconnects mid-drag, release the button so the Mac is not stuck.
        if dragging:
            mouse_up()
        print("Phone disconnected")


async def main():
    # compression=None: messages are tiny, compressing each one only adds delay.
    # max_size=4096: refuse huge messages (input validation).
    async with websockets.serve(handler, "0.0.0.0", PORT, compression=None, max_size=4096):
        print(f"WebSocket server on port {PORT}. Ctrl+C to stop.")
        await asyncio.Future()              # run forever


if __name__ == "__main__":
    asyncio.run(main())