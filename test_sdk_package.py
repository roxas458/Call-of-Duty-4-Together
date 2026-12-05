import json
import tempfile
import unittest
from pathlib import Path
import zipfile
from tools.package_sdk import build,verify,MANIFEST,RECORD,SOURCES

class SDKPackageTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as root:
            path=build(Path(root)/"kit.zip")
            self.assertTrue(verify(path))
            with zipfile.ZipFile(path) as archive:
                self.assertEqual(set(archive.namelist()),set(SOURCES)|{MANIFEST,RECORD})
                manifest=json.loads(archive.read(MANIFEST))
                self.assertFalse(manifest["gsc_compiled"])
                self.assertFalse(manifest["engine_execution_verified"])
                record=json.loads(archive.read(RECORD))
                self.assertTrue(all(v=="untested" for v in record["observations"].values()))

    def test_reproducible(self):
        with tempfile.TemporaryDirectory() as root:
            a=build(Path(root)/"a.zip")
            b=build(Path(root)/"b.zip")
            self.assertEqual(a.read_bytes(),b.read_bytes())

    def test_unexpected_entry(self):
        with tempfile.TemporaryDirectory() as root:
            path=build(Path(root)/"kit.zip")
            with zipfile.ZipFile(path,"a") as archive:
                archive.writestr("unexpected.txt","test")
            with self.assertRaises(ValueError):
                verify(path)

    def test_modified_source_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            path=build(Path(root)/"kit.zip")
            with zipfile.ZipFile(path) as archive:
                entries={name:archive.read(name) for name in archive.namelist()}
            entries["iw3_test/cod4t_probe.gsc"]+=b"\n// changed"
            with zipfile.ZipFile(path,"w") as archive:
                for name,data in entries.items():
                    archive.writestr(name,data)
            with self.assertRaises(ValueError):
                verify(path)

    def test_claim_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            path=build(Path(root)/"kit.zip")
            with zipfile.ZipFile(path) as archive:
                entries={name:archive.read(name) for name in archive.namelist()}
            manifest=json.loads(entries[MANIFEST])
            manifest["engine_execution_verified"]=True
            entries[MANIFEST]=json.dumps(manifest).encode()
            with zipfile.ZipFile(path,"w") as archive:
                for name,data in entries.items():
                    archive.writestr(name,data)
            with self.assertRaises(ValueError):
                verify(path)
