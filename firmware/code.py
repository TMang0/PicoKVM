import json
import os
import time

import microcontroller
import socketpool
import storage
import usb_hid
import wifi
from secure import (
    NONCE_SIZE,
    SecureChannel,
    constant_time_equal,
    derive_keys,
    hmac_sha256,
)


PORT = 8765
CONFIG_PATH = "/config.json"
PROVISION_PATH = "/provision.json"
HELLO = b"PICOKVM-SECURE-1\n"
WATCHDOG_TIMEOUT = 8


def log(message):
    print("PicoKVM:", message)


def feed_watchdog():
    microcontroller.watchdog.timeout = WATCHDOG_TIMEOUT
    microcontroller.watchdog.feed()


def load_json(path):
    try:
        with open(path, "r") as file:
            return json.load(file)
    except (OSError, ValueError):
        return None


def load_config():
    config = load_json(CONFIG_PATH)
    if not isinstance(config, dict):
        return None
    if (
        isinstance(config.get("ssid"), str)
        and isinstance(config.get("password"), str)
        and isinstance(config.get("token"), str)
        and len(config["token"]) == 64
    ):
        return config
    return None


def provision_from_usb():
    while True:
        config = load_json(PROVISION_PATH)
        if config is not None:
            try:
                storage.remount("/", readonly=False)
            except RuntimeError:
                log("archivo detectado; reiniciando en modo privado")
                time.sleep(0.5)
                microcontroller.reset()
            if (
                isinstance(config.get("ssid"), str)
                and 0 < len(config["ssid"]) <= 64
                and isinstance(config.get("password"), str)
                and len(config["password"]) <= 128
                and isinstance(config.get("token"), str)
                and len(config["token"]) == 64
            ):
                with open(CONFIG_PATH, "w") as file:
                    json.dump(config, file)
                os.remove(PROVISION_PATH)
                log("configuracion recibida por USB; reiniciando")
                time.sleep(0.5)
                microcontroller.reset()
            os.remove(PROVISION_PATH)
            log("archivo de configuracion invalido")
        time.sleep(1)


def connect_wifi(config):
    for attempt in range(3):
        feed_watchdog()
        try:
            if wifi.radio.connected:
                wifi.radio.stop_station()
            wifi.radio.connect(config["ssid"], config["password"], timeout=6)
            log("Wi-Fi conectado, IP {}".format(wifi.radio.ipv4_address))
            return True
        except (ConnectionError, OSError) as error:
            log("intento Wi-Fi {} fallido: {}".format(attempt + 1, error))
            feed_watchdog()
            time.sleep(2)
            feed_watchdog()
    return False


def receive_exact(client, length):
    data = bytearray()
    while len(data) < length:
        chunk = socket_recv(client, length - len(data))
        if not chunk:
            raise EOFError()
        data.extend(chunk)
    return bytes(data)


def send_exact(client, data):
    remaining = bytes(data)
    while remaining:
        sent = client.send(remaining)
        if sent <= 0:
            raise EOFError()
        remaining = remaining[sent:]


def receive_line(client, limit=1024):
    data = bytearray()
    while len(data) < limit:
        chunk = socket_recv(client, 1)
        if not chunk:
            raise EOFError()
        if chunk == b"\n":
            return bytes(data)
        data.extend(chunk)
    raise ValueError("peticion demasiado grande")


def socket_recv(client, length):
    try:
        return client.recv(length)
    except AttributeError:
        buffer = bytearray(length)
        received = client.recv_into(buffer)
        return bytes(buffer[:received])


class HidController:
    def __init__(self):
        self.keyboard = None
        self.mouse = None
        for device in usb_hid.devices:
            if device.usage_page == 0x01 and device.usage == 0x06:
                self.keyboard = device
            elif device.usage_page == 0x01 and device.usage == 0x02:
                self.mouse = device
        if self.keyboard is None or self.mouse is None:
            raise RuntimeError("faltan interfaces HID de teclado o raton")
        self.pressed = set()
        self.buttons = 0

    def update_keyboard(self):
        keys = [code for code in self.pressed if code < 0xE0][:6]
        modifiers = 0
        for code in self.pressed:
            if 0xE0 <= code <= 0xE7:
                modifiers |= 1 << (code - 0xE0)
        self.keyboard.send_report(
            bytes([modifiers, 0] + keys + [0] * (6 - len(keys)))
        )

    def key(self, pressed, code):
        if 0 < code < 0xF0:
            if pressed:
                self.pressed.add(code)
            else:
                self.pressed.discard(code)
            self.update_keyboard()

    def move(self, dx, dy):
        self.mouse.send_report(bytes((self.buttons, dx & 0xFF, dy & 0xFF, 0)))

    def set_buttons(self, buttons):
        self.buttons = buttons & 0x07
        self.mouse.send_report(bytes((self.buttons, 0, 0, 0)))

    def wheel(self, amount):
        self.mouse.send_report(bytes((self.buttons, 0, 0, amount & 0xFF)))

    def release_all(self):
        self.pressed.clear()
        self.update_keyboard()
        self.buttons = 0
        self.mouse.send_report(bytes((0, 0, 0, 0)))


def authenticate(client, token):
    first_line = receive_line(client) + b"\n"
    if first_line.startswith(b"{"):
        try:
            request = json.loads(first_line.decode("utf-8"))
        except ValueError:
            return None
        if request.get("op") == "info":
            response = {
                "ok": True,
                "name": "PicoKVM",
                "ip": str(wifi.radio.ipv4_address),
                "mode": "station",
            }
            send_exact(client, json.dumps(response).encode("utf-8") + b"\n")
            return None
    if first_line != HELLO:
        return None
    server_nonce = os.urandom(NONCE_SIZE)
    send_exact(client, server_nonce)
    client_nonce = receive_exact(client, NONCE_SIZE)
    proof = receive_exact(client, 32)
    master_key = token.encode("ascii")
    expected = hmac_sha256(
        master_key, b"PicoKVM auth " + server_nonce + client_nonce
    )
    if not constant_time_equal(proof, expected):
        send_exact(client, b"DENIED\n")
        return None
    encryption_key, mac_key = derive_keys(master_key, server_nonce, client_nonce)
    send_exact(client, b"OK\n")
    return SecureChannel(client, encryption_key, mac_key, receiving=True)


def process_event(channel, hid):
    event = channel.decrypt()
    kind = event[0]
    if kind == 0x01 and len(event) == 5:
        dx = int.from_bytes(event[1:3], "little", signed=True)
        dy = int.from_bytes(event[3:5], "little", signed=True)
        while dx or dy:
            step_x = max(-127, min(127, dx))
            step_y = max(-127, min(127, dy))
            hid.move(step_x, step_y)
            dx -= step_x
            dy -= step_y
    elif kind == 0x02 and len(event) == 2:
        hid.set_buttons(event[1])
    elif kind == 0x03 and len(event) == 2:
        value = event[1] - 256 if event[1] > 127 else event[1]
        hid.wheel(value)
    elif kind == 0x04 and len(event) == 3:
        hid.key(bool(event[1]), event[2])
    elif kind == 0x05 and len(event) == 1:
        hid.release_all()
    elif kind == 0x06 and len(event) == 1:
        pass
    else:
        raise ValueError("tipo o tamano de mensaje invalido")


def serve(config, hid):
    while wifi.radio.connected:
        feed_watchdog()
        pool = socketpool.SocketPool(wifi.radio)
        server = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
        server.setsockopt(pool.SOL_SOCKET, pool.SO_REUSEADDR, 1)
        server.settimeout(2)
        server.bind((str(wifi.radio.ipv4_address), PORT))
        server.listen(1)
        log("escuchando en {}:{}".format(wifi.radio.ipv4_address, PORT))
        while wifi.radio.connected:
            client = None
            try:
                feed_watchdog()
                client, address = server.accept()
                log("conexion desde {}".format(address))
                client.settimeout(15)
                channel = authenticate(client, config["token"])
                if channel is not None:
                    while wifi.radio.connected:
                        feed_watchdog()
                        process_event(channel, hid)
            except EOFError:
                feed_watchdog()
                log("cliente desconectado")
            except OSError as error:
                feed_watchdog()
                if wifi.radio.connected and "timed out" not in str(error).lower():
                    log("sesion terminada: {}".format(error))
                if client is not None:
                    break
            except ValueError as error:
                feed_watchdog()
                log("sesion rechazada: {}".format(error))
            finally:
                hid.release_all()
                if client is not None:
                    client.close()
        server.close()
        feed_watchdog()


config = load_config()
hid = HidController()
if config is None:
    log("esperando provision.json en CIRCUITPY")
    provision_from_usb()

while True:
    feed_watchdog()
    if connect_wifi(config):
        log("credenciales verificadas")
        serve(config, hid)
        log("Wi-Fi perdido; reconectando")
    else:
        log("sin Wi-Fi; nuevo intento en 10 segundos")
    time.sleep(5)
    feed_watchdog()

