import hashlib
import hmac
import os


NONCE_SIZE = 16
MAC_SIZE = 32
KEY_LABEL = b"PicoKVM key-v1 "


def hmac_sha256(key, value):
    return hmac.new(key, value, hashlib.sha256).digest()


def derive_keys(master_key, server_nonce, client_nonce):
    material = server_nonce + client_nonce
    encryption_key = hmac_sha256(master_key, KEY_LABEL + b"encrypt " + material)
    mac_key = hmac_sha256(master_key, KEY_LABEL + b"mac " + material)
    return encryption_key, mac_key


def random_nonce():
    return os.urandom(NONCE_SIZE)


def crypt_bytes(key, counter, data):
    output = bytearray()
    for block, start in enumerate(range(0, len(data), 32)):
        seed = counter.to_bytes(4, "little") + block.to_bytes(4, "little")
        keystream = hmac_sha256(key, KEY_LABEL + b"stream " + seed)
        chunk = data[start : start + 32]
        output.extend(first ^ second for first, second in zip(chunk, keystream))
    return bytes(output)

class SecureChannel:
    def __init__(self, socket, encryption_key, mac_key):
        self.socket = socket
        self.encryption_key = encryption_key
        self.mac_key = mac_key
        self.send_counter = 0
        self.receive_counter = 0

    def encrypt(self, plaintext):
        if not isinstance(plaintext, bytes):
            plaintext = bytes(plaintext)
        if not 1 <= len(plaintext) <= 16:
            raise ValueError("mensaje fuera de rango")
        self.send_counter += 1
        counter = self.send_counter
        ciphertext = crypt_bytes(self.encryption_key, counter, plaintext)
        header = counter.to_bytes(4, "little") + len(ciphertext).to_bytes(4, "little")
        message = header + ciphertext
        self.socket.sendall(message + hmac_sha256(self.mac_key, message))

    def decrypt(self):
        header = _receive_exact(self.socket, 8)
        counter = int.from_bytes(header[:4], "little")
        length = int.from_bytes(header[4:], "little")
        if length < 1 or length > 16 or counter <= self.receive_counter:
            raise ValueError("invalid frame")
        ciphertext = _receive_exact(self.socket, length)
        message = header + ciphertext
        mac = _receive_exact(self.socket, MAC_SIZE)
        if not hmac.compare_digest(mac, hmac_sha256(self.mac_key, message)):
            raise ValueError("message authentication failed")
        self.receive_counter = counter
        return crypt_bytes(self.encryption_key, counter, ciphertext)


def _receive_exact(connection, length):
    output = bytearray()
    while len(output) < length:
        chunk = connection.recv(length - len(output))
        if not chunk:
            raise EOFError()
        output.extend(chunk)
    return bytes(output)
