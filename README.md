# iphone-trackpad
Use an iPhone or iPad as a wireless trackpad and keyboard for a Mac or a Windows PC on the same Wi-Fi (Python, WebSocket and a web page, no app to install on the phone).

## Quick start

**On the computer**

| | Mac | Windows |
| --- | --- | --- |
| Needs | Python 3 | Python 3 from [python.org](https://www.python.org/downloads/) (tick "Add python.exe to PATH") |
| Start | Double-click `start.command` | Double-click `start.bat` |
| First run | Allow Terminal in System Settings > Privacy & Security > Accessibility | Allow Python on **Private** networks when the firewall asks, and set the Wi-Fi to Private |

The window shows the address, a 6-digit PIN and a QR code. The first run creates `.venv` and installs the packages.

**On the phone**

1. Scan the QR code with the Camera app (or open the address in Safari and type the PIN).
2. Optional: Safari > Share > Add to Home Screen, for a full-screen app.

## What it does

- Trackpad: move, tap to click, two-finger scroll with inertia, pinch to zoom, three-finger drag, four-finger swipes (Mission Control / Task View, Spaces / virtual desktops).
- Keyboard: a MacBook Air layout and a Windows laptop layout. The page picks the one that matches the computer; hold the round button to switch.
- Security: a PIN is required before any input is accepted. Use it on your own Wi-Fi or hotspot only (the connection is not encrypted).
