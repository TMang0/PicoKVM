import struct
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sender"))

from protocol import PicoKVMConnection


class ProtocolTests(unittest.TestCase):
    def make_connection(self):
        connection = PicoKVMConnection.__new__(PicoKVMConnection)
        connection.socket = Mock()
        connection.channel = Mock()
        return connection

    def test_move_uses_little_endian_signed_values(self):
        connection = self.make_connection()
        connection.move(-100, 300)
        sent = connection.channel.encrypt.call_args.args[0]
        self.assertEqual(sent[0], 0x01)
        self.assertEqual(struct.unpack("<hh", sent[1:]), (-100, 300))

    def test_wheel_clamps_and_encodes_signed_byte(self):
        connection = self.make_connection()
        connection.wheel(500)
        connection.channel.encrypt.assert_called_once_with(bytes((0x03, 127)))

    def test_key_event_shape(self):
        connection = self.make_connection()
        connection.key(True, 0x04)
        connection.channel.encrypt.assert_called_once_with(bytes((0x04, 1, 0x04)))

    def test_ping_event_shape(self):
        connection = self.make_connection()
        connection.ping()
        connection.channel.encrypt.assert_called_once_with(bytes((0x06,)))


if __name__ == "__main__":
    unittest.main()
