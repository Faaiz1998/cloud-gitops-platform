from http.server import ThreadingHTTPServer
from prometheus_client import Counter, MetricsHandler

REQUESTS = Counter("app_requests_total", "Requests served", ["path"])

class Handler(MetricsHandler):
    def do_GET(self):
        if self.path == "/metrics":
            return super().do_GET()
        if self.path not in ("/", "/health"):
            return self.send_error(404)
        REQUESTS.labels(self.path).inc()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok\n" if self.path == "/health" else b"Hello from cloud-gitops\n")

ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
