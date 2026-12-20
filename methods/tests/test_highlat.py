"""highlat.py: rules are recovered from synthetic tables and behave at the edges (D-128)."""
import os
import sys
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import highlat as H
import praycalc as P


def table(rule, value, lat=52.5, lon=13.4, tz="Europe/Berlin", angle=18.0):
    rows = []
    for i in range(0, 365, 4):
        d = (date(2026, 1, 1) + timedelta(i)).isoformat()
        place = (d, lat, lon, tz)
        sr, ss = H.sun(*place)
        rows.append({"date": d, "lat": lat, "lon": lon, "tz": tz,
                     "fajr": P.hhmm((sr - H.gap(rule, value, place, angle, "fajr")) % 1440),
                     "isha": P.hhmm((ss + H.gap(rule, value, place, angle, "isha")) % 1440)})
    return rows


class HighLat(unittest.TestCase):
    def test_recovers_known_rules(self):
        for rule, value in (("night_share", 0.2), ("interval", 90), ("ref_share", 45.0), ("ref_share_cap", 48.0),
                            ("moonsighting", None)):
            for prayer in ("fajr", "isha"):
                m = H.measure(table(rule, value), prayer)
                self.assertEqual((m["best"]["rule"], m["best"]["value"]), (rule, value), (rule, prayer))
                self.assertLessEqual(m["best"]["test"]["worst"], 3)

    def test_angle_based_equals_praycalc(self):
        place = ("2026-06-20", 52.5, 13.4, "Europe/Berlin")
        c = P.compute(*place, {"fajr_angle": 18, "isha_angle": 17})
        sr, ss = H.sun(*place)
        self.assertAlmostEqual((sr - c["fajr"]) % 1440, H.gap("angle_based", None, place, 18, "fajr"), places=3)
        self.assertAlmostEqual((c["isha"] - ss) % 1440, H.gap("angle_based", None, place, 17, "isha"), places=3)

    def test_angle_alone_has_no_time_in_white_nights(self):
        self.assertIsNone(H.gap("angle", None, ("2026-06-20", 59.9, 10.7, "Europe/Oslo"), 18, "fajr"))

    def test_polar_day_gives_nothing(self):
        self.assertIsNone(H.gap("night_share", 0.2, ("2026-06-20", 69.6, 18.9, "Europe/Oslo"), 18, "fajr"))

    def test_moonsighting_above_55_is_a_seventh(self):
        self.assertEqual(H.moonsighting_gap("2026-06-20", 60, 350, "isha"), 50)

    def test_season_is_continuous(self):
        for prayer in ("fajr", "isha"):
            v = [H.moonsighting_gap((date(2026, 1, 1) + timedelta(i)).isoformat(), 51.5, 600, prayer) for i in range(365)]
            self.assertLess(max(abs(a - b) for a, b in zip(v, v[1:])), 1.5)

    def test_too_few_rows(self):
        self.assertIsNone(H.measure(table("night_share", 0.2)[:6], "fajr"))


if __name__ == "__main__":
    unittest.main()
