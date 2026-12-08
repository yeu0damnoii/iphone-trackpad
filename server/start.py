"""
start.py - ONE command that does everything:
  1. starts the page server (port 8000) and the WebSocket server (port 8765)
  2. keeps the Mac awake while it runs
  3. prints the address, the PIN and a QR code to scan with the iPhone Camera

Run:  python3 server/start.py             (or double-click start.command on a Mac,
                                          start.bat on Windows)
      python3 server/start.py --new-pin   (new PIN: every phone has to enter it again)
"""
import argparse
import asyncio
import ctypes
import os
import socket
import subprocess
import sys

import http_server
import input_backend
import ws_server

IS_WINDOWS = sys.platform == "win32"


def local_hostname():
    """
    The Mac's Bonjour name, e.g. "Huys-MacBook-Air.local".
    Unlike the IP address it never changes, so a Home Screen icon made with it
    keeps working on any Wi-Fi or hotspot.
    Windows answers to such names less reliably, so there we show the IP only.
    """
    if IS_WINDOWS:
        return None
    try:
        result = subprocess.run(["scutil", "--get", "LocalHostName"],
                                capture_output=True, text=True, check=True)
        return result.stdout.strip() + ".local"
    except (OSError, subprocess.CalledProcessError):
        return None


def local_ip():
    """
    The Mac's IP address on the current network.
    Trick: "connect" a UDP socket to some address (UDP sends nothing when connecting)
    and ask which local address the system chose for it.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def keep_awake():
    """
    Mac: caffeinate -i stops the Mac from sleeping when idle, and
    -w <our process id> makes caffeinate stop by itself when this program stops.
    Windows: SetThreadExecutionState asks Windows not to sleep while this
    program runs; the request ends by itself when the program stops.
    """
    if IS_WINDOWS:
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
        return
    try:
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])
    except OSError:
        print("  (caffeinate not found: the Mac may go to sleep)")


def print_qr(text):
    """Draw a QR code in the Terminal. Needs:  pip install qrcode"""
    try:
        import qrcode
    except ImportError:
        print("  (run  pip install qrcode  to get a QR code here)")
        return
    if IS_WINDOWS:
        os.system("")   # turns on colour codes in the Windows console, so the QR draws
    qr = qrcode.QRCode(border=2)
    qr.add_data(text)
    # tty=True paints its own black and white, so it scans on light AND dark Terminal themes
    qr.print_ascii(tty=sys.stdout.isatty())


def main():
    parser = argparse.ArgumentParser(description="Start iPhone Trackpad")
    parser.add_argument("--new-pin", action="store_true",
                        help="make a new PIN (every phone must enter it again)")
    args = parser.parse_args()

    pin = ws_server.load_or_create_pin(new=args.new_pin)
    try:
        http_server.start_in_background()
    except OSError:
        print("Port 8000 is busy: is iPhone Trackpad already running in another window?")
        sys.exit(1)
    keep_awake()

    host = local_hostname()
    ip = local_ip()
    url = f"http://{host or ip}:{http_server.PORT}"

    print()
    print(f"  iPhone Trackpad is running on {ws_server.OS_NAME}   (Ctrl+C to stop)")
    if input_backend.BACKEND == "ctypes":
        print("  (PyObjC is not available here, so it uses the built-in ctypes backend)")
    print()
    print(f"  On your iPhone / iPad open:  {url}")
    if host:
        print(f"  If that does not load:       http://{ip}:{http_server.PORT}")
    print(f"  PIN:                         {pin[:3]} {pin[3:]}")
    print()
    if IS_WINDOWS:
        print("  First run on Windows: if a firewall window appears, allow Python on")
        print("  PRIVATE networks, and set this Wi-Fi to Private (Settings > Network &")
        print("  internet > Wi-Fi > your network), or the phone cannot connect.")
        print()
    print("  Or scan this with the iPhone Camera (it fills in the PIN for you):")
    # The PIN goes after "#": that part of an address is never sent to the server,
    # the page reads it, saves it, then removes it from the address bar.
    print_qr(f"{url}/#pin={pin}")

    try:
        asyncio.run(ws_server.serve(pin))
    except OSError:
        print("Port 8765 is busy: is iPhone Trackpad already running in another window?")
    except KeyboardInterrupt:
        print("\n  Stopped. Bye!")


if __name__ == "__main__":
    main()