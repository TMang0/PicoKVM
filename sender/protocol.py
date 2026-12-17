import json
import socket


DEFAULT_PORT = 8765


class PicoKVMProtocolError(RuntimeError):
    pass


def device_info(host, port=DEFAULT_PORT, timeout=1.0):
    with socket.create_connection((host, port), timeout=timeout) as connection:
        connection.sendall(b'{"op":"info"}\n')
        return _read_json_line(connection)


def provision(host, ssid, password, token, port=DEFAULT_PORT, timeout=5.0):
    request = {
        "op": "provision",
        "ssid": ssid,
        "password": password,
        "token": token,
    }
    with socket.create_connection((host, port), timeout=timeout) as connection:
        connection.sendall(json.dumps(request).encode("utf-8") + b"\n")
        response = _read_json_line(connection)
    if not response.get("ok"):
        raise PicoKVMProtocolError(response.get("error", "la Pico rechazó la configuración"))
    return response


class PicoKVMConnection:
    def __init__(self, host, token, port=DEFAULT_PORT, timeout=5.0):
        self.host = host
        self.port = port
        self.socket = socket.create_connection((host, port), timeout=timeout)
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.socket.sendall(("AUTH {}\n".format(token)).encode("utf-8"))
        response = _read_line(self.socket)
        if response != b"OK":
            self.close()
            raise PicoKVMProtocolError("autenticación rechazada")

    def move(self, dx, dy):
        dx = max(-32768, min(32767, int(dx)))
        dy = max(-32768, min(32767, int(dy)))
        self.socket.sendall(
            bytes((0x01, dx & 0xFF, (dx >> 8) & 0xFF, dy & 0xFF, (dy >> 8) & 0xFF))
        )

    def buttons(self, mask):
        self.socket.sendall(bytes((0x02, int(mask) & 0x07)))

    def wheel(self, amount):
        amount = max(-127, min(127, int(amount)))
        self.socket.sendall(bytes((0x03, amount & 0xFF)))

    def key(self, pressed, code):
        self.socket.sendall(bytes((0x04, 1 if pressed else 0, code)))

    def release_all(self):
        self.socket.sendall(bytes((0x05,)))

    def ping(self):
        self.socket.sendall(bytes((0x06,)))

    def close(self):
        if self.socket is not None:
            try:
                self.release_all()
            except OSError:
                pass
            self.socket.close()
            self.socket = None


def _read_line(connection):
    buffer = bytearray()
    while True:
        chunk = connection.recv(1)
        if not chunk:
            raise PicoKVMProtocolError("la Pico cerró la conexión")
        if chunk == b"\n":
            return bytes(buffer)
        buffer.extend(chunk)
        if len(buffer) > 4096:
            raise PicoKVMProtocolError("respuesta demasiado grande")


def _read_json_line(connection):
    raw = _read_line(connection)
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PicoKVMProtocolError("respuesta inválida de la Pico") from error
    if not isinstance(value, dict):
        raise PicoKVMProtocolError("respuesta JSON inesperada")
    return value

