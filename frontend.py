"""
Frontend Web Server — no external dependencies
Usage: python frontend.py
Then open http://localhost:8080
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import json, socket, os
from protocol import MSG_REGISTER, MSG_QUERY_CARS, MSG_START_RENTAL, MSG_END_RENTAL, send_msg, recv_msg

BACKEND = ("localhost", 9000)


def backend_request(client_id: str, msg_id: int, payload: dict) -> dict:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect(BACKEND)
        send_msg(s, client_id, msg_id, payload)
        return recv_msg(s)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass  # silence access logs

    def _send(self, code: int, body: dict):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            path = os.path.join(os.path.dirname(__file__), "templates", "index.html")
            with open(path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", len(content))
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))
        client_id = body.get("client_id", "")

        try:
            if self.path == "/login":
                resp = backend_request(client_id, MSG_REGISTER, {
                    "name": body["name"], "license_number": body["license_number"]
                })
            elif self.path == "/cars":
                resp = backend_request(client_id, MSG_QUERY_CARS, {})
            elif self.path == "/start":
                resp = backend_request(client_id, MSG_START_RENTAL, {"vin": body["vin"]})
            elif self.path == "/end":
                resp = backend_request(client_id, MSG_END_RENTAL, {"vin": body["vin"]})
            else:
                self._send(404, {"message": "Not found"})
                return
            self._send(200, resp)
        except Exception as e:
            self._send(500, {"msg_id": 5, "payload": {"message": str(e)}})


if __name__ == "__main__":
    print("[FRONTEND] Serving at http://localhost:8080")
    HTTPServer(("localhost", 8080), Handler).serve_forever()
