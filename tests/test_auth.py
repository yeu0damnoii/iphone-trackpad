"""PIN check: the first message must be the right PIN, and guessing is slow and limited."""
import asyncio

from conftest import FakeWebSocket
import ws_server

PIN = "123456"


def auth(pin):
    return {"type": "auth", "pin": pin}


def run(coro):
    return asyncio.run(coro)


def test_right_pin_is_accepted_and_the_phone_learns_the_os():
    ws = FakeWebSocket([auth(PIN)])
    assert run(ws_server.authenticate(ws, PIN)) is True
    assert ws.sent == [{"type": "auth_ok", "os": "mac"}]


def test_wrong_pin_is_rejected(no_wait):
    ws = FakeWebSocket([auth("000000")])
    assert run(ws_server.authenticate(ws, PIN)) is False
    assert ws.sent == [{"type": "auth_fail"}]


def test_pin_must_be_text_not_a_number(no_wait):
    ws = FakeWebSocket([auth(123456)])
    assert run(ws_server.authenticate(ws, PIN)) is False


def test_first_message_must_be_the_pin(no_wait):
    ws = FakeWebSocket([{"type": "move", "dx": 1, "dy": 1}])
    assert run(ws_server.authenticate(ws, PIN)) is False


def test_garbage_first_message_is_rejected():
    ws = FakeWebSocket(["this is not json"])
    assert run(ws_server.authenticate(ws, PIN)) is False


def test_silent_phone_times_out(monkeypatch):
    monkeypatch.setattr(ws_server, "AUTH_TIMEOUT", 0.05)
    ws = FakeWebSocket([])
    assert run(ws_server.authenticate(ws, PIN)) is False


def test_five_wrong_pins_lock_the_device_out(no_wait):
    for _ in range(ws_server.MAX_TRIES):
        run(ws_server.authenticate(FakeWebSocket([auth("999999")]), PIN))
    # now even the right PIN is refused until the lock ends
    ws = FakeWebSocket([auth(PIN)])
    assert run(ws_server.authenticate(ws, PIN)) is False
    assert ws.sent[0]["type"] == "auth_locked"
    assert 0 < ws.sent[0]["seconds"] <= ws_server.LOCK_SECONDS + 1


def test_lockout_only_affects_the_guessing_device(no_wait):
    for _ in range(ws_server.MAX_TRIES):
        run(ws_server.authenticate(FakeWebSocket([auth("999999")], ip="10.0.0.66"), PIN))
    ws = FakeWebSocket([auth(PIN)], ip="10.0.0.7")
    assert run(ws_server.authenticate(ws, PIN)) is True


def test_a_right_pin_resets_the_wrong_guess_count(no_wait):
    for _ in range(ws_server.MAX_TRIES - 1):
        run(ws_server.authenticate(FakeWebSocket([auth("999999")]), PIN))
    run(ws_server.authenticate(FakeWebSocket([auth(PIN)]), PIN))
    assert run(ws_server.authenticate(FakeWebSocket([auth("999999")]), PIN)) is False
    assert run(ws_server.authenticate(FakeWebSocket([auth(PIN)]), PIN)) is True   # not locked
