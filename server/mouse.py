from Quartz import(
    CGEventCreate, 
    CGEventGetLocation, 
    CGEventCreateMouseEvent,
    CGEventPost, 
    kCGEventMouseMoved, 
    kCGHIDEventTap, 
    kCGMouseButtonLeft,
    CGMainDisplayID, 
    CGDisplayPixelsWide, 
    CGDisplayPixelsHigh,
    CGEventSetIntegerValueField, kCGMouseEventClickState,
    kCGEventLeftMouseDown, kCGEventLeftMouseUp, kCGMouseButtonLeft, kCGHIDEventTap,
    kCGEventRightMouseDown, kCGEventRightMouseUp, kCGMouseButtonRight,
    CGEventCreateScrollWheelEvent,
    kCGScrollEventUnitPixel,
    CGEventCreateKeyboardEvent, CGEventKeyboardSetUnicodeString, CGEventSetFlags,
    kCGEventFlagMaskCommand, kCGEventFlagMaskAlternate,
    kCGEventFlagMaskControl, kCGEventFlagMaskShift,
    kCGEventLeftMouseDragged
)

import math

# TODO 1: ở đầu file, tạo hằng số SPEED = 1.0
speed = 1.0
acc = 0.1
SCROLL_SPEED = 1.5   # multiplier, start here and adjust
SCROLL_SIGN = 1      # flip to -1 if the direction feels wrong

_rem_x = 0.0
_rem_y = 0.0

def scroll(dx, dy):
    global _rem_x, _rem_y
    total_x = dx * SCROLL_SPEED * SCROLL_SIGN + _rem_x  
    total_y = dy * SCROLL_SPEED * SCROLL_SIGN + _rem_y  

    whole_x = int(total_x) 
    whole_y = int(total_y)
    _rem_x = total_x - whole_x
    _rem_y = total_y - whole_y
    if whole_x == 0 and whole_y ==0:
        return
    

    event = CGEventCreateScrollWheelEvent(None, kCGScrollEventUnitPixel, 2, whole_y, whole_x)
    CGEventPost(kCGHIDEventTap, event)
    # note the order: wheel1 = vertical (y), wheel2 = horizontal (x)

def right_click():
    # TODO 9: giống click(), nhưng dùng kCGEventRightMouseDown / kCGEventRightMouseUp
    #         và kCGMouseButtonRight. Không cần click state vì chuột phải không có double.
    pos = CGEventGetLocation(CGEventCreate(None))
    down = CGEventCreateMouseEvent(None, kCGEventRightMouseDown, pos, kCGMouseButtonRight)
    up = CGEventCreateMouseEvent(None, kCGEventRightMouseUp, pos, kCGMouseButtonRight)
    CGEventPost(kCGHIDEventTap, down)
    CGEventPost(kCGHIDEventTap, up)


def click(count=1):
    # TODO 1: lấy vị trí con trỏ hiện tại:
    pos = CGEventGetLocation(CGEventCreate(None))
    # TODO 2: tạo sự kiện nhấn xuống:
    down = CGEventCreateMouseEvent(None, kCGEventLeftMouseDown, pos, kCGMouseButtonLeft)
    # TODO 3: tạo sự kiện nhả ra (giống TODO 2 nhưng dùng kCGEventLeftMouseUp)
    up = CGEventCreateMouseEvent(None, kCGEventLeftMouseUp, pos, kCGMouseButtonLeft)
    # TODO 4: gửi cả hai vào hệ thống, down trước rồi up:
    CGEventSetIntegerValueField(down, kCGMouseEventClickState, count)
    CGEventSetIntegerValueField(up,   kCGMouseEventClickState, count)
    CGEventPost(kCGHIDEventTap, down)
    CGEventPost(kCGHIDEventTap, up)


def apply_acceleration(dx, dy):
    # TODO 4: tính magnitude bằng math.hypot(dx, dy)
    mag = math.hypot(dx, dy)
    # TODO 5: tính factor theo công thức trên, giới hạn bằng MAX_FACTOR
    factor = speed * (1 + acc * mag)
    # TODO 6: return dx * factor, dy * factor
    return (dx * factor, dy * factor)


def get_cursor_position():
    # TODO 2: tạo một event rỗng bằng CGEventCreate(None),
    #         rồi lấy vị trí bằng CGEventGetLocation(event).
    #         Kết quả có .x và .y. Return (x, y).
    event = CGEventCreate(None)
    loc = CGEventGetLocation(event)
    return (loc.x,loc.y)


def move_cursor(dx, dy):
    # TODO 3: lấy vị trí hiện tại, cộng dx, dy
    # TODO 4: giới hạn x trong [0, chiều rộng màn hình - 1], y tương tự
    #         (chiều rộng/cao lấy từ CGDisplayPixelsWide/High của CGMainDisplayID())
    # TODO 5: tạo event: CGEventCreateMouseEvent(None, kCGEventMouseMoved, (x, y), kCGMouseButtonLeft)
    # TODO 6: gửi event: CGEventPost(kCGHIDEventTap, event)
    x, y = get_cursor_position()
    (dx, dy) = apply_acceleration(dx, dy)


    main_display = CGMainDisplayID()
    screen_width = CGDisplayPixelsWide(main_display)
    screen_height = CGDisplayPixelsHigh(main_display)
    x = max(0, min(x + dx, screen_width - 1))
    y = max(0, min(y + dy, screen_height - 1))
    event = CGEventCreateMouseEvent(None, kCGEventMouseMoved, (x, y), kCGMouseButtonLeft)
    CGEventPost(kCGHIDEventTap, event)

# --- M7: keyboard ---
KEYCODES = {
    "esc": 53, "tab": 48, "return": 36, "delete": 51,
    "left": 123, "right": 124, "down": 125, "up": 126,
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9,
    "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "o": 31, "u": 32,
    "i": 34, "p": 35, "l": 37, "j": 38, "k": 40, "n": 45, "m": 46,
    "1": 18, "2": 19, "3": 20, "4": 21, "5": 23, "6": 22, "7": 26, "8": 28, "9": 25, "0": 29,
}
MOD_FLAGS = {
    "cmd": kCGEventFlagMaskCommand, "opt": kCGEventFlagMaskAlternate,
    "ctrl": kCGEventFlagMaskControl, "shift": kCGEventFlagMaskShift,
}

def _flags(mods):
    flags = 0
    for m in mods:
        flags |= MOD_FLAGS.get(m, 0)
    return flags

def press_key(name, mods=()):
    """Press a physical key by name (e.g. 'esc', 'c') with optional modifiers."""
    code = KEYCODES.get(name)
    if code is None:
        return
    flags = _flags(mods)
    down = CGEventCreateKeyboardEvent(None, code, True)
    up = CGEventCreateKeyboardEvent(None, code, False)
    CGEventSetFlags(down, flags)
    CGEventSetFlags(up, flags)
    CGEventPost(kCGHIDEventTap, down)
    CGEventPost(kCGHIDEventTap, up)

def type_text(text, mods=()):
    """Plain text -> send the characters. With modifiers -> treat as a shortcut (Cmd+C)."""
    if mods:
        press_key(text.lower(), mods)
        return
    for ch in text:
        down = CGEventCreateKeyboardEvent(None, 0, True)
        up = CGEventCreateKeyboardEvent(None, 0, False)
        CGEventKeyboardSetUnicodeString(down, len(ch), ch)
        CGEventKeyboardSetUnicodeString(up, len(ch), ch)
        CGEventPost(kCGHIDEventTap, down)
        CGEventPost(kCGHIDEventTap, up)

# --- M5: drag ---
def mouse_down():
    pos = CGEventGetLocation(CGEventCreate(None))
    event = CGEventCreateMouseEvent(None, kCGEventLeftMouseDown, pos, kCGMouseButtonLeft)
    CGEventPost(kCGHIDEventTap, event)


def drag_move(dx, dy):
    # Same as move_cursor, but the event type is "Dragged" because the button is held down.
    x, y = get_cursor_position()
    dx, dy = apply_acceleration(dx, dy)
    main_display = CGMainDisplayID()
    x = max(0, min(x + dx, CGDisplayPixelsWide(main_display) - 1))
    y = max(0, min(y + dy, CGDisplayPixelsHigh(main_display) - 1))
    event = CGEventCreateMouseEvent(None, kCGEventLeftMouseDragged, (x, y), kCGMouseButtonLeft)
    CGEventPost(kCGHIDEventTap, event)


def mouse_up():
    pos = CGEventGetLocation(CGEventCreate(None))
    event = CGEventCreateMouseEvent(None, kCGEventLeftMouseUp, pos, kCGMouseButtonLeft)
    CGEventPost(kCGHIDEventTap, event)

if __name__ == "__main__":
    # TODO 7: test: in vị trí con trỏ, gọi move_cursor(100, 0), in lại vị trí
    move_cursor(100, 0)