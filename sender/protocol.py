import json
import socket
import subprocess
import sys
from pathlib import Path

from secure import (
    NONCE_SIZE,
    SecureChannel,
    derive_keys,
    hmac_sha256,
    random_nonce,
)


DEFAULT_PORT = 8765
HELLO = b"PICOKVM-SECURE-1\n"


class PicoKVMProtocolError(RuntimeError):
    pass


def device_info(host, port=DEFAULT_PORT, timeout=1.0):
    with socket.create_connection((host, port), timeout=timeout) as connection:
        connection.sendall(b'{"op":"info"}\n')
        return _read_json_line(connection)


def provision(ssid, password, token):
    volume = circuitpy_volume()
    if volume is None:
        raise PicoKVMProtocolError(
            "No se encuentra CIRCUITPY. Conecta la Pico al PC emisor."
        )
    request = {
        "ssid": ssid,
        "password": password,
        "token": token,
    }
    destination = volume / "provision.json"
    temporary = volume / "provision.tmp"
    with temporary.open("w", encoding="utf-8") as file:
        json.dump(request, file)
        file.write("\n")
    temporary.replace(destination)
    return {"ok": True}


class PicoKVMConnection:
    def __init__(self, host, token, port=DEFAULT_PORT, timeout=5.0):
        self.host = host
        self.port = port
        self.channel = None
        self.socket = socket.create_connection((host, port), timeout=timeout)
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.socket.sendall(HELLO)
        server_nonce = _receive_exact(self.socket, NONCE_SIZE)
        client_nonce = random_nonce()
        master_key = token.encode("ascii")
        proof = hmac_sha256(
            master_key, b"PicoKVM auth " + server_nonce + client_nonce
        )
        self.socket.sendall(client_nonce + proof)
        if _read_line(self.socket) != b"OK":
            self.close()
            raise PicoKVMProtocolError("autenticación rechazada")
        encryption_key, mac_key = derive_keys(
            master_key, server_nonce, client_nonce
        )
        self.channel = SecureChannel(self.socket, encryption_key, mac_key)

    def move(self, dx, dy):
        dx = max(-32768, min(32767, int(dx)))
        dy = max(-32768, min(32767, int(dy)))
        self.channel.encrypt(
            bytes((0x01, dx & 0xFF, (dx >> 8) & 0xFF, dy & 0xFF, (dy >> 8) & 0xFF))
        )

    def buttons(self, mask):
        self.channel.encrypt(bytes((0x02, int(mask) & 0x07)))

    def wheel(self, amount):
        amount = max(-127, min(127, int(amount)))
        self.channel.encrypt(bytes((0x03, amount & 0xFF)))

    def key(self, pressed, code):
        self.channel.encrypt(bytes((0x04, 1 if pressed else 0, code)))

    def release_all(self):
        self.channel.encrypt(bytes((0x05,)))

    def ping(self):
        self.channel.encrypt(bytes((0x06,)))

    def close(self):
        if self.socket is not None:
            if self.channel is not None:
                try:
                    self.release_all()
                except (OSError, EOFError, ValueError):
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


def _receive_exact(connection, length):
    output = bytearray()
    while len(output) < length:
        chunk = connection.recv(length - len(output))
        if not chunk:
            raise PicoKVMProtocolError("la Pico cerró la conexión")
        output.extend(chunk)
    return bytes(output)


def _read_json_line(connection):
    raw = _read_line(connection)
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PicoKVMProtocolError("respuesta inválida de la Pico") from error
    if not isinstance(value, dict):
        raise PicoKVMProtocolError("respuesta JSON inesperada")
    return value


def circuitpy_volume():
    windows = _windows_volume("CIRCUITPY")
    if windows is not None:
        return windows
    for candidate in (
        Path("/Volumes/CIRCUITPY"),
        Path("/media/CIRCUITPY"),
        Path("/mnt/CIRCUITPY"),
    ):
        if candidate.exists():
            return candidate
    return None


def _windows_volume(label):
    if sys.platform != "win32":
        return None
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-Volume -FileSystemLabel '{}').DriveLetter".format(label),
        ],
        text=True,
        capture_output=True,
    )
    drive = result.stdout.strip()
    if result.returncode == 0 and len(drive) == 1:
        return Path("{}:\\".format(drive))
    return None

