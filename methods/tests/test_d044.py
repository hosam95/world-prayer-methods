"""D-044: Maghrib as a sun depression, fitted only when an offset cannot reproduce it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fit as F  # noqa: E402
import praycalc as P  # noqa: E402


def hhmm(m):
    m = round(m) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def rows(params):
    out = []
    for city, lat, lon in (("beirut", 33.89, 35.5), ("tyre", 33.27, 35.2)):
        for d in ("2026-01-15", "2026-04-15", "2026-07-15", "2026-10-15"):
            c = P.compute(d, lat, lon, "Asia/Beirut", params)
            out.append(dict({k: hhmm(c[k]) for k in P.PRAYERS}, date=d, lat=lat, lon=lon, tz="Asia/Beirut",
                            city_id=city))
    return out


class MaghribAngle(unittest.TestCase):
    def test_recovers_angle(self):
        f = F.fit_model(rows({"fajr_angle": 16, "isha_angle": 14, "maghrib_angle": 4.0}))
        self.assertLessEqual(f["residuals"]["worst"], 1)
        self.assertAlmostEqual(f["model"]["maghrib_angle"], 4.0, delta=0.3)

    def test_offset_kept_when_enough(self):
        f = F.fit_model(rows({"fajr_angle": 18, "isha_angle": 17}))
        self.assertIsNone(f["model"]["maghrib_angle"])


if __name__ == "__main__":
    unittest.main()
