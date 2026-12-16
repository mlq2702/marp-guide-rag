import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def create_health_server(ready, host="0.0.0.0", port=8000):

    class HealthHandler(BaseHTTPRequestHandler):

        def do_GET(self):
            if self.path != "/health":
                self.send_error(404)
                return

            is_ready = ready.is_set()

            payload = {
                "status": "ok" if is_ready else "unavailable",
                "service": "indexing-service"
            }

            body = json.dumps(payload).encode("utf-8")

            self.send_response(200 if is_ready else 503)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return ThreadingHTTPServer((host, port), HealthHandler)