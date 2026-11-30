# server/http_server.py
import functools
import http.server
from pathlib import Path

PORT = 8000

# TODO 1: find the path to the "web" folder.
# Hint: Path(__file__) is this file. Use .parent twice, then / "web"
WEB_DIR = Path(__file__).parents[1]/'web'
# TODO 2: create a handler that serves files from that folder.
# Hint: functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WEB_DIR))
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WEB_DIR))
# TODO 3: create the server and keep it running.
# Hint: http.server.ThreadingHTTPServer(("0.0.0.0", PORT), handler)
#       then call .serve_forever()
# Why "0.0.0.0"? "127.0.0.1" means "only this Mac". "0.0.0.0" means
# "any device on my Wi-Fi", which the iPhone needs.
server = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), handler)
print(f"Serving on port {PORT}, press Ctrl+C to stop")
server.serve_forever()

