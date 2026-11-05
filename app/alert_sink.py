"""A webhook receiver for Alertmanager that logs every notification it gets.

Alertmanager POSTs a JSON payload to /alerts. The sink prints one line per
alert (status, alertname, severity, namespace) so you can follow deliveries
with `kubectl logs -f`, and GET /alerts returns the last 50 notifications.
"""

import json
import os
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
received = deque(maxlen=50)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        received.append(payload)
        for alert in payload.get("alerts", []):
            labels = alert.get("labels", {})
            print(
                f"{alert.get('status', '?'):8} {labels.get('alertname', '?'):32} "
                f"severity={labels.get('severity', '-')} namespace={labels.get('namespace', '-')}",
                flush=True,
            )
        self._send(200, b"ok\n")

    def do_GET(self):
        if self.path == "/alerts":
            self._send(200, json.dumps(list(received), indent=2).encode(), "application/json")
        elif self.path == "/healthz":
            self._send(200, b"ok\n")
        else:
            self._send(404, b"not found\n")

    def _send(self, status, body, content_type="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"alert-sink listening on :{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
