"""The track editor (tools/track_editor.html) for tests in the built-in browser: serves the page and the sandbox's game data on this PC only.

usage: track_editor_serve.py [port]      then in the page:  useArchive(await (await fetch("/dat")).blob())"""
import http.server
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "..", "..", "tools", "track_editor.html")
DAT = os.path.join(HERE, "..", "game", "data", "mhk2-00.dat")


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/dat":
            data, kind = open(DAT, "rb").read(), "application/octet-stream"
        elif self.path == "/points":                            # points and where the game's code puts them (track_host.py), for a comparison
            data, kind = open(os.path.join(HERE, "..", "work", "cmp.json"), "rb").read(), "application/json"
        elif self.path == "/":
            data, kind = open(PAGE, "rb").read().replace(b"connect-src 'none'", b"connect-src 'self'"), "text/html; charset=utf-8"
        else:
            return self.send_error(404)
        self.send_response(200)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(data))), ("Cache-Control", "no-store")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8741), Handler).serve_forever()
