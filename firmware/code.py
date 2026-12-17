import json
import time

import ipaddress
import microcontroller
import socketpool
import usb_hid
import wifi


PORT = 8765
CONFIG_PATH = "/config.json"
SETUP_SSID = "PicoKVM-Setup"
SETUP_PASSWORD = "picokvm-setup"


def log(message):
    print("PicoKVM:", message)


def load_config():
    try:
        with open(CONFIG_PATH, "r") as file:
            config = json.load(file)
        if (
            isinstance(config.get("ssid"), str)
            and isinstance(config.get("password"), str)
            and isinstance(config.get("token"), str)
        ):
            return config
    except OSError:
        pass
    except ValueError as error:
        log("configuracion invalida: {}".format(error))
    return None


def save_config(config):
    with open(CONFIG_PATH, "w") as file:
        json.dump(config, file)


def network_info():
    if wifi.radio.connected:
        return str(wifi.radio.ipv4_address), "station"
    return str(wifi.radio.ipv4_address_ap), "setup"


def connect_wifi(config):
    try:
        wifi.radio.connect(config["ssid"], config["password"], timeout=12)
        log("Wi-Fi conectado, IP {}".format(wifi.radio.ipv4_address))
        return True
    except ConnectionError as error:
        log("no se pudo conectar a Wi-Fi: {}".format(error))
        return False


def start_setup_ap():
    if wifi.radio.ap_active:
        wifi.radio.stop_ap()
    wifi.radio.start_ap(SETUP_SSID, SETUP_PASSWORD)
    log("modo configuracion {} {}".format(SETUP_SSID, wifi.radio.ipv4_address_ap))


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

    @staticmethod
    def modifier(code):
        if 0xE0 <= code <= 0xE7:
            return 1 << (code - 0xE0)
        return 0

    def update_keyboard(self):
        normal_keys = [code for code in self.pressed if code < 0xE0]
        normal_keys = normal_keys[:6]
        modifiers = 0
        for code in self.pressed:
            modifiers |= self.modifier(code)
        report = bytes([modifiers, 0] + normal_keys + [0] * (6 - len(normal_keys)))
        self.keyboard.send_report(report)

    def key(self, pressed, code):
        if not 0 < code < 0xF0:
            return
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


def receive_line(client, limit=1024):
    data = bytearray()
    while len(data) < limit:
        chunk = client.recv(min(128, limit - len(data)))
        if not chunk:
            raise EOFError()
        newline = chunk.find(b"\n")
        if newline >= 0:
            data.extend(chunk[:newline])
            return bytes(data).decode("utf-8")
        data.extend(chunk)
    raise ValueError("peticion demasiado grande")


def send_json(client, value):
    client.send(json.dumps(value).encode("utf-8") + b"\n")


def setup_session(client):
    request = json.loads(receive_line(client))
    operation = request.get("op")
    if operation == "info":
        address, mode = network_info()
        send_json(client, {"ok": True, "name": SETUP_SSID, "ip": address, "mode": mode})
        return
    if operation != "provision":
        send_json(client, {"ok": False, "error": "operacion desconocida"})
        return
    ssid = request.get("ssid")
    password = request.get("password")
    token = request.get("token")
    if (
        not isinstance(ssid, str)
        or not ssid
        or len(ssid) > 64
        or not isinstance(password, str)
        or len(password) > 128
        or not isinstance(token, str)
        or len(token) < 24
        or len(token) > 128
    ):
        send_json(client, {"ok": False, "error": "datos invalidos"})
        return
    save_config({"ssid": ssid, "password": password, "token": token})
    send_json(client, {"ok": True, "restarting": True})
    client.close()
    time.sleep(1)
    microcontroller.reset()


def receive_exact(client, length):
    data = bytearray()
    while len(data) < length:
        chunk = client.recv(length - len(data))
        if not chunk:
            raise EOFError()
        data.extend(chunk)
    return data


def signed_byte(value):
    return value - 256 if value > 127 else value


def kvm_session(client, config, hid):
    auth = receive_line(client)
    if auth.startswith("{"):
        try:
            request = json.loads(auth)
        except ValueError:
            client.send(b"ERR\n")
            return
        if request.get("op") == "info":
            address, mode = network_info()
            send_json(
                client,
                {"ok": True, "name": "PicoKVM", "ip": address, "mode": mode},
            )
            return
    if not auth.startswith("AUTH "):
        client.send(b"ERR\n")
        return
    if auth[5:] != config["token"]:
        client.send(b"DENIED\n")
        return
    client.send(b"OK\n")
    log("cliente autorizado")
    while True:
        kind = receive_exact(client, 1)[0]
        if kind == 0x01:
            values = receive_exact(client, 4)
            dx = values[0] | (values[1] << 8)
            dy = values[2] | (values[3] << 8)
            if dx > 32767:
                dx -= 65536
            if dy > 32767:
                dy -= 65536
            while dx or dy:
                step_x = max(-127, min(127, dx))
                step_y = max(-127, min(127, dy))
                hid.move(step_x, step_y)
                dx -= step_x
                dy -= step_y
        elif kind == 0x02:
            hid.set_buttons(receive_exact(client, 1)[0])
        elif kind == 0x03:
            hid.wheel(signed_byte(receive_exact(client, 1)[0]))
        elif kind == 0x04:
            values = receive_exact(client, 2)
            hid.key(bool(values[0]), values[1])
        elif kind == 0x05:
            hid.release_all()
        elif kind == 0x06:
            pass
        else:
            raise ValueError("tipo de mensaje desconocido")


def serve(config, hid):
    pool = socketpool.SocketPool(wifi.radio)
    server = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
    server.setsockopt(pool.SOL_SOCKET, pool.SO_REUSEADDR, 1)
    server.bind((str(ipaddress.IPv4Address("0.0.0.0")), PORT))
    server.listen(1)
    log("escuchando en puerto {}".format(PORT))
    while True:
        client = None
        try:
            client, address = server.accept()
            log("conexion desde {}".format(address))
            client.settimeout(15)
            if config is None:
                setup_session(client)
            else:
                kvm_session(client, config, hid)
        except EOFError:
            log("cliente desconectado")
        except (OSError, ValueError) as error:
            log("sesion terminada: {}".format(error))
        finally:
            hid.release_all()
            if client is not None:
                client.close()


config = load_config()
if config is None:
    start_setup_ap()
elif not connect_wifi(config):
    start_setup_ap()
    config = None

hid = HidController()
serve(config, hid)

