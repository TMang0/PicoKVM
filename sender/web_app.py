#!/usr/bin/env python3
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from browser_codes import BROWSER_CODES
from discovery import discover_devices
from protocol import PicoKVMConnection, PicoKVMProtocolError, provision
from storage import load, save


HOST = "127.0.0.1"
PORT = 8766
WEB_ROOT = Path(__file__).resolve().parent / "web"


class Controller:
    def __init__(self):
        self.config = load()
        self.connection = None
        self.lock = threading.Lock()

    def status(self):
        return {
            "connected": self.connection is not None,
            "host": self.config.get("host", "192.168.4.1"),
        }

    def provision(self, payload):
        ssid = payload.get("ssid", "")
        password = payload.get("password", "")
        if not isinstance(ssid, str) or not ssid:
            raise ValueError("SSID is required")
        if not isinstance(password, str):
            raise ValueError("Password is invalid")
        provision(ssid, password, self.config["token"])

    def discover(self):
        return [{"host": host, "info": info} for host, info in discover_devices()]

    def connect(self, host):
        if not isinstance(host, str) or not host.strip():
            raise ValueError("Host is required")
        with self.lock:
            self.disconnect_locked()
            self.connection = PicoKVMConnection(host.strip(), self.config["token"])
            self.config["host"] = host.strip()
            save(self.config)

    def disconnect_locked(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def disconnect(self):
        with self.lock:
            self.disconnect_locked()

    def events(self, events):
        if not isinstance(events, list):
            raise ValueError("Invalid events")
        with self.lock:
            if self.connection is None:
                raise ValueError("Not connected")
            try:
                for event in events[:100]:
                    kind = event.get("type")
                    if kind == "move":
                        self.connection.move(event["x"], event["y"])
                    elif kind == "buttons":
                        self.connection.buttons(event["buttons"])
                    elif kind == "wheel":
                        self.connection.wheel(event["delta"])
                    elif kind == "key":
                        code = BROWSER_CODES.get(event.get("code"))
                        if code is not None:
                            self.connection.key(bool(event["pressed"]), code)
                    elif kind == "release":
                        self.connection.release_all()
                    elif kind == "ping":
                        self.connection.ping()
            except (OSError, EOFError, ValueError):
                self.disconnect_locked()
                raise


CONTROLLER = Controller()


class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.send_bytes(
                (WEB_ROOT / "index.html").read_bytes(), "text/html; charset=utf-8"
            )
            return
        if self.path == "/style.css":
            self.send_bytes(
                (WEB_ROOT / "style.css").read_bytes(), "text/css; charset=utf-8"
            )
            return
        if self.path == "/app.js":
            self.send_bytes(
                (WEB_ROOT / "app.js").read_bytes(),
                "application/javascript; charset=utf-8",
            )
            return
        if self.path == "/api/status":
            self.send_json(CONTROLLER.status())
            return
        self.send_error(404)

    def do_POST(self):
        try:
            payload = self.read_json()
            if self.path == "/api/provision":
                CONTROLLER.provision(payload)
                response = {"ok": True}
            elif self.path == "/api/discover":
                response = {"devices": CONTROLLER.discover()}
            elif self.path == "/api/connect":
                CONTROLLER.connect(payload.get("host"))
                response = {"ok": True}
            elif self.path == "/api/disconnect":
                CONTROLLER.disconnect()
                response = {"ok": True}
            elif self.path == "/api/events":
                CONTROLLER.events(payload.get("events", []))
                response = {"ok": True}
            else:
                self.send_error(404)
                return
            self.send_json(response)
        except (OSError, EOFError, ValueError, PicoKVMProtocolError, KeyError) as error:
            self.send_json({"error": str(error)}, status=400)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > 65536:
            raise ValueError("Invalid request size")
        raw = self.rfile.read(length)
        value = json.loads(raw.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Invalid JSON object")
        return value

    def send_json(self, value, status=200):
        data = json.dumps(value).encode("utf-8")
        self.send_bytes(data, "application/json; charset=utf-8", status)

    def send_bytes(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format_string, *args):
        print("{} - {}".format(self.client_address[0], format_string % args))


def main():
    server = ThreadingHTTPServer((HOST, PORT), RequestHandler)
    url = "http://{}:{}/".format(HOST, PORT)
    threading.Timer(0.2, lambda: webbrowser.open(url)).start()
    print("PicoKVM GUI: {}".format(url))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        CONTROLLER.disconnect()
        server.server_close()


if __name__ == "__main__":
    main()
