"""
quartz_ctypes.py - a small stand-in for PyObjC's Quartz module, built with ctypes.

Why it exists: on older macOS versions (for example 10.15 Catalina on my mum's
Mac) the current PyObjC packages fail to load with "Symbol not found", so the
server could not start. CoreGraphics itself is a plain C library that has been
part of macOS for many years, and Python's own ctypes module can call it
directly, with nothing extra to install.

mouse.py and keyboard.py use this file when PyObjC is missing or does not load.
The names below match the Quartz names they use, so the rest of the code does
not change.

Two things PyObjC did for us that we now do by hand:
1. Types. C needs to know exactly what each function takes and returns
   (argtypes / restype below), or the values arrive as garbage.
2. Memory. Every event we create must be released with CFRelease when we are
   done. _CFObject does that automatically when Python no longer needs it.

Test it on a modern Mac with:  TRACKPAD_BACKEND=ctypes ./start.command
"""
import ctypes
import ctypes.util


def _load(name, fallback_path):
    """Open a macOS system library (find_library knows where macOS keeps them)."""
    return ctypes.cdll.LoadLibrary(ctypes.util.find_library(name) or fallback_path)


_cg = _load("CoreGraphics", "/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
_cf = _load("CoreFoundation", "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")


# ---------------- C structures (CGFloat is a double on 64-bit Macs) ----------------
class CGPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class CGSize(ctypes.Structure):
    _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]


class CGRect(ctypes.Structure):
    _fields_ = [("origin", CGPoint), ("size", CGSize)]


# ---------------- Memory: release every event we create ----------------
_cf.CFRelease.restype = None
_cf.CFRelease.argtypes = [ctypes.c_void_p]
_CFRelease = _cf.CFRelease


class _CFObject:
    """
    Holds one CoreFoundation object (here always a CGEvent).
    ctypes passes it to C through _as_parameter_, and __del__ releases it
    when Python drops the last reference, like PyObjC does.
    """
    __slots__ = ("_as_parameter_",)

    def __init__(self, address):
        self._as_parameter_ = ctypes.c_void_p(address)

    def __del__(self):
        address = self._as_parameter_.value
        self._as_parameter_ = ctypes.c_void_p(None)
        if address:
            try:
                _CFRelease(address)
            except Exception:       # Python is shutting down: nothing left to clean up
                pass


def _owned(result, func, args):
    """For functions named Create...: wrap the new object so it is released later."""
    return _CFObject(result) if result else None


def _c_function(name, restype, argtypes, owned=False):
    """Describe one CoreGraphics function to ctypes and return it."""
    function = getattr(_cg, name)
    function.restype = restype
    function.argtypes = argtypes
    if owned:
        function.errcheck = _owned
    return function


_ref = ctypes.c_void_p     # CGEventRef / CGEventSourceRef: just an address for us

# ---------------- The functions mouse.py and keyboard.py use ----------------
CGEventCreate = _c_function("CGEventCreate", ctypes.c_void_p, [_ref], owned=True)
CGEventGetLocation = _c_function("CGEventGetLocation", CGPoint, [_ref])
CGEventSetIntegerValueField = _c_function(
    "CGEventSetIntegerValueField", None, [_ref, ctypes.c_uint32, ctypes.c_int64])
CGEventGetIntegerValueField = _c_function(
    "CGEventGetIntegerValueField", ctypes.c_int64, [_ref, ctypes.c_uint32])
CGEventSetFlags = _c_function("CGEventSetFlags", None, [_ref, ctypes.c_uint64])
CGEventGetFlags = _c_function("CGEventGetFlags", ctypes.c_uint64, [_ref])
CGEventSetType = _c_function("CGEventSetType", None, [_ref, ctypes.c_uint32])
CGEventGetType = _c_function("CGEventGetType", ctypes.c_uint32, [_ref])
CGEventPost = _c_function("CGEventPost", None, [ctypes.c_uint32, _ref])
CGMainDisplayID = _c_function("CGMainDisplayID", ctypes.c_uint32, [])
CGDisplayBounds = _c_function("CGDisplayBounds", CGRect, [ctypes.c_uint32])
CGEventCreateKeyboardEvent = _c_function(
    "CGEventCreateKeyboardEvent", ctypes.c_void_p, [_ref, ctypes.c_uint16, ctypes.c_bool],
    owned=True)

_CGEventCreateMouseEvent = _c_function(
    "CGEventCreateMouseEvent", ctypes.c_void_p,
    [_ref, ctypes.c_uint32, CGPoint, ctypes.c_uint32], owned=True)

# The classic scroll function takes a variable number of wheels ("..."), which ctypes
# cannot call safely on Apple silicon. The "2" version (macOS 10.13 and later) always
# takes three wheels, so we use it and fill the unused wheels with 0.
_CGEventCreateScrollWheelEvent2 = _c_function(
    "CGEventCreateScrollWheelEvent2", ctypes.c_void_p,
    [_ref, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32],
    owned=True)


def CGEventCreateMouseEvent(source, mouse_type, position, button):
    """Same as Quartz: position can be an (x, y) tuple, like PyObjC accepts."""
    if not isinstance(position, CGPoint):
        position = CGPoint(*position)
    return _CGEventCreateMouseEvent(source, mouse_type, position, button)


def CGEventCreateScrollWheelEvent(source, units, wheel_count, wheel1, wheel2=0, wheel3=0):
    """Same call as Quartz: wheel 1 = vertical, wheel 2 = horizontal."""
    return _CGEventCreateScrollWheelEvent2(source, units, wheel_count, wheel1, wheel2, wheel3)


# ---------------- Constants (values from Apple's CoreGraphics headers) ----------------
kCGHIDEventTap = 0

kCGEventLeftMouseDown = 1
kCGEventLeftMouseUp = 2
kCGEventRightMouseDown = 3
kCGEventRightMouseUp = 4
kCGEventMouseMoved = 5
kCGEventLeftMouseDragged = 6
kCGEventKeyDown = 10
kCGEventFlagsChanged = 12
kCGEventScrollWheel = 22

kCGMouseButtonLeft = 0
kCGMouseButtonRight = 1

kCGMouseEventClickState = 1
kCGKeyboardEventKeycode = 9
kCGScrollWheelEventPointDeltaAxis1 = 96
kCGScrollWheelEventPointDeltaAxis2 = 97
kCGScrollEventUnitPixel = 0

kCGEventFlagMaskShift = 0x00020000
kCGEventFlagMaskControl = 0x00040000
kCGEventFlagMaskAlternate = 0x00080000
kCGEventFlagMaskCommand = 0x00100000
kCGEventFlagMaskNumericPad = 0x00200000
kCGEventFlagMaskSecondaryFn = 0x00800000


# ---------------- Media keys (volume, play/pause, brightness) ----------------
# Media keys are not CoreGraphics events: keyboard.py builds them with AppKit's
# NSEvent. Without PyObjC we talk to the Objective-C runtime directly:
# find the NSEvent class, then send it a message, like [NSEvent otherEventWith...].
NX_SYSDEFINED = 14        # event type "system defined"
NX_SUBTYPE_AUX_KEY = 8    # the subtype used for media keys

_objc = None              # loaded on the first media key, so start-up stays fast


def _objc_runtime():
    """Load libobjc and AppKit once, and describe the calls we need."""
    global _objc, _new_system_event, _cg_event_of
    if _objc is not None:
        return _objc
    objc = _load("objc", "/usr/lib/libobjc.A.dylib")
    _load("AppKit", "/System/Library/Frameworks/AppKit.framework/AppKit")  # defines NSEvent
    objc.objc_getClass.restype = ctypes.c_void_p
    objc.objc_getClass.argtypes = [ctypes.c_char_p]
    objc.sel_registerName.restype = ctypes.c_void_p
    objc.sel_registerName.argtypes = [ctypes.c_char_p]
    objc.objc_autoreleasePoolPush.restype = ctypes.c_void_p
    objc.objc_autoreleasePoolPush.argtypes = []
    objc.objc_autoreleasePoolPop.restype = None
    objc.objc_autoreleasePoolPop.argtypes = [ctypes.c_void_p]

    # objc_msgSend must be called with the exact types of the method it reaches,
    # so we make one typed copy for each method we use.
    send = ctypes.cast(objc.objc_msgSend, ctypes.c_void_p).value
    # +[NSEvent otherEventWithType:location:modifierFlags:timestamp:windowNumber:
    #                      context:subtype:data1:data2:]
    _new_system_event = ctypes.CFUNCTYPE(
        ctypes.c_void_p,                                  # returns an NSEvent
        ctypes.c_void_p, ctypes.c_void_p,                 # class, selector
        ctypes.c_ulong, CGPoint, ctypes.c_ulong,          # type, location, modifier flags
        ctypes.c_double, ctypes.c_long, ctypes.c_void_p,  # timestamp, window, context
        ctypes.c_short, ctypes.c_long, ctypes.c_long,     # subtype, data1, data2
    )(send)
    # -[NSEvent CGEvent]
    _cg_event_of = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(send)
    _objc = objc
    return objc


def post_aux_key(key, state, post=True):
    """
    One media key event: key = NX_KEYTYPE number (0 = volume up, 16 = play...),
    state = 0xA for key down or 0xB for key up. The same values keyboard.py
    passes to NSEvent with PyObjC.
    Returns the CoreGraphics event type (14 means it was built correctly).
    post=False builds the event without sending it (used by the tests).
    """
    objc = _objc_runtime()
    pool = objc.objc_autoreleasePoolPush()     # NSEvent objects are autoreleased
    try:
        event = _new_system_event(
            objc.objc_getClass(b"NSEvent"),
            objc.sel_registerName(b"otherEventWithType:location:modifierFlags:timestamp:"
                                  b"windowNumber:context:subtype:data1:data2:"),
            NX_SYSDEFINED, CGPoint(0, 0), state << 8, 0.0, 0, None,
            NX_SUBTYPE_AUX_KEY, (key << 16) | (state << 8), -1,
        )
        if not event:
            return None
        cg_event = _cg_event_of(event, objc.sel_registerName(b"CGEvent"))
        if not cg_event:
            return None
        if post:
            CGEventPost(kCGHIDEventTap, cg_event)
        return CGEventGetType(cg_event)
    finally:
        objc.objc_autoreleasePoolPop(pool)
