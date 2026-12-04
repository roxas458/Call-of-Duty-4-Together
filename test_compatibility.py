import json
import tempfile
import unittest
from pathlib import Path
from compatibility import Profile, assess, load_registry, inspect_installation

def fixture():
    return {"schema":1,"files":[
        {"name":"iw3sp.exe","status":"readable","architecture":"x86 PE32","sha256":"a"*64},
        {"name":"iw3mp.exe","status":"readable","architecture":"x86 PE32","sha256":"b"*64}]}

class CompatibilityTests(unittest.TestCase):
    def test_empty_registry(self):
        self.assertEqual(load_registry(), ())
        self.assertEqual(assess(fixture(),()).status,"unknown_build")

    def test_exact_match_never_claims_runtime_support(self):
        result=assess(fixture(),(Profile("synthetic",("a"*64,"b"*64)),))
        self.assertEqual(result.status,"inventory_match")
        self.assertEqual(result.profile,"synthetic")
        self.assertEqual(result.runtime_compatibility,"unverified")

    def test_mismatch(self):
        result=assess(fixture(),(Profile("synthetic",("a"*64,"c"*64)),))
        self.assertEqual(result.status,"unknown_build")

    def test_incomplete_and_header(self):
        data=fixture()
        data["files"][0]["status"]="missing"
        self.assertEqual(assess(data,()).status,"incomplete")
        data["files"][0]["status"]="readable"
        data["files"][0]["architecture"]="x64 PE32+"
        self.assertEqual(assess(data,()).status,"unexpected_header")

    def test_duplicate_names(self):
        data=fixture()
        data["files"][1]["name"]="iw3sp.exe"
        self.assertEqual(assess(data,()).status,"invalid_inventory")

    def test_registry_validation(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"registry.json"
            row={"id":"synthetic","sha256":{"iw3sp.exe":"a"*64,"iw3mp.exe":"b"*64}}
            path.write_text(json.dumps({"schema":1,"profiles":[row]}),encoding="utf-8")
            self.assertEqual(load_registry(path),(Profile("synthetic",("a"*64,"b"*64)),))
            path.write_text(json.dumps({"schema":1,"profiles":[row,row]}),encoding="utf-8")
            with self.assertRaises(ValueError):
                load_registry(path)

    def test_missing_registry_fails_closed(self):
        with tempfile.TemporaryDirectory() as root:
            report=inspect_installation(root,registry=Path(root)/"missing.json")
            self.assertEqual(report["compatibility"]["status"],"registry_unavailable")
            self.assertEqual(report["compatibility"]["runtime_compatibility"],"unverified")
