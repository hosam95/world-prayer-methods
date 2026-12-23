"""export.py carries a complete event method for every city (D-138)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import events as E
import export as X


class ExportEvents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = X.build()

    def test_every_city_has_a_complete_method_with_a_basis(self):
        self.assertEqual(len(self.recs), len(E._data()[2]))
        for r in self.recs:
            m = r["event_method"]
            self.assertTrue(E.complete(m["parameters"]), r["city_id"])
            self.assertIn(m["basis"], ("model", "stated", "country", "convention"))
            self.assertTrue(m["source"] or m["basis"] == "convention", r["city_id"])

    def test_every_rule_used_is_explained(self):
        used = {rule["rule"] for r in self.recs for rule in (r["event_method"]["high_latitude"] or {}).values()
                if isinstance(rule, dict) and "rule" in rule}
        self.assertIn("seasonal_curve", used)
        self.assertLessEqual(used, set(X.RULES))

    def test_every_field_used_is_explained(self):
        used = {k for r in self.recs for k in r["event_method"]["parameters"]}
        self.assertIn("elevation_m", used)
        self.assertLessEqual(used, set(X.FIELDS))

    def test_release_alone_gives_the_same_times(self):
        """An app needs nothing but the release file (D-172)."""
        for r in json.loads(json.dumps(self.recs)):
            for day, ramadan in (("2027-02-20", True), ("2027-06-21", False), ("2027-12-21", False)):
                own = E.events(r["city_id"], day, ramadan)
                got = E.compute(r["event_method"], day, r["lat"], r["lon"], r["tz"], ramadan)
                self.assertEqual(got, {k: own[k] for k in got}, (r["city_id"], day))

    def test_divided_cities_keep_their_grade_and_no_single_model(self):
        for r in self.recs:
            if r["standing"] == "S4" and len(r["timing_sources"]) > 1:
                self.assertEqual((r["grade"], r["model"]), ("D", None), r["city_id"])

    def test_method_survives_json(self):
        for r in self.recs[::50]:
            self.assertEqual(json.loads(json.dumps(r["event_method"])), r["event_method"])


if __name__ == "__main__":
    unittest.main()
