"""D-042: a source that publishes another body's schedule (schedule_of)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import checks as K  # noqa: E402


def rec(**a1):
    base = {"id": "a1", "scope": {"level": "country"}}
    return {"sources": [dict(base, **a1), {"id": "s2", "scope": {"level": "country"}}]}


class ScheduleOf(unittest.TestCase):
    def test_valid_link(self):
        self.assertEqual(K.validate_timing_sources(rec(schedule_of="s2")), [])

    def test_unknown_or_self_link(self):
        self.assertTrue(K.validate_timing_sources(rec(schedule_of="s9")))
        self.assertTrue(K.validate_timing_sources(rec(schedule_of="a1")))


if __name__ == "__main__":
    unittest.main()
