import unittest
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sender"))

from keycodes import hid_code


class KeycodeTests(unittest.TestCase):
    def test_letters_and_numbers(self):
        self.assertEqual(hid_code("a"), 0x04)
        self.assertEqual(hid_code("A"), 0x04)
        self.assertEqual(hid_code("1"), 0x1E)
        self.assertEqual(hid_code("0"), 0x27)

    def test_control_and_modifiers(self):
        self.assertEqual(hid_code("Return"), 0x28)
        self.assertEqual(hid_code("Shift_L"), 0xE1)
        self.assertEqual(hid_code("Meta_R"), 0xE7)

    def test_function_and_keypad_keys(self):
        self.assertEqual(hid_code("F12"), 0x45)
        self.assertEqual(hid_code("KP_5"), 0x5D)
        self.assertEqual(hid_code("KP_0"), 0x62)

    def test_unknown_key(self):
        self.assertIsNone(hid_code("ISO_Level3_Shift"))


if __name__ == "__main__":
    unittest.main()

