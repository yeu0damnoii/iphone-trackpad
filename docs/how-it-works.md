# How it works

This is the technical companion to the [README](../README.md). It explains the parts that are not obvious from the code: the message protocol, how gestures are recognised, how jobs become shortcuts on each system, the details that make it feel like a real trackpad, and the security model.

- [1. The big picture](#1-the-big-picture)
- [2. The message protocol](#2-the-message-protocol)
- [3. Recognising gestures](#3-recognising-gestures)
- [4. From jobs to shortcuts](#4-from-jobs-to-shortcuts)
- [5. The keyboards](#5-the-keyboards)
- [6. Making it feel native](#6-making-it-feel-native)
- [7. Starting with one double-click](#7-starting-with-one-double-click)
- [8. Security model](#8-security-model)
- [9. Tests](#9-tests)

## 1. The big picture

There are three pieces, and each has one job:

| Piece | Runs on | Job |
| --- | --- | --- |
| `web/index.html` | the phone (Safari) | Draws the trackpad and keyboards, reads raw touches, decides which gesture they are, sends small messages |
| `server/http_server.py` | the computer, port 8000 | Serves the page once, with caching turned off so Safari always loads the newest version |
| `server/ws_server.py` | the computer, port 8765 | Keeps one live connection per phone, checks the PIN, validates every message and hands it to the backend |

The backend is chosen when the server starts. `input_backend.py` imports `mouse.py` and `keyboard.py` (Quartz) on macOS, or `windows_input.py` (pynput) on Windows. Both offer the same function names (`move_cursor`, `click`, `scroll`, `press_key` and so on), so `ws_server.py` never needs to know which system it runs on.

On macOS, `mouse.py` and `keyboard.py` use PyObjC's Quartz module when it loads. On older Macs where PyObjC does not load (macOS 11 and earlier, such as 10.15 Catalina), they fall back to `quartz_ctypes.py`, which calls the same CoreGraphics functions through Python's built-in `ctypes` and releases every event it creates. Media keys still go through `NSEvent`, reached through the Objective-C runtime. Setting `TRACKPAD_BACKEND=ctypes` forces this fallback, so it can be tested on a newer Mac.

## 2. The message protocol

Every message is one small JSON object with a `type`. The phone sends roughly one movement message per screen frame while a finger moves, so the messages are kept tiny (numbers are rounded to two decimals) and compression is turned off.

**Phone to computer**

| `type` | Fields | Meaning |
| --- | --- | --- |
| `auth` | `pin` (six-digit string) | Must be the first message on every connection |
| `move` | `dx`, `dy` | Move the pointer by this much |
| `click` | `count` (1 or 2) | Left click, or the second click of a double-click |
| `rightclick` | none | Right click |
| `scroll` | `dx`, `dy` | Scroll by this many pixels (fractions are carried over) |
| `dragstart` / `drag` / `dragend` | `dx`, `dy` on `drag` | Press and hold the left button, move while held, release |
| `action` | `name` | An operating-system job such as `mission_control` (see section 4) |
| `key` | `name`, `mods` | One key press, with modifiers such as `["meta", "shift"]` |
| `media` | `name` | Volume, mute, play or pause, next, previous, brightness |

**Computer to phone**

| `type` | Fields | Meaning |
| --- | --- | --- |
| `auth_ok` | `os` (`"mac"` or `"windows"`) | The PIN was right. The page uses `os` to show the matching keyboard |
| `auth_fail` | none | Wrong PIN: the page forgets the saved PIN and asks again |
| `auth_locked` | `seconds` | Too many wrong PINs from this device: try again later |

The server never trusts these messages. `read_delta()` only accepts finite numbers (not `NaN`, not `Infinity`, not `true`, which Python would otherwise treat as `1`) up to 500 pixels per message, `read_mods()` keeps only strings, unknown key and action names are ignored, and any message over 4 KB is refused by the WebSocket library.

## 3. Recognising gestures

A gesture lasts from the first finger down to the last finger up. During that time the page tracks the most fingers seen (`maxFingers`), how far the fingers travelled and when the gesture started. It follows the **centre point** of all fingers rather than the first finger, so the pointer does not jump when one finger lifts early or a new one lands.

| Constant | Value | Used for |
| --- | --- | --- |
| `TAP_MAX_MS` / `TAP_MAX_PX` | 200 ms / 10 px | A tap is short and barely moves |
| `DOUBLE_TAP_MS` | 300 ms | A second tap within this time is a double-click |
| `DRAG_START_PX` | 6 px | Three fingers must move this far before the button goes down |
| `SWIPE_PX` | 60 px | Distance for four-finger swipes and the edge swipe |
| `SPREAD_RATIO` | 1.4 | Four fingers 40% further apart = Show Desktop |
| `PINCH_STEP` | 1.25 | Fingers 25% further apart (or closer) = one zoom step |
| `EDGE_PX` | 50 px | A two-finger swipe that starts this close to the right edge |
| `NAV_MIN_PX` / `NAV_MAX_MS` | 90 px / 350 ms | A quick sideways two-finger flick = Back or Forward |
| `FRICTION` | 0.95 per frame | How quickly scroll inertia slows down |

**One finger** moves the pointer. If the touch was a tap, it sends a click; a second tap within 300 ms sends click number 2, which apps read as a double-click.

**Two fingers** can mean three different things, so the page waits until they have moved a little and then decides once for the whole gesture:

1. If the distance between the fingers changed more than the centre moved, it is a **pinch**, and every 25% change sends one zoom step.
2. If the gesture started at the right edge and is moving left, it opens **Notification Center**.
3. Otherwise it is a **scroll**. When the fingers lift, a quick sideways flick becomes Back or Forward. Any other scroll keeps gliding: the page measures the speed over the last 100 ms and then sends smaller and smaller scroll steps each frame, adjusted for the frame rate so the glide feels the same at 60 or 30 frames per second. Touching the pad again stops the glide, like a real trackpad.

A two-finger tap is a right-click.

**Three fingers** press the left button only after they move 6 px, so a fourth finger landing a moment late does not cause an accidental click. The drag continues until every finger is lifted. A three-finger tap is Look Up on a Mac.

**Four fingers** add up their movement. After 60 px the direction decides the job (left or right switches Space, up is Mission Control, down is App Exposé), and spreading the fingers is Show Desktop. Only one job runs per gesture.

<img src="images/layout-menu.png" alt="Holding the round button opens a small menu to choose the Mac or the Windows keyboard" width="200" align="right">

**The round button** toggles between trackpad and keyboard with a tap, acts like a four-finger swipe when you swipe across it (useful on iPad, where the system keeps four-finger swipes), and opens the Mac or Windows layout menu when you hold it for 0.45 seconds. A small green dot marks the keyboard of the computer you are connected to, and the green dot on the button itself shows the connection status.

<br clear="right">

## 4. From jobs to shortcuts

A web page cannot create real trackpad gestures, so the phone sends the name of a job and each backend presses the shortcut that does that job on its own system.

| Job | macOS | Windows |
| --- | --- | --- |
| `mission_control` | Ctrl+↑ | Win+Tab (Task View) |
| `app_expose` | Ctrl+↓ | Win+D (show desktop) |
| `space_left` / `space_right` | Ctrl+← / Ctrl+→ | Ctrl+Win+← / Ctrl+Win+→ |
| `show_desktop` | F11 | Win+D |
| `zoom_in` / `zoom_out` | ⌘= / ⌘− | Ctrl+= / Ctrl+− |
| `back` / `forward` | ⌘[ / ⌘] | Alt+← / Alt+→ |
| `notification_center` | Clicks the clock in the menu bar (macOS has no shortcut) | Win+N |
| `look_up` | Ctrl+⌘+D | (ignored) |
| `spotlight` | ⌘Space | Win+S |
| `lock_screen` | Ctrl+⌘+Q | `LockWorkStation()` (Windows refuses a fake Win+L) |
| `screenshot` | ⇧⌘5 | Print Screen |
| `start_menu` | ⌘Space (closest match) | The Windows key on its own |
| `display_switch` | (ignored) | Win+P |

## 5. The keyboards

Both layouts are data, not hand-written HTML: each key is a small object with an id, a label and a width in key units, and JavaScript builds the rows. Every Mac row adds up to 14.5 units and every HP row to 16 units, like the real keyboards.

- **The top row** sends what is printed on the key (brightness, Mission Control, Spotlight, media, volume). Holding fn turns it into real F1 to F12. On the Mac layout, fn also turns Delete into Forward Delete and the arrows into Home, End, Page Up and Page Down.
- **Modifiers** follow a small state machine. A tap moves a modifier from off to "once" (on for the next key), a second tap locks it, and a third tap turns it off. Holding a modifier with one finger while pressing a key with another works like a real keyboard. The Windows key is special: tapped on its own, it opens Start.
- **Habits travel with you.** If the keyboard you picked belongs to the other system, Ctrl and ⌘ (or the Windows key) swap places, so ⌘C on the Mac layout still copies on a Windows PC.
- **Key codes, not characters.** The server sends the code of a physical key position, so the computer's own input source turns it into a character. That is why Vietnamese Telex works when the Mac is set to it.
- **Many fingers at once.** The keyboard uses pointer events, which give every finger its own id, so you can hold Shift with one finger and type with another.

## 6. Making it feel native

These are the small problems that made the difference between "it works" and "it feels like a trackpad":

- **Pointer acceleration.** The phone sends about one message per frame, so the length of each movement is a good stand-in for finger speed. A fast finger gets a bigger multiplier (up to 4x), and a slow finger stays precise.
- **No stutter at speed.** macOS handles posted events a few milliseconds later. If the server asked "where is the cursor?" straight after moving it, it could get the old position and lose part of the movement. So while the phone is moving the pointer, the server keeps its own copy of the position, and only re-reads the real one after a 150 ms pause.
- **Keeping the change.** Scroll events take whole numbers only, so a slow scroll of 0.4 px per frame would round to nothing. The server keeps the leftover fraction for the next event, like keeping the change in a till. Windows does the same in 1/120 of a wheel notch.
- **No stuck modifiers.** After a shortcut such as Ctrl+←, macOS could keep Control "down" and turn the next click into a right-click. The Mac backend sends a "no modifiers held" event after every shortcut and clears the flags on every mouse event.
- **Shortcuts that macOS recognises.** Real arrow keys carry hidden fn and numeric-pad flags, and macOS registers shortcuts such as Ctrl+← with those flags. The backend copies them, or the shortcut would not match.
- **Real double-clicks and drags.** macOS needs a click state of 2 on the second click of a double-click, and a special "dragged" event type while the button is held, or apps would not select text or move windows.
- **Safety nets.** If the phone disconnects in the middle of a drag, the server releases the mouse button. If the page loses the connection, it reconnects with a growing delay (0.5 s, then 1 s, up to 5 s) and reconnects at once when the phone wakes up.
- **Always the newest page.** The page server sends `Cache-Control: no-store`, because Safari and Home Screen apps can otherwise keep showing an old version.

## 7. Starting with one double-click

`start.command` (Mac) and `start.bat` (Windows) create `.venv` on the first run, install `requirements.txt` and run `server/start.py`, which:

1. loads the saved PIN (or makes one) and starts both servers in one program;
2. keeps the computer awake (`caffeinate -i -w <pid>` on a Mac, `SetThreadExecutionState` on Windows), and the request ends by itself when the program stops;
3. finds the address: the Mac's Bonjour name from `scutil --get LocalHostName` (it never changes, so a Home Screen icon keeps working on any network) and the IP address as a fallback;
4. prints the address, the PIN and a QR code for `http://<address>:8000/#pin=<PIN>`.

The part after `#` is never sent to a server. The page reads the PIN from it, saves it, and removes it from the address bar and history so it is not stored in a Home Screen icon.

## 8. Security model

The tool is designed for a home network or a phone hotspot, where the people on the network are trusted but not every device is.

| Threat | What stops it |
| --- | --- |
| Another device on the Wi-Fi sends input | The first message must be the right PIN; nothing else is processed before that |
| Someone guesses the PIN | A random six-digit PIN from `secrets`, a one-second delay per wrong guess, and a 60-second lockout per device after five wrong guesses in a row |
| Timing attacks on the PIN check | `hmac.compare_digest` takes the same time whatever the input |
| Broken or hostile messages | Type and range checks on every field, unknown names ignored, a 4 KB message limit |
| The PIN leaking through the address | The PIN travels after `#`, which browsers never send, and is removed from history |
| The PIN leaking through the repository | The PIN file lives in the home folder, never in the project, with permissions 600 on macOS |

What it does **not** protect against: someone who can read the network traffic. The connection is plain `ws://`, so the PIN and every key press travel unencrypted. That is why the README asks you to use a trusted network and not to type passwords through the phone keyboard on shared Wi-Fi. Encryption with a local certificate is on the roadmap. More in [SECURITY.md](../SECURITY.md).

## 9. Tests

`tests/` holds a pytest suite for the parts of the server that do not depend on the operating system. `conftest.py` replaces the real input backend with a fake that only records calls, so the tests run anywhere (including GitHub Actions on Linux) and never move your cursor. They cover:

- input validation (`read_delta`, `read_mods`);
- the PIN file (six digits, leading zeros kept, private permissions, reused between restarts, replaced when broken);
- the PIN check (right PIN, wrong PIN, wrong first message, silence, lockout per device, reset after success);
- message handling (each message reaches the right backend function, bad ones reach nothing, and the button is released if the phone drops mid-drag);
- the page server (`Cache-Control: no-store`).

`tests/test_quartz_ctypes.py` runs only on macOS. It builds mouse, scroll, keyboard and media-key events with the `ctypes` backend and reads them back (type, position, click state, wheel values, key code, flags) without ever posting them, checks that its constants match PyObjC's, and checks which backend `mouse.py` and `keyboard.py` pick. GitHub Actions runs it on an Apple silicon Mac and an Intel Mac.
