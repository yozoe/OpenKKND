#!/usr/bin/env python3
"""Serves build-mac/ on localhost, with the original game files under /data/.

Saves written by the game go to SAVES and take precedence over the original files,
which are never modified.
"""
import functools
import http.server
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build-mac")
DATA = os.environ.get("OPENKKND_DATA_DIR", os.path.join(ROOT, "bin"))
SAVES = os.environ.get(
    "OPENKKND_SAVE_DIR", os.path.expanduser("~/Library/Application Support/OpenKKND"))
SAVE_NAME = re.compile(r"(save\.lst|game\d+\.sav|kknd\.sve)", re.IGNORECASE)
MAX_SAVE_BYTES = 64 * 1024 * 1024


class Handler(http.server.SimpleHTTPRequestHandler):
    def data_path(self, path):
        """Path relative to /data/, or None when something else is requested."""
        relative = os.path.relpath(super().translate_path(path), BUILD)
        if relative.startswith("debug" + os.sep + "data" + os.sep):     # the debug page: the same files
            relative = os.path.relpath(relative, "debug")
        if relative == "data" or relative.startswith("data" + os.sep):
            return os.path.relpath(relative, "data")
        return None

    def saves(self, path):
        """The debug page has a folder of its own, so that it never touches the saved games of the player."""
        return os.path.join(SAVES, "debug") if path.startswith("/debug/") else SAVES

    def translate_path(self, path):
        relative = self.data_path(path)
        if relative is None:
            return super().translate_path(path)
        saved = os.path.join(self.saves(path), relative)
        if SAVE_NAME.fullmatch(relative) and os.path.exists(saved):
            return saved
        return os.path.normpath(os.path.join(DATA, relative))

    def do_GET(self):
        """The first bytes of a game file when only they are asked for (Range: bytes=0-63), everything else as usual."""
        wanted = re.fullmatch(r"bytes=0-(\d{1,9})", self.headers.get("Range", ""))
        path = self.translate_path(self.path)
        if not wanted or self.data_path(self.path) is None or not os.path.isfile(path):
            return super().do_GET()
        with open(path, "rb") as file:
            size = os.fstat(file.fileno()).st_size
            part = file.read(int(wanted[1]) + 1)
        if not part:
            return super().do_GET()
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes 0-{len(part) - 1}/{size}")
        self.send_header("Content-Length", str(len(part)))
        self.end_headers()
        self.wfile.write(part)

    def do_PUT(self):
        relative = self.data_path(self.path)
        size = int(self.headers.get("Content-Length", -1))
        # only the game page itself may write, not some other site open in the browser
        port = self.server.server_address[1]
        origins = (f"http://localhost:{port}", f"http://127.0.0.1:{port}")
        if self.headers.get("Origin") not in origins or not relative or not SAVE_NAME.fullmatch(relative):
            return self.send_error(403)
        if not 0 <= size <= MAX_SAVE_BYTES:
            return self.send_error(400)
        os.makedirs(self.saves(self.path), exist_ok=True)
        target = os.path.join(self.saves(self.path), relative)
        with open(target + ".tmp", "wb") as file:
            file.write(self.rfile.read(size))
        os.replace(target + ".tmp", target)
        self.send_response(204)
        self.end_headers()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    handler = functools.partial(Handler, directory=BUILD)
    print(f"http://localhost:{port}/", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
