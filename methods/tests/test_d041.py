"""D-041: sun epoch, unpadded minutes, archived copies and Telegram channels as their own site."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import checks as K  # noqa: E402
import fit as F  # noqa: E402
import praycalc as P  # noqa: E402


def hhmm(m):
    m = round(m) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


class SunEpoch(unittest.TestCase):
    def test_day_start_differs_from_event(self):
        a = P.compute("2026-08-15", 39.93, 32.86, "Europe/Istanbul", {"fajr_angle": 18, "isha_angle": 17})
        b = P.compute("2026-08-15", 39.93, 32.86, "Europe/Istanbul",
                      {"fajr_angle": 18, "isha_angle": 17, "sun_epoch": "day_start"})
        self.assertEqual(a["dhuhr"], b["dhuhr"])
        self.assertNotEqual(round(a["isha"], 2), round(b["isha"], 2))

    def test_fit_recovers_day_start(self):
        rows = []
        for city, lat, lon in (("a", 39.93, 32.86), ("b", 38.5, 43.4)):
            for d in ("2026-01-10", "2026-04-10", "2026-08-25", "2026-09-20", "2026-10-15", "2026-12-01"):
                c = P.compute(d, lat, lon, "Europe/Istanbul",
                              {"fajr_angle": 18, "isha_angle": 17, "sun_epoch": "day_start"})
                rows.append(dict({k: hhmm(c[k]) for k in P.PRAYERS}, date=d, lat=lat, lon=lon,
                                 tz="Europe/Istanbul", city_id=city))
        f = F.fit_model(rows)
        self.assertLessEqual(f["residuals"]["worst"], 1)
        self.assertEqual(f["model"]["fajr_angle"], 18.0)

    def test_event_preferred_on_ties(self):
        rows = []
        for d in ("2026-01-10", "2026-04-10", "2026-07-10"):
            c = P.compute(d, 21.4, 39.8, "Asia/Riyadh", {"fajr_angle": 18.5, "isha_angle": 17})
            rows.append(dict({k: hhmm(c[k]) for k in P.PRAYERS}, date=d, lat=21.4, lon=39.8, tz="Asia/Riyadh"))
        self.assertEqual(F.fit_model(rows)["model"]["sun_epoch"], "event")


class Matching(unittest.TestCase):
    def test_unpadded_minutes(self):
        row = {"fajr": "05:03", "sunrise": "06:31", "dhuhr": "11:45", "asr": "14:40", "maghrib": "16:59",
               "isha": "18:20"}
        self.assertTrue(K.row_in_text(row, "5:3 6:31 11:45 2:40 4:59 6:20"))
        self.assertFalse(K.row_in_text(row, "5:30 6:31 11:45 2:40 4:59 6:20"))


class Domains(unittest.TestCase):
    def test_archive_copy_is_original_site(self):
        u = "https://web.archive.org/web/20250101000000id_/https://www.esa.gov.eg/praytimes.aspx"
        self.assertEqual(K.registrable_domain(u), "esa.gov.eg")
        self.assertEqual(K.unwrap_archive("https://esa.gov.eg/x"), "https://esa.gov.eg/x")

    def test_telegram_channel_is_its_own_site(self):
        self.assertEqual(K.registrable_domain("https://t.me/SyMOfE/596?embed=1"), "t.me/symofe")
        self.assertNotEqual(K.registrable_domain("https://t.me/SyMOfE/1"), K.registrable_domain("https://t.me/x/1"))


if __name__ == "__main__":
    unittest.main()
