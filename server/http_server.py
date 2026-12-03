"""
http_server.py - serves the web page (web/index.html) to the phone on port 8000.

The only change from a plain file server: it tells the browser "never keep an old
copy" (Cache-Control: no-store). Without that, Safari and Home Screen web apps can
keep showing an older index.html even after you edited it.

Normally started by start.py. On its own:  python3 http_server.py
"""
import functools
import http.server
import threading
from pathlib import Path

PORT = 8000
WEB_DIR = Path(__file__).resolve().parent.parent / "web"   # server/../web


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    """The normal file server, plus one extra header on every reply."""

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass                    # don't print a line for every page load


def make_server(port=PORT):
    # functools.partial "pre-fills" the directory argument, because the server
    # creates a new handler object for every request and only passes the request.
    handler = functools.partial(NoCacheHandler, directory=str(WEB_DIR))
    return http.server.ThreadingHTTPServer(("0.0.0.0", port), handler)


def start_in_background(port=PORT):
    """
    Run the page server in a background thread, so ONE program (start.py) can run
    both servers. daemon=True: the thread stops by itself when the program stops.
    """
    server = make_server(port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    with make_server() as server:
        print(f"Serving {WEB_DIR} on port {PORT}  (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")