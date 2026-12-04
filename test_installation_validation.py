import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from installation_validation import validate_report, load_report, scan_validated, MAX_REPORT

def fixture():
    names=("iw3sp.exe","iw3mp.exe")
    return {"schema":1,"runtime_compatibility":"unverified",
            "files":[{"name":n,"status":"readable","size":128,"architecture":"x86 PE32","sha256":"a"*64} for n in names],
            "directories":{"main":True,"zone":False,"mods":False},
            "native":{"status":"ok","runtime_compatibility":"unverified","files":[
                {"name":n,"present":True,"readable":True,"pe32":True,"bytes":128} for n in names]}}

class ValidationTests(unittest.TestCase):
    def test_consistent_metadata(self):
        result=validate_report(fixture())
        self.assertEqual(result["status"],"metadata_consistent")
        self.assertEqual(result["runtime_compatibility"],"unverified")

    def test_size_discrepancy(self):
        report=fixture()
        report["native"]["files"][0]["bytes"]=127
        self.assertEqual(validate_report(report)["status"],"discrepancy")

    def test_missing_native(self):
        report=fixture()
        report["native"]={"status":"unavailable"}
        self.assertEqual(validate_report(report)["status"],"metadata_only")

    def test_missing_main(self):
        report=fixture()
        report["directories"]["main"]=False
        self.assertEqual(validate_report(report)["status"],"incomplete")

    def test_invalid_fingerprint(self):
        report=fixture()
        report["files"][0]["sha256"]="invalid"
        self.assertEqual(validate_report(report)["status"],"invalid_report")

    def test_duplicate_names(self):
        report=fixture()
        report["files"][1]["name"]="iw3sp.exe"
        self.assertEqual(validate_report(report)["status"],"invalid_report")

    def test_claim_rejected(self):
        report=fixture()
        report["runtime_compatibility"]="supported"
        self.assertEqual(validate_report(report)["status"],"invalid_report")

    def test_report_limit(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"report.json"
            path.write_bytes(b" "* (MAX_REPORT+1))
            with self.assertRaises(ValueError):
                load_report(path)

    def test_report_roundtrip(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"report.json"
            path.write_text(json.dumps(fixture()),encoding="utf-8")
            self.assertEqual(validate_report(load_report(path))["cross_check"],"match")

    def test_empty_installation(self):
        with tempfile.TemporaryDirectory() as root:
            with patch("engine_adapters.scan_native",return_value={"status":"unavailable","reason":"test"}):
                result=scan_validated(root)
            self.assertEqual(result["validation"]["status"],"incomplete")
