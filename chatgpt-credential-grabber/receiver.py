"""
ChatGPT Credential Receiver
============================
Tiny local HTTP server that receives credentials from the Chrome extension
and saves them to token.txt and cookies.txt in the current directory.

Usage:
  python receiver.py

Then click "Save to files" in the Chrome extension popup.
The server runs until you press Ctrl+C.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 7842
SAVE_DIR = os.getcwd()


class Handler(BaseHTTPRequestHandler):

    def do_OPTIONS(self):
        # Handle CORS preflight from the extension
        self.send_response(200)
        self._cors_headers()
        self.end_headers()

    def do_POST(self):
        if self.path != "/save":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        body   = self.rfile.read(length)

        try:
            data    = json.loads(body)
            token   = data.get("token", "").strip()
            cookies = data.get("cookies", "").strip()

            if not token or not cookies:
                self.send_response(400)
                self._cors_headers()
                self.end_headers()
                self.wfile.write(b"Missing token or cookies")
                return

            token_path   = os.path.join(SAVE_DIR, "token.txt")
            cookies_path = os.path.join(SAVE_DIR, "cookies.txt")

            with open(token_path,   "w", encoding="utf-8", newline="") as f:
                f.write(token)
            with open(cookies_path, "w", encoding="utf-8", newline="") as f:
                f.write(cookies)

            print(f"  [OK] token.txt   ({len(token)} chars)")
            print(f"  [OK] cookies.txt ({len(cookies)} chars)")

            self.send_response(200)
            self._cors_headers()
            self.end_headers()
            self.wfile.write(b"Saved")

        except Exception as e:
            print(f"  [ERROR] {e}")
            self.send_response(500)
            self._cors_headers()
            self.end_headers()
            self.wfile.write(str(e).encode())

    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin",  "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def log_message(self, fmt, *args):
        # Suppress default access log noise
        pass


if __name__ == "__main__":
    print(f"ChatGPT Credential Receiver")
    print(f"Listening on http://localhost:{PORT}")
    print(f"Saving files to: {SAVE_DIR}")
    print(f"Press Ctrl+C to stop.\n")
    server = HTTPServer(("localhost", PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
