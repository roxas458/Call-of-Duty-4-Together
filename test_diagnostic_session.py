import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from diagnostic_session import Journal, DiagnosticFailure, run_diagnostics, format_session

def fixture(folder):
    raw=bytearray(128)
    raw[:2]=b"MZ"
    struct.pack_into("<I",raw,60,64)
    raw[64:68]=b"PE\0\0"
    struct.pack_into("<H",raw,68,0x14c)
    struct.pack_into("<H",raw,84,2)
    struct.pack_into("<H",raw,88,0x10b)
    for name in ("iw3sp.exe","iw3mp.exe"):
        Path(folder,name).write_bytes(raw)
    Path(folder,"main").mkdir()
    return bytes(raw)

def native_fixture():
    return {"status":"ok","runtime_compatibility":"unverified","files":[
        {"name":name,"present":True,"readable":True,"pe32":True,"bytes":128,"file_version":"unavailable"}
        for name in ("iw3sp.exe","iw3mp.exe")]}

class DiagnosticTests(unittest.TestCase):
    def test_journal_bound(self):
        journal=Journal()
        for _ in range(40):
            journal.add("test","ready")
        self.assertEqual(len(journal.snapshot()),32)
        self.assertEqual(journal.snapshot()[0]["sequence"],9)

    def test_successful_pipeline(self):
        with tempfile.TemporaryDirectory() as root:
            original=fixture(root)
            with patch("engine_adapters.scan_native",return_value=native_fixture()):
                result=run_diagnostics(root)
            self.assertEqual(result["diagnostic_session"]["status"],"metadata_checked")
            self.assertEqual(result["validation"]["cross_check"],"match")
            self.assertNotIn(root,json.dumps(result))
            self.assertEqual(Path(root,"iw3sp.exe").read_bytes(),original)
            self.assertIn("Diagnostic events:",format_session(result))

    def test_native_missing(self):
        with tempfile.TemporaryDirectory() as root:
            fixture(root)
            with patch("engine_adapters.scan_native",return_value={"status":"unavailable","reason":"test"}):
                result=run_diagnostics(root)
            self.assertEqual(result["diagnostic_session"]["status"],"partial")

    def test_discrepancy(self):
        with tempfile.TemporaryDirectory() as root:
            fixture(root)
            native=native_fixture()
            native["files"][0]["bytes"]=127
            with patch("engine_adapters.scan_native",return_value=native):
                result=run_diagnostics(root)
            self.assertEqual(result["diagnostic_session"]["status"],"review_required")

    def test_error_report(self):
        with tempfile.TemporaryDirectory() as root:
            missing=str(Path(root,"not-present"))
            with self.assertRaises(DiagnosticFailure) as caught:
                run_diagnostics(missing)
            report=caught.exception.report
            self.assertEqual(report["status"],"error")
            self.assertNotIn(root,json.dumps(report))
            self.assertIn("scan_failed",format_session(report))

    def test_ordered_events(self):
        with tempfile.TemporaryDirectory() as root:
            with patch("engine_adapters.scan_native",return_value={"status":"timeout","reason":"test"}):
                result=run_diagnostics(root)
            events=result["diagnostic_session"]["events"]
            self.assertEqual([e["sequence"] for e in events],list(range(1,len(events)+1)))
            self.assertEqual(events[-1]["status"],"review_required")
