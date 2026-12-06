"""
Shared test setup.

The real input backend moves the mouse and presses keys, and it only loads on macOS
or Windows. The tests swap it for a fake that just records what it was asked to do,
so they run anywhere (including GitHub Actions on Linux) and never touch your cursor.
"""
import json
import sys
import types
from pathlib import Path

import pytest

SERVER_DIR = Path(__file__).resolve().parent.parent / "server"
sys.path.insert(0, str(SERVER_DIR))

CALLS = []   # every call to the fake backend lands here as (function name, args)


def _recorder(name):
    def record(*args):
        CALLS.append((name, args))
    return record


fake_backend = types.ModuleType("input_backend")
fake_backend.OS_NAME = "mac"
for _name in ["move_cursor", "drag_move", "click", "right_click", "scroll",
              "mouse_down", "mouse_up", "press_key", "media_key", "run_action"]:
    setattr(fake_backend, _name, _recorder(_name))
sys.modules["input_backend"] = fake_backend   # must happen before ws_server is imported

import ws_server  # noqa: E402  (imported after the fake backend on purpose)


class FakeWebSocket:
    """Just enough of a websockets connection for ws_server: recv, send and async for."""

    def __init__(self, messages, ip="192.168.1.50", drop_at_end=False):
        self.remote_address = (ip, 50000)
        self._incoming = [m if isinstance(m, str) else json.dumps(m) for m in messages]
        self._drop_at_end = drop_at_end
        self.sent = []

    async def recv(self):
        if not self._incoming:
            import asyncio
            await asyncio.Event().wait()      # nothing arrives: wait forever
        return self._incoming.pop(0)

    async def send(self, data):
        self.sent.append(json.loads(data))

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._incoming:
            return self._incoming.pop(0)
        if self._drop_at_end:                 # Wi-Fi drops instead of a clean close
            from websockets.exceptions import ConnectionClosedError
            raise ConnectionClosedError(None, None)
        raise StopAsyncIteration


@pytest.fixture(autouse=True)
def clean_state():
    """Every test starts with no recorded calls and no remembered wrong PINs."""
    CALLS.clear()
    ws_server._failures.clear()
    ws_server._locked_until.clear()
    yield
    CALLS.clear()


@pytest.fixture
def no_wait(monkeypatch):
    """Skip the 1-second penalty after a wrong PIN so the tests stay fast."""
    async def instant(_seconds):
        return None
    monkeypatch.setattr(ws_server.asyncio, "sleep", instant)
