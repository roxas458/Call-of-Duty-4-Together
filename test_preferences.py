import tempfile
import unittest
from pathlib import Path
from app_settings import Preferences, load, save, inspect_folder

class PreferenceTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"prefs.json"
            expected=Preferences("Guest",27042,"C:/Example","ocean")
            save(path,expected)
            self.assertEqual(load(path),expected)

    def test_bad_json(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"prefs.json"
            path.write_text("{",encoding="utf-8")
            self.assertEqual(load(path),Preferences())

    def test_invalid_port(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                save(Path(root)/"prefs.json",Preferences(port=0))

    def test_inspection(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root,"iw3sp.exe").write_bytes(b"synthetic")
            result=inspect_folder(root)
            self.assertIn("iw3sp.exe: 9 bytes",result)
            self.assertIn("iw3mp.exe: missing",result)
            self.assertIn("UNVERIFIED",result)
