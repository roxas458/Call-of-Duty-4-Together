import unittest
from lobby_connection import validate_settings

class SettingsTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_settings(" Player ", "27041"), ("Player", 27041))

    def test_invalid_names(self):
        for name in ("", " ", "x" * 25, "line\nbreak"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_settings(name, 27041)

    def test_invalid_ports(self):
        for port in ("abc", "", 0, -1, 65536):
            with self.subTest(port=port), self.assertRaises(ValueError):
                validate_settings("Player", port)

if __name__ == "__main__":
    unittest.main()
