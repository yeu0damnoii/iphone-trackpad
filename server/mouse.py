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



if __name__ == "__main__":
    # TODO 7: test: in vị trí con trỏ, gọi move_cursor(100, 0), in lại vị trí
    move_cursor(100, 0)