"""Minimal Supervisor API: serves the add-on options that bashio asks for."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OPTIONS = json.loads(os.environ["OPTIONS"])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data = OPTIONS if self.path == "/addons/self/options/config" else {}
        body = json.dumps({"result": "ok", "data": data}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("0.0.0.0", 80), Handler).serve_forever()
