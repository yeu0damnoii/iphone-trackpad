# Security

iPhone Trackpad lets a phone control a computer's mouse and keyboard, so security matters even for a small personal project.

## What it is designed for

A home network or your own phone hotspot: the people on the network are trusted, but not every device on it is. It is not designed to be exposed to the internet. Never port-forward ports 8000 or 8765.

## What is protected

- **No input without the PIN.** The first message on every connection must be the right six-digit PIN. Nothing else is processed before that, and a phone that sends nothing is disconnected after 30 seconds.
- **Guessing is slow.** Each wrong PIN costs one second, and five wrong PINs in a row lock that device out for 60 seconds.
- **The check leaks no timing.** The PIN is compared with `hmac.compare_digest`.
- **The PIN stays private.** It is generated with Python's `secrets` module and saved in your home folder (permissions 600 on macOS), never inside the project, so it cannot end up on GitHub. In the QR code it travels after `#`, a part of the address that browsers never send to a server, and the page removes it from history.
- **Messages are validated.** Numbers must be finite and within limits, names must be known, and messages over 4 KB are refused.
- **Un-pairing.** `start.command --new-pin` (or `start.bat --new-pin`) makes a new PIN, so every paired phone has to enter it again.

## What is not protected

- **The connection is not encrypted** (`ws://`). Anyone who can read your network traffic can see the PIN and every key you type. Use a trusted network, and do not type passwords through the phone keyboard on shared Wi-Fi.
- **Anyone with the PIN has full control** of the mouse and keyboard while the server runs. Stop the server (Ctrl+C or close the window) when you are not using it.

## Reporting a problem

If you find a security problem, please do not post the details in a public issue. Open an issue titled "Security contact" without details, and I will reply with a private way to share them.
