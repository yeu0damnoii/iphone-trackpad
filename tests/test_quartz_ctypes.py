"""
Tests for quartz_ctypes.py, the CoreGraphics backend used when PyObjC does not
load (for example on macOS 10.15 Catalina).

Each test builds an event and reads it back, which proves that ctypes passes the
values in the right C types. Nothing is ever posted, so the tests never move the
mouse or press a key. They run on macOS only (the macOS job on GitHub Actions).
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="needs macOS")

SERVER_DIR = Path(__file__).resolve().parent.parent / "server"


@pytest.fixture(scope="module")
def q():
    import quartz_ctypes
    return quartz_ctypes


def test_cursor_position_and_main_display(q):
    location = q.CGEventGetLocation(q.CGEventCreate(None))
    assert isinstance(location.x, float) and isinstance(location.y, float)
    bounds = q.CGDisplayBounds(q.CGMainDisplayID())
    assert bounds.size.width >= 0 and bounds.size.height >= 0


def test_mouse_event_keeps_type_position_and_click_state(q):
    event = q.CGEventCreateMouseEvent(None, q.kCGEventLeftMouseDown, (12.5, 34.0),
                                      q.kCGMouseButtonLeft)
    q.CGEventSetIntegerValueField(event, q.kCGMouseEventClickState, 2)
    assert q.CGEventGetType(event) == q.kCGEventLeftMouseDown
    location = q.CGEventGetLocation(event)
    assert (location.x, location.y) == (12.5, 34.0)
    assert q.CGEventGetIntegerValueField(event, q.kCGMouseEventClickState) == 2


def test_scroll_event_carries_both_wheels(q):
    event = q.CGEventCreateScrollWheelEvent(None, q.kCGScrollEventUnitPixel, 2, -7, 3)
    assert q.CGEventGetType(event) == q.kCGEventScrollWheel
    assert q.CGEventGetIntegerValueField(event, q.kCGScrollWheelEventPointDeltaAxis1) == -7
    assert q.CGEventGetIntegerValueField(event, q.kCGScrollWheelEventPointDeltaAxis2) == 3


def test_keyboard_event_keeps_keycode_flags_and_type(q):
    event = q.CGEventCreateKeyboardEvent(None, 8, True)        # 8 = the C key
    q.CGEventSetFlags(event, q.kCGEventFlagMaskCommand)
    assert q.CGEventGetType(event) == q.kCGEventKeyDown
    assert q.CGEventGetIntegerValueField(event, q.kCGKeyboardEventKeycode) == 8
    assert q.CGEventGetFlags(event) & q.kCGEventFlagMaskCommand
    q.CGEventSetType(event, q.kCGEventFlagsChanged)
    assert q.CGEventGetType(event) == q.kCGEventFlagsChanged


def test_media_key_event_is_system_defined(q):
    assert q.post_aux_key(0, 0xA, post=False) == q.NX_SYSDEFINED   # 0 = volume up


def test_constants_match_pyobjc(q):
    Quartz = pytest.importorskip("Quartz")
    for name in (n for n in dir(q) if n.startswith("kCG")):
        assert getattr(q, name) == getattr(Quartz, name), name


def _backends(extra_env):
    """Import mouse.py and keyboard.py in a fresh Python and report their backends."""
    result = subprocess.run(
        [sys.executable, "-c", "import mouse, keyboard; print(mouse.BACKEND, keyboard.BACKEND)"],
        cwd=SERVER_DIR, env={**os.environ, **extra_env},
        capture_output=True, text=True, check=True)
    return result.stdout.strip()


def test_ctypes_backend_can_be_forced():
    assert _backends({"TRACKPAD_BACKEND": "ctypes"}) == "ctypes ctypes"


def test_pyobjc_is_used_when_it_loads():
    pytest.importorskip("Quartz")
    env = {k: v for k, v in os.environ.items() if k != "TRACKPAD_BACKEND"}
    result = subprocess.run(
        [sys.executable, "-c", "import mouse, keyboard; print(mouse.BACKEND, keyboard.BACKEND)"],
        cwd=SERVER_DIR, env=env, capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "PyObjC PyObjC"
