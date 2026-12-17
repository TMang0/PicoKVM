import sys
import unittest
import importlib.util
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sender"))

from secure import SecureChannel, crypt_bytes, derive_keys


class SecureChannelTests(unittest.TestCase):
    class BufferSocket:
        def __init__(self):
            self.data = bytearray()

        def sendall(self, data):
            self.data.extend(data)

        def recv(self, length):
            result = bytes(self.data[:length])
            del self.data[:length]
            if not result:
                raise EOFError()
            return result

    def setUp(self):
        self.output = self.BufferSocket()
        server_nonce = bytes(range(16))
        client_nonce = bytes(range(16, 32))
        encryption_key, mac_key = derive_keys(
            b"test-key" * 8, server_nonce, client_nonce
        )
        self.encryption_key = encryption_key
        self.mac_key = mac_key
        self.sender = SecureChannel(self.output, encryption_key, mac_key)

    def test_round_trip_decrypts_and_preserves_message(self):
        message = b"\x01\x05\x00\xfe\xff"
        self.sender.encrypt(message)
        receiver = SecureChannel(
            self.output, self.encryption_key, self.mac_key
        )
        self.assertEqual(receiver.decrypt(), message)

    def test_stream_cipher_round_trips(self):
        cleartext = b"secret HID event"
        encrypted = crypt_bytes(b"k" * 32, 10, cleartext)
        self.assertNotEqual(encrypted, cleartext)
        self.assertEqual(crypt_bytes(b"k" * 32, 10, encrypted), cleartext)

    def test_replay_counter_is_rejected(self):
        self.sender.encrypt(b"\x06")
        frame = bytes(self.output.data)
        self.output.data.extend(frame)
        receiver = SecureChannel(
            self.output, self.encryption_key, self.mac_key
        )
        self.assertEqual(receiver.decrypt(), b"\x06")
        with self.assertRaises(ValueError):
            receiver.decrypt()

    def test_tampering_is_rejected(self):
        self.sender.encrypt(b"\x06")
        self.output.data[-1] ^= 0x01
        receiver = SecureChannel(
            self.output, self.encryption_key, self.mac_key
        )
        with self.assertRaises(ValueError):
            receiver.decrypt()

    def test_firmware_crypto_matches_sender_crypto(self):
        path = Path(__file__).resolve().parents[1] / "firmware" / "secure.py"
        spec = importlib.util.spec_from_file_location("firmware_secure", path)
        firmware_secure = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(firmware_secure)
        server_nonce = bytes(range(16))
        client_nonce = bytes(range(16, 32))
        plaintext = b"\x01\x05\x00\xfe\xff"
        master_key = b"k" * 64
        sender_keys = derive_keys(master_key, server_nonce, client_nonce)
        firmware_keys = firmware_secure.derive_keys(
            master_key, server_nonce, client_nonce
        )
        self.assertEqual(sender_keys, firmware_keys)
        self.assertEqual(
            crypt_bytes(sender_keys[0], 42, plaintext),
            firmware_secure.crypt_bytes(
                firmware_keys[0], 42, plaintext
            ),
        )


if __name__ == "__main__":
    unittest.main()
