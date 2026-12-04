import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from installation import inventory, inspect_file, format_report

class InstallationTests(unittest.TestCase):
    def test_missing_files(self):
        with tempfile.TemporaryDirectory() as root:
            data=inventory(root)
            self.assertEqual([f["status"] for f in data["files"]],["missing","missing"])
            self.assertEqual(data["runtime_compatibility"],"unverified")

    def test_synthetic_header(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"iw3sp.exe"
            raw=bytearray(128)
            raw[:2]=b"MZ"
            struct.pack_into("<I",raw,60,64)
            raw[64:68]=b"PE\0\0"
            struct.pack_into("<H",raw,68,0x14c)
            struct.pack_into("<H",raw,84,2)
            struct.pack_into("<H",raw,88,0x10b)
            path.write_bytes(raw)
            result=inspect_file(path)
            self.assertEqual(result.architecture,"x86 PE32")
            self.assertEqual(result.sha256,hashlib.sha256(raw).hexdigest())
            self.assertEqual(path.read_bytes(),raw)

    def test_invalid_header(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"iw3mp.exe"
            path.write_bytes(b"synthetic")
            self.assertEqual(inspect_file(path).architecture,"unrecognized")

    def test_report_has_no_path(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root,"main").mkdir()
            data=inventory(root)
            self.assertTrue(data["directories"]["main"])
            self.assertNotIn(root,json.dumps(data))
            self.assertIn("UNVERIFIED",format_report(data))

    def test_bad_directory(self):
        with self.assertRaises(ValueError):
            inventory("")
