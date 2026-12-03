"""
ws_server.py - the live channel between the phone and the Mac.

The phone sends small JSON messages, for example {"type": "move", "dx": 3.5, "dy": -1}.
This server checks every message (never trust data from the network) and turns it
into an input event. input_backend.py picks the Mac or the Windows way to do that.

Security: the FIRST message on every connection must be the PIN,
{"type": "auth", "pin": "123456"}. Until the PIN is right, nothing else is accepted.

Normally started by start.py. On its own:  python3 ws_server.py
"""
import asyncio
import functools
import hmac
import json
import math
import secrets
import time
from pathlib import Path

import websockets

from input_backend import (OS_NAME, move_cursor, drag_move, click, right_click, scroll,
                           mouse_down, mouse_up, press_key, media_key, run_action)

PORT = 8765
MAX_DELTA = 500   # ignore any single movement bigger than this (broken or malicious data)
DEBUG = True      # print every message except the many small move/scroll/drag ones

# ---------------- PIN ----------------
PIN_FILE = Path.home() / ".iphone-trackpad-pin"   # in your home folder, NOT in the repo,
                                                   # so it can never end up on GitHub
AUTH_TIMEOUT = 30   # seconds a phone has to send the PIN after connecting
MAX_TRIES = 5       # this many wrong PINs in a row from one device...
LOCK_SECONDS = 60   # ...locks that device out for this long
_failures = {}      # ip -> wrong tries in a row
_locked_until = {}  # ip -> time.monotonic() when its lock ends


def load_or_create_pin(new=False):
    """
    Read the saved PIN, or make a new random 6-digit one.
    The PIN is kept between restarts, so each phone only enters it once
    (like pairing a Bluetooth device). new=True makes a fresh PIN, which
    "un-pairs" every phone.
    """
    if not new and PIN_FILE.exists():
        pin = PIN_FILE.read_text().strip()
        if len(pin) == 6 and pin.isdigit():
            return pin
    pin = f"{secrets.randbelow(10**6):06d}"   # secrets = randomness that is safe for passwords
    PIN_FILE.write_text(pin + "\n")
    PIN_FILE.chmod(0o600)                       # only your user account can read the file
    return pin


async def _reply(websocket, obj):
    await websocket.send(json.dumps(obj))


async def authenticate(websocket, pin):
    """Wait for the PIN message. Return True only if the PIN is right."""
    ip = websocket.remote_address[0]
    now = time.monotonic()
    if _locked_until.get(ip, 0) > now:
        await _reply(websocket, {"type": "auth_locked", "seconds": int(_locked_until[ip] - now) + 1})
        return False

    try:
        first = await asyncio.wait_for(websocket.recv(), timeout=AUTH_TIMEOUT)
        msg = json.loads(first)
    except (asyncio.TimeoutError, ValueError):
        return False
    sent = msg.get("pin") if isinstance(msg, dict) and msg.get("type") == "auth" else None

    # compare_digest takes the same time whether the first digit or the last one is
    # wrong, so an attacker cannot guess the PIN digit by digit from the timing.
    if isinstance(sent, str) and hmac.compare_digest(sent.encode(), pin.encode()):
        _failures.pop(ip, None)
        # Tell the phone which OS it controls, so it can show the matching keyboard
        await _reply(websocket, {"type": "auth_ok", "os": OS_NAME})
        return True

    tries = _failures.get(ip, 0) + 1
    if tries >= MAX_TRIES:
        _locked_until[ip] = now + LOCK_SECONDS
        tries = 0
        print(f"Too many wrong PINs from {ip}: locked out for {LOCK_SECONDS} s")
    _failures[ip] = tries
    await asyncio.sleep(1)          # every wrong guess costs 1 second
    await _reply(websocket, {"type": "auth_fail"})
    return False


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


async def handler(websocket, pin):
    """Runs once for every phone that connects. Each loop turn = one message."""
    ip = websocket.remote_address[0]
    authed = False
    dragging = False   # True while the left button is held by a 3-finger drag
    try:
        if not await authenticate(websocket, pin):
            print("Rejected (no or wrong PIN):", ip)
            return                          # returning closes the connection
        authed = True
        print("Phone connected:", ip)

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
            elif kind == "action":
                name = msg.get("name")
                if isinstance(name, str):
                    run_action(name)              # unknown names are ignored inside
            elif kind == "notification_center":   # older pages sent this on its own
                run_action("notification_center")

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
        if authed:
            print("Phone disconnected:", ip)


async def serve(pin, port=PORT):
    """Run the WebSocket server forever."""
    # functools.partial "pre-fills" pin=..., because websockets only passes the connection.
    handler_with_pin = functools.partial(handler, pin=pin)
    # compression=None: messages are tiny, compressing each one only adds delay.
    # max_size=4096: refuse huge messages (input validation).
    async with websockets.serve(handler_with_pin, "0.0.0.0", port,
                                compression=None, max_size=4096):
        await asyncio.Future()              # run forever


if __name__ == "__main__":
    the_pin = load_or_create_pin()
    print(f"WebSocket server on port {PORT} ({OS_NAME}). PIN: {the_pin}   (Ctrl+C to stop)")
    asyncio.run(serve(the_pin))