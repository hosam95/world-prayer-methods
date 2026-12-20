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

    def test_named_sources_exist(self):
        d = E._data()[1]
        for iso, s in d["sources"].items():
            if iso == "note":
                continue
            doc = M.read_json(M.country_file(iso))
            ids = [a["id"] for a in doc["qwen"]["authorities"]] + list(doc["script_judgment"].get("timing_sources") or {})
            self.assertIn(s["id"], ids, iso)
        for name in [*d["regions"], d["default"]]:
            self.assertTrue(E.complete(d["conventions"][name]), name)


if __name__ == "__main__":
    unittest.main()
