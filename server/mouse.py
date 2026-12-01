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
    CGDisplayPixelsHigh
)

import math

# TODO 1: ở đầu file, tạo hằng số SPEED = 1.0
speed = 1.0
acc = 0.05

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