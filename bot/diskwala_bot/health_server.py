"""Minimal HTTP health endpoint required by Render Web Services."""

import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/health", "/healthz"):
            self.send_error(404)
            return

        body = b"ok\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format, *_args):
        # Keep routine health probes out of application logs.
        return


def start_health_server(port=None):
    """Start a small threaded health server on Render's assigned PORT."""
    if port is None:
        raw_port = os.environ.get("PORT", "10000")
        try:
            port = int(raw_port)
        except (TypeError, ValueError) as exc:
            raise RuntimeError("PORT must be a valid integer") from exc

    if not 0 <= port <= 65535:
        raise RuntimeError("PORT must be between 1 and 65535")

    server = ThreadingHTTPServer(("0.0.0.0", port), _HealthHandler)
    server.daemon_threads = True
    thread = Thread(target=server.serve_forever, name="render-health", daemon=True)
    thread.start()
    return server, thread
