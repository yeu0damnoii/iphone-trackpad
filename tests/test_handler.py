"""Message handling: each valid message reaches the right backend function, nothing else does."""
import asyncio
import math

from conftest import CALLS, FakeWebSocket
import ws_server

PIN = "123456"
AUTH = {"type": "auth", "pin": PIN}


def handle(messages, **kwargs):
    asyncio.run(ws_server.handler(FakeWebSocket(messages, **kwargs), pin=PIN))
    return CALLS


def test_trackpad_messages_reach_the_backend():
    calls = handle([AUTH,
                    {"type": "move", "dx": 3, "dy": 4},
                    {"type": "click", "count": 2},
                    {"type": "rightclick"},
                    {"type": "scroll", "dx": 0, "dy": 5}])
    assert calls == [("move_cursor", (3, 4)), ("click", (2,)),
                     ("right_click", ()), ("scroll", (0, 5))]


def test_any_click_count_other_than_two_is_a_single_click():
    calls = handle([AUTH, {"type": "click", "count": 3}, {"type": "click"}])
    assert calls == [("click", (1,)), ("click", (1,))]


def test_broken_or_huge_movements_are_ignored():
    calls = handle([AUTH,
                    {"type": "move", "dx": math.nan, "dy": 0},
                    {"type": "move", "dx": 10_000, "dy": 0},
                    {"type": "scroll", "dx": "up", "dy": 0},
                    "not json",
                    ["a", "list"]])
    assert calls == []


def test_nothing_happens_without_the_right_pin(no_wait):
    calls = handle([{"type": "auth", "pin": "000000"}, {"type": "move", "dx": 5, "dy": 5}])
    assert calls == []


def test_keyboard_messages_reach_the_backend():
    calls = handle([AUTH,
                    {"type": "key", "name": "c", "mods": ["meta", 7]},
                    {"type": "key", "name": 5},
                    {"type": "media", "name": "volume_up"},
                    {"type": "action", "name": "mission_control"}])
    assert calls == [("press_key", ("c", ["meta"])),
                     ("media_key", ("volume_up",)),
                     ("run_action", ("mission_control",))]


def test_three_finger_drag_presses_moves_and_releases():
    calls = handle([AUTH,
                    {"type": "dragstart"},
                    {"type": "dragstart"},          # a repeat must not press twice
                    {"type": "drag", "dx": 2, "dy": 1},
                    {"type": "dragend"}])
    assert calls == [("mouse_down", ()), ("drag_move", (2, 1)), ("mouse_up", ())]


def test_drag_without_dragstart_does_nothing():
    calls = handle([AUTH, {"type": "drag", "dx": 2, "dy": 1}, {"type": "dragend"}])
    assert calls == []


def test_button_is_released_if_the_phone_disconnects_mid_drag():
    # Without this, a Wi-Fi drop during a drag would leave the mouse button held down.
    calls = handle([AUTH, {"type": "dragstart"}, {"type": "drag", "dx": 1, "dy": 1}],
                   drop_at_end=True)
    assert calls[-1] == ("mouse_up", ())
