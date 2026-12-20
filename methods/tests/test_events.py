"""events.py: every listed city gets six adhan times, in order, every day (D-138)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import events as E
import methods as M
import praycalc as P

DAYS = ("2027-03-25", "2027-06-21", "2027-09-10", "2027-12-21", "2036-06-21")


class Events(unittest.TestCase):
    def test_every_city_has_six_times_in_order(self):
        for city in E._data()[2]:
            for day in DAYS:
                e = E.events(city, day)
                m = [P.to_minutes(e[p]) for p in P.PRAYERS]
                after = [(m[i] - m[2]) % 1440 for i in (3, 4, 5, 0, 1)]      # asr, maghrib, isha, fajr, sunrise
                self.assertEqual(after, sorted(after), e)
                self.assertIn(e["basis"], ("model", "stated", "country", "convention"))

    def test_istanbul_dawn_adhan_by_season(self):
        gap = lambda e: P.to_minutes(e["sunrise"]) - P.to_minutes(e["fajr"])
        self.assertEqual(gap(E.events("TR/istanbul", "2027-06-15")), 60)
        self.assertGreater(gap(E.events("TR/istanbul", "2027-01-15")), 80)

    def test_ramadan_isha_in_mecca(self):
        city = "SA/mecca"
        gap = lambda e: P.to_minutes(e["isha"]) - P.to_minutes(e["maghrib"])
        self.assertEqual(gap(E.events(city, "2027-02-20", True)) - gap(E.events(city, "2027-02-20")), 30)

    def test_polar_days_are_marked_estimated(self):
        self.assertTrue(E.events("RU/murmansk", "2027-06-21")["estimated"])
        self.assertFalse(E.events("RU/murmansk", "2027-03-25")["estimated"])

    def test_printed_days_of_fitted_countries(self):
        """Days printed by the local body, with the largest miss allowed (D-141)."""
        for limit, line in ((2, "NZ/auckland 2026-06-15 05:59 12:21 14:53 17:11 18:44"),
                            (2, "NZ/christchurch 2026-08-15 06:00 12:34 15:19 17:44 19:04"),
                            (2, "NZ/dunedin 2026-12-21 03:30 13:36 17:47 21:29 23:30"),
                            (2, "AR/buenos-aires 2020-11-15 04:04 12:42 16:27 19:42 21:15"),
                            (2, "HK/tamar-hong-kong 2026-12-20 05:38 13:15 16:09 17:47 19:04"),
                            (8, "TW/taipei 2026-12-20 05:25 12:10 15:40 17:10 18:40"),
                            (2, "PT/lisboa-lisbon 2026-07-01 04:19 13:46 17:37 21:09 22:26"),
                            (2, "PT/lisboa-lisbon 2026-12-20 06:15 12:40 15:01 17:21 18:38"),
                            (2, "VE/caracas 2026-12-20 05:25 12:26 15:43 18:12 19:22"),
                            (3, "PL/warszawa-warsaw 2026-03-10 04:22 11:46 14:50 17:33 19:05")):
            city, day, *printed = line.split()
            e = E.events(city, day)
            for p, v in zip(("fajr", "dhuhr", "asr", "maghrib", "isha"), printed):
                self.assertLessEqual(abs(P.to_minutes(e[p]) - P.to_minutes(v)), limit, (city, p))

    def test_named_sources_exist(self):
        d = E._data()[1]
        for iso, s in d["sources"].items():
            if iso == "note":
                continue
            doc = M.read_json(M.country_file(iso))
            ids = [a["id"] for a in doc["qwen"]["authorities"]] + list(doc["script_judgment"].get("timing_sources") or {})
            self.assertTrue(s["id"] in ids or s.get("name") and s.get("source_url"), iso)
        for name in [*d["regions"], d["default"]]:
            self.assertTrue(E.complete(d["conventions"][name]), name)


if __name__ == "__main__":
    unittest.main()
