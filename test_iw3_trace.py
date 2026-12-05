import unittest
from iw3_trace import compare, parse_trace, MAX_BYTES

def line(rev,count=2,world=0):
    return f"COD4T shared revision: {rev} | participants: {count} | world: {world} | indicator: {world%3}"

class TraceTests(unittest.TestCase):
    def test_overlap_with_late_join(self):
        left="\n".join((line(1),line(2,2,1),line(3,3,1)))
        right="\n".join((line(3,3,1),line(4,3,2)))
        result=compare(left,right)
        self.assertEqual(result["status"],"match")
        self.assertEqual(result["overlap"],1)
        self.assertFalse(result["engine_execution_verified"])

    def test_mismatch(self):
        result=compare(line(1),line(1,3))
        self.assertEqual(result["mismatches"],[1])

    def test_no_overlap(self):
        self.assertEqual(compare(line(1),line(2))["status"],"no_overlap")

    def test_restart_rejected(self):
        with self.assertRaises(ValueError):
            parse_trace(line(2)+"\n"+line(1))

    def test_conflicting_duplicate(self):
        with self.assertRaises(ValueError):
            parse_trace(line(1)+"\n"+line(1,3))

    def test_invalid_indicator(self):
        with self.assertRaises(ValueError):
            parse_trace(line(1).replace("indicator: 0","indicator: 1"))

    def test_invalid_world_jump(self):
        with self.assertRaises(ValueError):
            parse_trace(line(1)+"\n"+line(2,2,2))

    def test_size_limit(self):
        with self.assertRaises(ValueError):
            parse_trace(" "*(MAX_BYTES+1))
