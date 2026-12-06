"""The page server: serves web/index.html and tells Safari never to keep an old copy."""
import threading
import urllib.request

import http_server


def test_page_is_served_with_no_caching():
    server = http_server.make_server(port=0)            # port 0 = any free port
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as reply:
            body = reply.read().decode()
            assert reply.status == 200
            assert reply.headers["Cache-Control"] == "no-store"
        assert "<title>Trackpad</title>" in body
    finally:
        server.shutdown()
        server.server_close()
