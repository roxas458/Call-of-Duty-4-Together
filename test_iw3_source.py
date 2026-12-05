"""Packaging contract checks, not a GSC compiler."""
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parent

class IW3SourceTests(unittest.TestCase):
    def test_original_source_exists(self):
        source=(ROOT/"iw3_test"/"cod4t_probe.gsc").read_text(encoding="utf-8")
        self.assertIn("init()",source)
        self.assertIn("level.cod4t_probe_revision",source)
        self.assertIn("iPrintLn(",source)

    def test_package_includes_source_and_scope(self):
        source=(ROOT/"tools"/"package_windows.py").read_text(encoding="utf-8")
        self.assertIn('"iw3_test/cod4t_probe.gsc"',source)
        self.assertIn('"docs/IW3_PROBE.md"',source)
        self.assertIn('"runtime_integration":False',source)

    def test_session_monitor_source_contract(self):
        source=(ROOT/"iw3_test"/"cod4t_probe.gsc").read_text(encoding="utf-8")
        self.assertIn("isDefined(level.players)",source)
        self.assertIn("level.players.size",source)
        self.assertIn("count != level.cod4t_probe_count",source)
        self.assertIn('level endon("game_ended")',source)

    def test_engine_acceptance_unverified(self):
        doc=(ROOT/"docs"/"IW3_PROBE.md").read_text(encoding="utf-8")
        self.assertIn("UNVERIFIED",doc)
        self.assertIn("not an exact event log",doc)

    def test_world_snapshot_source_contract(self):
        source=(ROOT/"iw3_test"/"cod4t_probe.gsc").read_text(encoding="utf-8")
        self.assertIn("level.cod4t_world_revision = 0",source)
        self.assertIn("advance_world()",source)
        self.assertIn("level.cod4t_world_indicator",source)
        self.assertIn(" | world: ",source)
