import unittest
from iw3_level_review import template, review, CHECKS

TRACE="COD4T shared revision: 1 | participants: 2 | world: 0 | indicator: 0\nCOD4T shared revision: 2 | participants: 2 | world: 1 | indicator: 1"

def completed():
    record=template()
    record.update(game_version="example",sdk_version="example",test_level="sample")
    record["observations"]=dict.fromkeys(CHECKS,"pass")
    return record

class LevelReviewTests(unittest.TestCase):
    def test_default_incomplete(self):
        result=review(template())
        self.assertEqual(result["status"],"evidence_incomplete")
        self.assertEqual(len(result["pending"]),len(CHECKS))

    def test_source_mismatch(self):
        record=completed()
        record["script_sha256"]="0"*64
        self.assertEqual(review(record)["status"],"source_mismatch")

    def test_failure(self):
        record=completed()
        record["observations"]["map_load"]="fail"
        self.assertEqual(review(record)["status"],"review_failed")

    def test_missing_trace(self):
        self.assertEqual(review(completed())["status"],"evidence_incomplete")

    def test_matching_reports_not_runtime_proof(self):
        result=review(completed(),TRACE,TRACE)
        self.assertEqual(result["status"],"reported_test_consistent")
        self.assertFalse(result["engine_execution_verified"])
        self.assertEqual(result["campaign_compatibility"],"unverified")

    def test_trace_conflict(self):
        self.assertEqual(review(completed(),TRACE,TRACE.replace("participants: 2","participants: 3"))["status"],"review_failed")

    def test_single_overlap_insufficient(self):
        self.assertEqual(review(completed(),TRACE,TRACE.splitlines()[0])["status"],"evidence_incomplete")

    def test_invalid_observation(self):
        record=completed()
        record["observations"]["map_load"]=True
        with self.assertRaises(ValueError):
            review(record)

    def test_unknown_scope(self):
        record=completed()
        record["scope"]="campaign"
        with self.assertRaises(ValueError):
            review(record)
