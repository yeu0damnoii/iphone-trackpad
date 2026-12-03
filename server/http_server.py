"""
http_server.py - serves the web page (web/index.html) to the phone on port 8000.

The only change from a plain file server: it tells the browser "never keep an old
copy" (Cache-Control: no-store). Without that, Safari and Home Screen web apps can
keep showing an older index.html even after you edited it.

Run:  cd ~/Desktop/iphone-trackpad/server && python3 http_server.py
"""
import functools
import http.server
from pathlib import Path

PORT = 8000
WEB_DIR = Path(__file__).resolve().parent.parent / "web"   # server/../web


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    """The normal file server, plus one extra header on every reply."""

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    # functools.partial "pre-fills" the directory argument, because the server
    # creates a new handler object for every request and only passes the request.
    handler = functools.partial(NoCacheHandler, directory=str(WEB_DIR))
    with http.server.ThreadingHTTPServer(("0.0.0.0", PORT), handler) as server:
        print(f"Serving {WEB_DIR} on http://<your-mac-ip>:{PORT}  (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()