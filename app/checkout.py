"""A small checkout service that exposes Prometheus metrics on /metrics.

POST /checkout simulates a payment call. A share of requests fail with a 502
to stand in for a flaky payment provider, so the error-rate alert has
something to fire on. Set ERROR_RATE to change the share (default 0.15).
"""

import os
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

ERROR_RATE = float(os.environ.get("ERROR_RATE", "0.15"))
PORT = int(os.environ.get("PORT", "8080"))

REQUESTS = Counter(
    "checkout_requests_total",
    "Checkout requests handled, by outcome.",
    ["method", "status"],
)
DURATION = Histogram(
    "checkout_request_duration_seconds",
    "Time spent handling a checkout request.",
    buckets=(0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            body = generate_latest()
            self._send(200, body, CONTENT_TYPE_LATEST)
        elif self.path == "/healthz":
            self._send(200, b"ok\n")
        else:
            self._send(404, b"not found\n")

    def do_POST(self):
        if self.path != "/checkout":
            self._send(404, b"not found\n")
            return
        start = time.perf_counter()
        time.sleep(random.uniform(0.02, 0.3))  # the payment provider call
        status = 502 if random.random() < ERROR_RATE else 200
        DURATION.observe(time.perf_counter() - start)
        REQUESTS.labels(method="POST", status=str(status)).inc()
        self._send(status, b"payment declined\n" if status == 502 else b"order placed\n")

    def _send(self, status, body, content_type="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
