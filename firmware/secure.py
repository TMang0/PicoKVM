import hashlib


NONCE_SIZE = 16
MAC_SIZE = 32
KEY_LABEL = b"PicoKVM key-v1 "


def sha256(value):
    digest = hashlib.new("sha256")
    digest.update(value)
    return digest.digest()


def hmac_sha256(key, value):
    block_size = 64
    if len(key) > block_size:
        key = sha256(key)
    padded = key + b"\x00" * (block_size - len(key))
    inner = bytes(byte ^ 0x36 for byte in padded)
    outer = bytes(byte ^ 0x5C for byte in padded)
    return sha256(outer + sha256(inner + value))


def constant_time_equal(left, right):
    if len(left) != len(right):
        return False
    difference = 0
    for first, second in zip(left, right):
        difference |= first ^ second
    return difference == 0


def derive_keys(master_key, server_nonce, client_nonce):
    material = server_nonce + client_nonce
    encryption_key = hmac_sha256(master_key, KEY_LABEL + b"encrypt " + material)
    mac_key = hmac_sha256(master_key, KEY_LABEL + b"mac " + material)
    return encryption_key, mac_key


def crypt_bytes(key, counter, data):
    output = bytearray()
    for block, start in enumerate(range(0, len(data), 32)):
        seed = counter.to_bytes(4, "little") + block.to_bytes(4, "little")
        keystream = hmac_sha256(key, KEY_LABEL + b"stream " + seed)
        chunk = data[start : start + 32]
        output.extend(first ^ second for first, second in zip(chunk, keystream))
    return bytes(output)


class SecureChannel:
    def __init__(self, socket, encryption_key, mac_key, receiving):
        self.socket = socket
        self.encryption_key = encryption_key
        self.mac_key = mac_key
        self.receiving = receiving
        self.send_counter = 0
        self.receive_counter = 0

    def decrypt(self):
        header = self._receive_exact(8)
        counter = int.from_bytes(header[:4], "little")
        length = int.from_bytes(header[4:], "little")
        if length < 1 or length > 16 or counter <= self.receive_counter:
            raise ValueError("marco invalido")
        ciphertext = self._receive_exact(length)
        message = header + ciphertext
        mac = self._receive_exact(MAC_SIZE)
        expected = hmac_sha256(self.mac_key, message)
        if not constant_time_equal(mac, expected):
            raise ValueError("autenticacion de mensaje fallida")
        self.receive_counter = counter
        return crypt_bytes(self.encryption_key, counter, ciphertext)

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
        _send_exact(self.socket, message + hmac_sha256(self.mac_key, message))

    def _receive_exact(self, length):
        output = bytearray()
        while len(output) < length:
            chunk = _socket_recv(self.socket, length - len(output))
            if not chunk:
                raise EOFError()
            output.extend(chunk)
        return bytes(output)


def _send_exact(socket, data):
    remaining = memoryview(data)
    while remaining:
        sent = socket.send(remaining)
        if sent <= 0:
            raise EOFError()
        remaining = remaining[sent:]


def _socket_recv(socket, length):
    try:
        return socket.recv(length)
    except AttributeError:
        buffer = bytearray(length)
        received = socket.recv_into(buffer)
        return bytes(buffer[:received])
