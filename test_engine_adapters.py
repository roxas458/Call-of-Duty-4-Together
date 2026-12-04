import tempfile
import unittest
from unittest.mock import patch
from engine_adapters import AdapterManager, scan_adapters, format_monitor

class FakeAdapter:
    def __init__(self, identifier, report=None, error=None):
        self.identifier = identifier
        self.capabilities = ("metadata",)
        self.report, self.error = report, error
    def inspect(self, folder):
        if self.error:
            raise self.error
        return self.report

def primary():
    return FakeAdapter("primary", {"runtime_compatibility":"unverified"})

class AdapterTests(unittest.TestCase):
    def test_idle(self):
        manager = AdapterManager()
        self.assertEqual(manager.monitor()["state"], "idle")
        self.assertEqual(manager.monitor()["events"], [])

    def test_ready(self):
        manager = AdapterManager(primary(), FakeAdapter("optional", {"status":"ok"}))
        report = manager.scan(".")
        monitor = report["adapter_monitor"]
        self.assertEqual(monitor["state"], "complete")
        self.assertEqual([e["sequence"] for e in monitor["events"]], [1,2,3,4])
        self.assertFalse(monitor["runtime_integration"])

    def test_missing_optional(self):
        manager = AdapterManager(primary(), FakeAdapter("optional", {"status":"unavailable"}))
        result = manager.scan(".")["adapter_monitor"]
        self.assertEqual(result["state"], "degraded")
        self.assertEqual(result["adapters"][1]["available_capabilities"], [])

    def test_optional_error(self):
        manager = AdapterManager(primary(), FakeAdapter("optional", error=OSError()))
        self.assertEqual(manager.scan(".")["native"]["status"], "error")

    def test_primary_error(self):
        manager = AdapterManager(FakeAdapter("primary",error=ValueError()), FakeAdapter("optional"))
        with self.assertRaises(ValueError):
            manager.scan(".")
        self.assertEqual(manager.monitor()["state"], "error")
        self.assertEqual(manager.monitor()["adapters"][1]["state"], "idle")

    def test_single_use(self):
        manager = AdapterManager(primary(), FakeAdapter("optional", {"status":"ok"}))
        manager.scan(".")
        with self.assertRaises(RuntimeError):
            manager.scan(".")

    def test_duplicate_identifier(self):
        with self.assertRaises(ValueError):
            AdapterManager(primary(), FakeAdapter("primary"))

    def test_default_adapters(self):
        with tempfile.TemporaryDirectory() as root:
            with patch("engine_adapters.scan_native",return_value={"status":"unavailable","reason":"test"}):
                result = scan_adapters(root)
            self.assertEqual(result["compatibility"]["status"],"incomplete")
            self.assertIn("degraded",format_monitor(result))
            self.assertEqual(result["runtime_compatibility"],"unverified")
