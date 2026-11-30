"""A passing official timetable outranks disagreeing secondary claims (DECISIONS.md D-032)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import authority_tier  # noqa: E402

OK = {"status": "verified", "secondary_forced": False}
AUTH = {"parameters": {"fajr_angle": 19, "isha_angle": 17}}


def claim(f, i, kind, url):
    return ({"supports": {"fajr_angle": f, "isha_angle": i}, "source_type": kind, "source_url": url}, OK)


TIMETABLE = ({"supports": {}, "source_type": "primary", "source_url": "https://gov.example/t.js"}, OK)


class TimetableOutranks(unittest.TestCase):
    def test_secondary_disagreement_dropped_when_timetable_passes(self):
        claims = [claim(19, 17, "secondary", "https://a.com"), claim(18, 18, "secondary", "https://b.com"), TIMETABLE]
        self.assertEqual(authority_tier(AUTH, claims, {"passed": True})[0], "T3")   # D-037: values only secondary
        claims = [claim(19, 17, "primary", "https://gov.example/m"), claim(18, 18, "secondary", "https://b.com"), TIMETABLE]
        self.assertEqual(authority_tier(AUTH, claims, {"passed": True})[0], "T1")

    def test_secondary_disagreement_counts_without_timetable(self):
        claims = [claim(19, 17, "secondary", "https://a.com"), claim(18, 18, "secondary", "https://b.com"), TIMETABLE]
        self.assertEqual(authority_tier(AUTH, claims, {"passed": False})[0], "T4")

    def test_primary_disagreement_still_t4(self):
        claims = [claim(18, 18, "primary", "https://gov.example/p"), TIMETABLE]
        self.assertEqual(authority_tier(AUTH, claims, {"passed": True})[0], "T4")


if __name__ == "__main__":
    unittest.main()
