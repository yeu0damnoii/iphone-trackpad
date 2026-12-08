<div align="center">

# iPhone Trackpad & Keyboard

**Turn an iPhone or iPad into a MacBook-style trackpad and keyboard for a Mac or a Windows PC.**<br>
No app to install on the phone: a web page, a small Python server and your Wi-Fi are all it takes.

[![tests](https://github.com/yeu0damnoii/iphone-trackpad/actions/workflows/tests.yml/badge.svg)](https://github.com/yeu0damnoii/iphone-trackpad/actions/workflows/tests.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Vanilla JavaScript](https://img.shields.io/badge/JavaScript-no%20framework-F7DF1E?logo=javascript&logoColor=black)
![WebSocket](https://img.shields.io/badge/WebSocket-live%20input-1b2a4a)
![macOS and Windows](https://img.shields.io/badge/runs%20on-macOS%20%7C%20Windows-555)
[![MIT License](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)

<img src="docs/images/hero.png" alt="Left: the full-screen trackpad on an iPhone. Right: the MacBook Air keyboard and the HP Windows laptop keyboard, each with a small trackpad underneath." width="880">

</div>

## Contents

- [Why I built this](#why-i-built-this)
- [What it can do](#what-it-can-do)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [How it grew](#how-it-grew)
- [How I built it, with AI as my tutor](#how-i-built-it-with-ai-as-my-tutor)
- [Where my studies show up](#where-my-studies-show-up)
- [Known limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Project structure and tests](#project-structure-and-tests)

## Why I built this

**It started with YouTube ads.** One night my partner and I were watching YouTube in bed, lying with our heads at the far end from the MacBook. Every time an ad came on, I had to get up, reach the laptop and press "Skip". My iPhone was already in my hand, so I asked myself a simple question: why can my phone not be the trackpad?

**Then it became a gift.** When the Mac version worked, my partner praised it, and I was so happy that I wanted to build something for her too. She gives presentations on her Windows laptop (an HP Pavilion 14) but she has no mouse, so she usually borrows mine. I took a photo of her keyboard, drew the same layout key by key, and wrote a Windows backend so the same phone page could control her laptop.

**Then it had to be easy.** My partner was never going to open VS Code, run two Python files, look up her laptop's IP address and type it into Safari with a port number. So I turned the whole start-up into one double-click: `start.command` on a Mac and `start.bat` on Windows. The window shows a QR code, she scans it with the Camera app, and the trackpad opens already paired.

**And it showed me its limits.** I also tried to set it up on my mum's Mac so she would not need a mouse either. It did not work: her Intel Mac runs macOS 10.15 Catalina, and the Python bridge to macOS (PyObjC) will not load there. That is now the first item under [Known limitations](#known-limitations), and fixing it is on the [roadmap](#roadmap).

## What it can do

### A trackpad that copies my MacBook

I copied the settings of my own MacBook trackpad (tap to click, natural scrolling, Three Finger Drag, four-finger swipes) rather than the macOS defaults.

| Gesture on the phone | On a Mac | On Windows |
| --- | --- | --- |
| Move one finger | Move the pointer, with acceleration | Move the pointer |
| Tap / double tap | Click / double-click | Click / double-click |
| Two-finger tap | Right-click | Right-click |
| Two-finger move | Scroll, with inertia after you lift | Scroll |
| Pinch | Zoom in and out (⌘+ / ⌘−) | Zoom in and out (Ctrl+ / Ctrl−) |
| Quick two-finger flick left or right | Back / Forward | Back / Forward |
| Two-finger swipe in from the right edge | Notification Center | Notifications |
| Three-finger move | Drag: select text, move windows | Drag |
| Three-finger tap | Look Up | (no Windows equivalent) |
| Four-finger swipe left or right | Switch Space | Switch virtual desktop |
| Four-finger swipe up / down | Mission Control / App Exposé | Task View / Show desktop |
| Four-finger spread | Show Desktop | Show desktop |
| Swipe the round button | Same as a four-finger swipe (iPadOS keeps four-finger gestures for itself) | Same |

### Two real keyboards

<img src="docs/images/ipad-keyboard.png" alt="The MacBook Air keyboard layout on an iPad, with a trackpad below it" width="440" align="right">

- **Two layouts drawn from real laptops:** a MacBook Air (M1) and my partner's HP Pavilion 14.
- **The right one appears by itself.** The server tells the page which system it runs on. Hold the round button to pick the other layout.
- **The top row does what is printed on it:** brightness, Mission Control, Spotlight, media and volume. Hold fn for real F1 to F12.
- **Modifiers work like Sticky Keys:** tap once for the next key, tap twice to lock, or hold one with a finger and press a key with another.
- **Habits travel with you.** On the Mac layout, ⌘C still copies on a Windows PC, because Ctrl and ⌘ swap places automatically.
- **Any language the computer knows.** Keys are sent as key codes, so the computer's own input source applies (Vietnamese Telex works on my Mac).
- Key repeat when you hold a key, and a Caps Lock key with a working green light.

<br clear="right">

### Made for people who do not code

<table>
<tr>
<td width="62%"><img src="docs/images/server-window.png" alt="The server window showing the address, a six-digit PIN and a QR code"></td>
<td><img src="docs/images/pin-screen.png" alt="The PIN screen on the phone" width="210"></td>
</tr>
<tr>
<td>One double-click starts everything and shows a QR code. The PIN is inside the QR code, so scanning it pairs the phone.</td>
<td>Or type the six-digit PIN once. The phone remembers it.</td>
</tr>
</table>

- `start.command` (Mac) and `start.bat` (Windows) create a private Python environment on the first run and install what they need.
- The address uses the computer's Bonjour name (`your-mac.local`), so a Home Screen icon keeps working when the IP address changes.
- **Add to Home Screen** turns the page into a full-screen app.
- A status dot shows connected, connecting or offline. The page reconnects by itself when the Wi-Fi drops or the phone wakes up.
- The computer stays awake while the server runs, and the phone gives a small haptic tick on iPhone (iOS 18 or later).

### Secure by default

- A random six-digit PIN (Python's `secrets` module), saved outside the repository in a file only your user account can read.
- The first message on every connection must be the PIN. Nothing else is accepted until it is right, and a phone that stays silent is dropped after 30 seconds.
- The PIN check takes the same time whether the first digit or the last one is wrong (`hmac.compare_digest`), so the timing gives nothing away.
- Every wrong PIN costs one second, and five wrong PINs in a row lock that device out for a minute.
- The QR code puts the PIN after `#` in the address. Browsers never send that part to a server, and the page removes it from the address bar and history straight away.
- Every message is checked before it reaches the operating system: finite numbers only, a maximum movement per message, known key names only and a 4 KB size limit.

> [!WARNING]
> The connection is not encrypted (it uses `ws://`, not `wss://`). Use it on your own Wi-Fi or your phone's hotspot, and do not type passwords through the phone keyboard on a shared network. See [SECURITY.md](SECURITY.md).

## Quick start

**You need:** Python 3.11 or newer on the computer ([python.org](https://www.python.org/downloads/); on Windows tick "Add python.exe to PATH"), and the phone on the same Wi-Fi as the computer (or on the computer's hotspot).

1. **Get the code:** `git clone https://github.com/yeu0damnoii/iphone-trackpad.git`, or use **Code > Download ZIP**.
2. **Start the server:**

   | | Mac | Windows |
   | --- | --- | --- |
   | Start | Double-click `start.command` | Double-click `start.bat` |
   | First run only | Allow Terminal in **System Settings > Privacy & Security > Accessibility** | Allow Python on **Private** networks when the firewall asks, and set your Wi-Fi to Private |

   The first run takes a minute while it creates `.venv` and installs the packages. Then the window shows the address, the PIN and a QR code.
3. **On the phone:** scan the QR code with the Camera app (or open the address in Safari and type the PIN).
4. **Optional:** in Safari, tap **Share > Add to Home Screen** for a full-screen app.

<details>
<summary><b>Troubleshooting</b></summary>

- **macOS says `start.command` cannot be opened** (common after a ZIP download): right-click it, choose **Open**, then **Open** again. You only need to do this once.
- **The page loads but the cursor does not move (Mac):** the app running the server needs Accessibility permission. Turn it on for Terminal, then start again.
- **The phone cannot load the page:** check that both devices are on the same network, try the second address (the IP address) shown in the window, and on Windows make sure the Wi-Fi is set to Private.
- **Four-finger swipes do nothing (Mac):** check that the Mission Control shortcuts are switched on in **System Settings > Keyboard > Keyboard Shortcuts > Mission Control**. They are on by default.
- **Pair again from scratch:** `./start.command --new-pin` (Mac) or `start.bat --new-pin` (Windows) makes a new PIN, so every phone has to enter it again.

</details>

## How it works

```mermaid
flowchart LR
    subgraph phone["iPhone or iPad (Safari)"]
        page["web/index.html<br/>touch and gesture engine<br/>two keyboard layouts"]
    end
    subgraph computer["Mac or Windows PC"]
        http["http_server.py<br/>serves the page on :8000"]
        ws["ws_server.py<br/>PIN check, validation on :8765"]
        backend["input_backend.py<br/>chooses the OS backend"]
        mac["mouse.py + keyboard.py<br/>Quartz CGEvents"]
        win["windows_input.py<br/>pynput / SendInput"]
    end
    page -->|"1. load the page (HTTP)"| http
    page -->|"2. PIN, then small JSON messages (WebSocket)"| ws
    ws --> backend
    backend -->|macOS| mac
    backend -->|Windows| win
```

The phone page is plain HTML, CSS and JavaScript with no framework. It reads raw touch events, works out which gesture you made and sends small JSON messages over a WebSocket. The Python server checks the PIN, validates each message and turns it into real input events: Quartz `CGEvent`s on macOS and `SendInput` (through pynput) on Windows.

```text
{"type": "auth",   "pin": "123456"}               always the first message
{"type": "move",   "dx": 3.5, "dy": -1}           about one per screen frame while a finger moves
{"type": "action", "name": "mission_control"}     a job, not a key: each system picks its own shortcut
{"type": "key",    "name": "c", "mods": ["meta"]} ⌘C on a Mac
```

**The decisions that shaped it**

- **A web page rather than an iOS app.** No Apple developer account, nothing to install on the phone, and it works on any iPhone or iPad with Safari.
- **WebSocket rather than one HTTP request per touch.** One connection stays open, so a stream of tiny messages arrives with very little delay. Compression is off because the messages are already small.
- **The phone names a job; the server picks the shortcut.** Four fingers up sends `mission_control`. The Mac presses Ctrl+↑ and Windows presses Win+Tab. Adding Windows needed no change to the gesture code.
- **Shortcuts stand in for gestures.** A web page cannot create real trackpad gesture events, so system gestures become the keyboard shortcuts that macOS and Windows already have.
- **Small details make it feel native:** pointer acceleration, scroll inertia with friction, keeping the fraction of a scroll pixel for the next event, tracking the cursor position on the server so fast movement does not stutter, releasing Control after a shortcut so the next click does not become a right-click, and releasing the mouse button if the phone disconnects in the middle of a drag.

The full write-up, with every message type, the gesture thresholds and the security model, is in [docs/how-it-works.md](docs/how-it-works.md).

## How it grew

I built it one milestone at a time over five days (16 commits), and each milestone ended with a test on a real device before the next one began.

| Date (2026) | Milestone | What changed |
| --- | --- | --- |
| 29 Nov | M0 Setup | Repository, virtual environment, Accessibility permission, folder plan |
| 30 Nov | M1 Hello, phone | Python serves the page over Wi-Fi; the iPhone sends its first WebSocket message |
| 1 Dec | M2 Move the cursor | Touch movements move the Mac pointer, with speed and acceleration |
| 2 Dec | M3 and M4 Clicks and scroll | Tap, double tap, two-finger tap for right-click, two-finger scroll |
| 3 Dec | M5 to M7 Drag, gestures, keyboard | Three-finger drag, the MacBook keyboard, four-finger gestures, inertia, pinch zoom, back and forward, Notification Center, Show Desktop |
| 3 Dec | M8 Security and polish | PIN pairing, the one-click start with a QR code and Bonjour address, the sticky Control fix |
| 3 Dec | M10 Windows | The Windows backend, the HP keyboard layout and the Mac or Windows picker |
| 6 Dec | M9 Portfolio | This README, screenshots, a test suite and automatic test runs on GitHub |

The commit history tells the same story in more detail: [commits on main](https://github.com/yeu0damnoii/iphone-trackpad/commits/main).

## How I built it, with AI as my tutor

I built this project to learn, and I used Claude (Anthropic's AI assistant) as my tutor. I gave it its own workspace with a project brief (my Mac's real trackpad settings, the features I wanted and the limits of macOS) and a roadmap of ten milestones. The rules were simple:

- one milestone at a time, starting with the concept before any code;
- hints and skeleton code first, and a full solution only when I asked or got stuck;
- every step ends with a `#todo` checklist and a test on the real iPhone;
- after each session I write a few lines in a learning log: what I learned, what was hard, what is next.

As the project grew, Claude also wrote larger pieces of code with me, which I reviewed and tested on my iPhone, my iPad, my MacBook and my partner's HP laptop. A few lines from my learning log:

> *HTTP serves the page once; the WebSocket is the live channel.*
>
> *A tap is a short time plus little movement. A click is mouse down plus mouse up at the current position, and a double click needs click state 2 on the second click.*
>
> *Scroll events only take whole numbers, so keep the fractional remainder for the next event, like change in a till.*
>
> *JavaScript has no tuple unpacking, and `const` cannot be reassigned.*

The full journey, milestone by milestone, is in [docs/learning-journey.md](docs/learning-journey.md).

## Where my studies show up

I finished my first semester of a Bachelor of Computer Science (Artificial Intelligence and Machine Learning) at Adelaide University just before I started this project. These are the courses I took that semester, plus two Harvard CS50 courses I took online, and where each one shows up in the code.

| Course | What it teaches (from its learning outcomes) | Where it shows up here |
| --- | --- | --- |
| **INFO1012** Information Technology Systems | How computer systems are built from modules; internet architecture, including protocols, markup languages and web programming; how programs are represented and executed | The system is split into modules with one job each. It uses two protocols on two ports (HTTP for the page, WebSocket for live input), Bonjour `.local` names and HTTP headers such as `Cache-Control: no-store`. Touches become operating-system input events: key codes, modifier flags and Quartz `CGEvent`s posted at the HID level. |
| **COMP1002** Problem Solving and Programming | Turning a problem statement into code with decomposition, pattern recognition and abstraction; choosing the right programming construct; debugging; industry programming standards | The goal was broken into ten milestones. Gestures are recognised from patterns in finger count, time and distance. One set of function names with a Mac and a Windows version is abstraction in practice. Two real debugging stories: a "sticky" Control key that turned clicks into right-clicks, and a cursor that stuttered until the server kept its own copy of the position. |
| **COMP1015** Computing Innovations in the Modern World | Design thinking to create an ethical digital innovation; communication and teamwork; career planning | A full design-thinking loop with real people: the problem came from my own evening, the Windows version from my partner's presentations, the one-click start from watching who would really use it, and the main limitation from my mum's Mac. Privacy is part of the design: the PIN never travels to the server inside the address, and nothing leaves the local network. |
| **COMP1003** Structured Data | Relational databases and SQL: design, queries, views, stored procedures, indexes and securing data access | There is no database in this project. The overlap is in the habits: every message is a small, typed record that is validated before use, and access is gated by a PIN. My next project adds a PostgreSQL back end so I can use this course properly. |
| **CS50P** (Harvard, online) | Python: functions, conditionals, loops, exceptions, libraries, unit tests, file I/O | The server is plain Python: exceptions for dropped Wi-Fi and busy ports, third-party libraries (websockets, PyObjC, pynput, qrcode), `argparse` for `--new-pin`, file I/O and permissions for the PIN file, and a pytest suite. |
| **CS50AI** (Harvard, online) | Search, knowledge, uncertainty, optimisation, machine learning, neural networks and language models | The gesture recogniser is a small hand-written classifier: fixed thresholds decide tap or drag, scroll or pinch, swipe or spread. The next step from the Learning week would be to learn those thresholds from recorded touches. The Language week also explained the transformer models behind the AI tutor I used. |

## Known limitations

- **Older Macs (fix being tested):** on macOS 10.15 Catalina, PyObjC fails to load with a `Symbol not found` error (I tried PyObjC 13.1 and 10.3.2). PyObjC 13 is built for macOS 12 and newer, so on older Macs the server now skips it and uses `server/quartz_ctypes.py`, which calls CoreGraphics directly through Python's built-in `ctypes`. Its tests pass on Apple silicon and Intel Macs running a recent macOS; the next step is a test on my mum's Catalina Mac.
- **Not encrypted:** trusted networks only (see the warning above).
- **Gestures are shortcuts:** Mission Control and Spaces jump straight to the end state instead of following your fingers, and they need the default macOS shortcuts to be switched on.
- **No pressure:** a phone screen cannot measure Force Click, and two-finger rotate and smart zoom are not supported.
- **iPad:** iPadOS keeps four-finger swipes for itself, so swipe the round button instead.
- **Windows:** a normal program cannot control windows that run as administrator (Task Manager, installers), the brightness keys do nothing, and Look Up has no Windows equivalent.
- **Keys that cannot be faked:** Dictation (F5), Do Not Disturb (F6) and airplane mode send plain function keys instead.

## Roadmap

- [ ] A 30-second demo video of the phone and the screen side by side
- [ ] Support older Macs such as my mum's: a `ctypes` backend is written and tested on recent macOS, and is waiting for a test on macOS 10.15
- [ ] An encrypted connection (HTTPS and WSS with a local certificate)
- [ ] A settings panel for speed and natural scrolling, instead of constants in the code
- [ ] Two-finger double-tap for smart zoom
- [ ] Learn gesture thresholds from recorded touches instead of fixed numbers

## Project structure and tests

```text
iphone-trackpad/
├── start.command          Mac: double-click to start
├── start.bat              Windows: double-click to start
├── requirements.txt       Python packages (each one marked for macOS or Windows where needed)
├── server/
│   ├── start.py           one command: both servers, keep awake, address, PIN and QR code
│   ├── http_server.py     serves web/ on port 8000 with caching turned off
│   ├── ws_server.py       WebSocket on port 8765: PIN check, validation, dispatch
│   ├── input_backend.py   picks the macOS or Windows backend; maps jobs to shortcuts
│   ├── mouse.py           macOS pointer: move, click, scroll, drag (Quartz)
│   ├── keyboard.py        macOS keys, modifiers and media keys (Quartz and AppKit)
│   ├── quartz_ctypes.py   CoreGraphics through ctypes, for Macs where PyObjC does not load
│   └── windows_input.py   Windows mouse, keyboard and jobs (pynput)
├── web/
│   └── index.html         the whole phone app: HTML, CSS and JavaScript
├── tests/                 pytest suite: server logic (any system) + the ctypes backend (macOS)
└── docs/                  how it works, the learning journey and the images
```

The tests replace the real mouse and keyboard with a fake that only records calls, so they run on any computer (and on GitHub Actions) without moving your cursor. They cover input validation, the PIN file, the PIN check and lockout, message handling and the page server. On a Mac, extra tests build events with the `ctypes` backend and read them back without posting them; GitHub Actions runs those on an Apple silicon Mac and an Intel Mac.

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest
```

## Similar projects

Polished tools already do this job, such as the Remote Mouse app (a phone app plus a program on the computer) and the open-source [Remote Touchpad](https://github.com/Unrud/remote-touchpad), which also runs in the phone's browser and supports Linux and Windows. I built my own to learn how they work from end to end, and to copy the exact gestures of my own MacBook.

## Acknowledgements

- [websockets](https://github.com/python-websockets/websockets), [PyObjC](https://github.com/ronaldoussoren/pyobjc), [pynput](https://github.com/moses-palmer/pynput) and [qrcode](https://github.com/lincolnloop/python-qrcode), which do the heavy lifting.
- Claude, my tutor for this project.
- My partner, my first user and my best tester.

## License

[MIT](LICENSE) © 2026 Huy Nguyen. Built by Huy Nguyen ([LinkedIn](https://www.linkedin.com/in/huynguyen-cs)), a first-year Computer Science (AI and ML) student at Adelaide University.
