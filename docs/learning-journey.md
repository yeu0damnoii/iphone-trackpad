# The learning journey

This page is the long version of "How I built it" in the [README](../README.md): how I planned the project, what each milestone taught me, and how the plan changed once real people started using it.

## The set-up: AI as my tutor

I wanted to finish this project understanding every part of it, so I set up Claude (Anthropic's AI assistant) as a tutor in its own Claude Project with three things:

1. **Instructions.** Explain the concept before any code, give hints or skeleton code before full solutions, work on one milestone at a time, and finish every answer with a `#todo` checklist for me.
2. **A project brief.** What I wanted to build, the exact settings of my own MacBook trackpad, the architecture, the known limits of macOS and a "definition of done".
3. **A roadmap.** Ten milestones, each with the concepts to learn first, a checklist, and a learning log that I filled in after each session (what I learned, what was hard, what is next).

As the project grew, Claude also wrote larger pieces of code with me. I reviewed them, tested every change on real devices, and committed one milestone at a time (16 commits in five days).

## The brief: copying my own trackpad

Instead of copying the macOS defaults, I wrote down the settings of my own MacBook trackpad (System Settings > Trackpad, all three tabs, plus Accessibility > Pointer Control) and used them as the specification.

| Setting on my Mac | What the phone had to do |
| --- | --- |
| Tap to click: on (one finger) | A one-finger tap clicks |
| Secondary click: click or tap with two fingers | A two-finger tap right-clicks |
| Natural scrolling, with inertia | Two fingers scroll in the same direction as the page, and keep gliding after lifting |
| Zoom in or out: pinch | Pinch zooms |
| Swipe between pages: two fingers left or right | A quick two-finger flick goes back or forward |
| Notification Center: two fingers from the right edge | The same swipe opens Notification Center |
| Dragging style: Three Finger Drag | Three fingers drag, so system gestures must use four |
| Mission Control / App Exposé: four fingers up / down | Four-finger swipes up and down |
| Swipe between full-screen apps: four fingers left or right | Four-finger swipes left and right switch Spaces |
| Show Desktop: spread with thumb and three fingers | Hard to detect on a phone, so a four-finger spread |
| Look up: Force Click with one finger | A phone cannot measure pressure, so a three-finger tap |

## Milestone by milestone

Each milestone followed the same rule: **learn the concept, write the code, test it on the real device**.

### M0. Setup (29 November)
**Concepts:** virtual environments and pip, finding the computer's local IP address, the macOS Accessibility permission that lets a program control the mouse.
**Built:** the repository, the folder plan (`server/`, `web/`) and the Python environment.

### M1. Hello, phone (30 November)
**Concepts:** HTTP and WebSocket, client and server, `async` and `await` in Python, JSON messages.
**Built:** `http_server.py` serves the page on port 8000; a button on the phone sends a message that appears in the Mac's Terminal.
**From my log:** *"HTTP serves the page once, the WebSocket is the live channel."* The hard parts were understanding why `functools.partial` was needed, the difference between "404" and "connection refused", and a bug where I called `textContent` like a function instead of assigning to it. I also learned to use the browser console to debug JavaScript.

### M2. Move the cursor (1 December)
**Concepts:** touch events (`touchstart`, `touchmove`, `touchend`), movement deltas, screen coordinates, Quartz mouse events.
**Built:** the phone sends `{type: "move", dx, dy}` and the Mac pointer moves, with a speed setting and pointer acceleration capped by `MAX_FACTOR`.
**Open problem:** the cursor felt laggy. The plan was to measure messages per second first; in the end the fix was letting the server keep its own copy of the cursor position, so fast movements are not lost.

### M3. Clicks (2 December)
**Concepts:** telling a tap from a movement, timers, mouse down and mouse up events.
**Built:** tap to click, double tap to double-click, two-finger tap to right-click.
**From my log:** *"A tap is a short time plus little movement. A click is mouse down plus mouse up at the current cursor position. A double click needs click state 2 on the second click. A gesture runs from the first finger down to the last finger up."* The hard parts were old code that blocked a new condition, and forgetting to pass `count` into `click()`.

### M4. Scroll (2 December)
**Concepts:** multi-touch, scroll wheel events, natural scrolling, momentum.
**Built:** vertical and horizontal two-finger scrolling, and later inertia.
**From my log:** *"Two fingers become one point (the midpoint), and its movement is the scroll amount. Scroll events only take whole numbers, so keep the fractional remainder for the next event, like change in a till."* The hard parts were JavaScript itself: it has no tuple unpacking, and `const` cannot be reassigned.

### M5. Drag (3 December)
**Concepts:** state machines (idle, pressed, dragging).
**Built:** Three Finger Drag: press after the fingers move a few pixels, move with the button held, release when every finger lifts.

### M6. Gestures (3 December)
**Concepts:** gesture recognition from finger count, distance and direction, and keyboard shortcut events.
**Built:** pinch zoom, back and forward, four-finger swipes, Show Desktop, Notification Center (macOS has no shortcut for it, so the server clicks the clock in the menu bar) and scroll inertia.

### M7. Keyboard mode (3 December)
**Concepts:** key codes and characters, modifier keys, CSS layout.
**Built:** a full MacBook Air keyboard drawn on the screen, with a function row, Sticky Keys modifiers and a corner button to switch modes.
**Plan change:** the brief said to type text as Unicode characters. I switched to sending key codes instead, so the Mac's own input source turns them into characters, and Vietnamese Telex works without any extra code.

### M8. Security and polish (3 December)
**Concepts:** PINs and tokens, input validation, error handling, reconnecting.
**Built:** PIN pairing with lockout, validation of every message, auto-reconnect, the one-click start with a QR code and the Bonjour address, and a fix for a Control key that "stuck" after Ctrl+arrow shortcuts and turned the next click into a right-click.

### M10. Windows (3 December)
**Concepts:** cross-platform code with `sys.platform`, and one set of function names with a Mac version and a Windows version.
**Built:** `windows_input.py`, OS-neutral "jobs" (`mission_control` becomes Ctrl+↑ on a Mac and Win+Tab on Windows), `start.bat`, and the HP Pavilion keyboard drawn from a photo of my partner's laptop.

### M9. Portfolio (6 December)
**Built:** this documentation, the screenshots, a pytest suite for the server logic and automatic test runs on GitHub.

## Real users changed the plan

- **My partner** turned a Mac-only tool into a Mac and Windows tool, because she presents from an HP laptop without a mouse.
- **Watching who would use it** turned "open VS Code, run two Python files, find the IP address" into one double-click and a QR code.
- **My mum's Mac** showed me the biggest limitation: on macOS 10.15 Catalina, PyObjC fails to load, so the server cannot start. Supporting older Macs is now on the roadmap.

## What I would do next

- Record a short demo video.
- Support older Macs without PyObjC, for example by calling CoreGraphics through `ctypes`.
- Encrypt the connection with a local certificate.
- Move the tuning constants into a settings panel on the phone.
- Learn the gesture thresholds from recorded touches instead of fixed numbers, which is where my AI and machine learning studies come in.
