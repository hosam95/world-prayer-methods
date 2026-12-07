"""D-043: sunrise and Maghrib at a cited elevation."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fit as F  # noqa: E402
import praycalc as P  # noqa: E402


def hhmm(m):
    m = round(m) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def rows(elev, horizon_used):
    out = []
    for city, lat, lon, h in (("a", -6.9, 107.6, elev), ("b", -6.2, 106.8, 0)):
        for d in ("2026-01-10", "2026-04-10", "2026-07-10", "2026-10-10"):
            c = P.compute(d, lat, lon, "Asia/Jakarta",
                          {"fajr_angle": 20, "isha_angle": 18, "elevation_m": h if horizon_used else None})
            out.append(dict({k: hhmm(c[k]) for k in P.PRAYERS}, date=d, lat=lat, lon=lon, tz="Asia/Jakarta",
                            city_id=city, elevation_m=h or None))
    return out


class Elevation(unittest.TestCase):
    def test_higher_place_sees_sun_longer(self):
        a = P.compute("2026-04-10", -6.9, 107.6, "Asia/Jakarta", {"fajr_angle": 20, "isha_angle": 18})
        b = P.compute("2026-04-10", -6.9, 107.6, "Asia/Jakarta",
                      {"fajr_angle": 20, "isha_angle": 18, "elevation_m": 768})
        self.assertLess(b["sunrise"], a["sunrise"] - 2)
        self.assertGreater(b["maghrib"], a["maghrib"] + 2)
        self.assertEqual(round(a["fajr"], 3), round(b["fajr"], 3))

    def test_fit_uses_elevation_when_the_table_does(self):
        f = F.fit_model(rows(768, True))
        self.assertEqual(f["model"]["horizon"], "elevation")
        self.assertLessEqual(f["residuals"]["worst"], 1)

    def test_sea_level_preferred_when_table_ignores_height(self):
        self.assertEqual(F.fit_model(rows(768, False))["model"]["horizon"], "sea_level")

    def test_no_elevations_no_choice(self):
        r = [dict(x, elevation_m=None) for x in rows(768, False)]
        self.assertEqual(F.fit_model(r)["model"]["horizon"], "sea_level")


if __name__ == "__main__":
    unittest.main()
