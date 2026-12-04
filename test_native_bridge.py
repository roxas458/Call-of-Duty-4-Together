import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from native_bridge import scan_native, invoke, validate_scan
from server import VERSION

def fixture():
    return {"schema":1,"version":VERSION,"runtime_compatibility":"unverified","files":[
        {"name":name,"present":False,"readable":False,"pe32":False,"bytes":0,"file_version":"unavailable"}
        for name in ("iw3sp.exe","iw3mp.exe")]}

class BridgeTests(unittest.TestCase):
    def test_missing(self):
        with patch("native_bridge.locate_probe",return_value=None):
            self.assertEqual(scan_native(".")["status"],"unavailable")

    def test_valid_scan(self):
        self.assertEqual(len(validate_scan(fixture())),2)

    def test_invalid_scan(self):
        data=fixture()
        data["files"][0]["bytes"]=True
        with self.assertRaises(ValueError):
            validate_scan(data)

    def test_version_mismatch(self):
        with patch("native_bridge.subprocess.run",return_value=subprocess.CompletedProcess([],0,b'{"schema":1,"version":"old"}',b'')):
            with self.assertRaises(ValueError):
                invoke(Path("probe"),["--bridge-info"])

    def test_exchange(self):
        with tempfile.TemporaryDirectory() as root:
            probe=Path(root)/"probe"
            probe.touch()
            with patch("native_bridge.invoke",side_effect=[{"capability":"installation_metadata"},fixture()]):
                self.assertEqual(scan_native(root,probe)["status"],"ok")

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as root:
            probe=Path(root)/"probe"
            probe.touch()
            with patch("native_bridge.invoke",side_effect=subprocess.TimeoutExpired("probe",5)):
                self.assertEqual(scan_native(root,probe)["status"],"timeout")
