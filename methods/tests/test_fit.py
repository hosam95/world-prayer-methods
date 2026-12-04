"""The multi-row timetable fit (fit.py, plan 0.3.0 phase A step 3): synthetic tables made by praycalc with known
parameters must be recovered."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import fit as F  # noqa: E402
import praycalc as P  # noqa: E402

CITIES = [("TR/ankara", 39.93, 32.86, "Europe/Istanbul"), ("TR/izmir", 38.42, 27.14, "Europe/Istanbul")]
DIYANET_LIKE = {"fajr_angle": 18, "isha_angle": 17, "asr_school": "standard",
                "offsets_min": {"sunrise": -7, "dhuhr": 5, "asr": 4, "maghrib": 7}}
RAMADAN = {"name": "Ramadan Isha", "windows": [{"from": "2026-02-18", "to": "2026-03-19"}]}


def table(params, cities=CITIES, months=range(1, 13), days=(3, 17), rule=None):
    out = []
    for cid, lat, lon, tz in cities:
        for m in months:
            for d in days:
                day = f"2026-{m:02d}-{d:02d}"
                p = dict(params)
                if rule and any(w["from"] <= day <= w["to"] for w in rule["windows"]):
                    p = dict(p, isha_angle=None, isha_interval_min=rule["isha_interval_min"])
                c = P.compute(day, lat, lon, tz, p)
                out.append(dict(date=day, lat=lat, lon=lon, tz=tz, city_id=cid, **{k: P.hhmm(v) for k, v in c.items()}))
    return out


class MultiCityFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = table(DIYANET_LIKE)
        cls.fit = F.fit_model(cls.rows)

    def test_angles_school_and_offsets_recovered(self):
        m = self.fit["model"]
        self.assertAlmostEqual(m["fajr_angle"], 18, delta=0.15)
        self.assertAlmostEqual(m["isha_angle"], 17, delta=0.15)
        self.assertIsNone(m["isha_interval_min"])
        self.assertEqual(m["asr_school"], "standard")
        self.assertEqual(m["offsets_min"], {"sunrise": -7, "dhuhr": 5, "asr": 4, "maghrib": 7})
        self.assertEqual(m["rounding"], "nearest")

    def test_residuals_per_prayer_and_month(self):
        r = self.fit["residuals"]
        self.assertLessEqual(abs(r["worst"]), 1)
        self.assertEqual(set(r["per_prayer"]), set(P.PRAYERS))
        self.assertEqual(len(r["per_month"]["isha"]), 12)
        self.assertEqual(set(r["per_city"]["fajr"]), {"TR/ankara", "TR/izmir"})
        self.assertEqual(self.fit["cities"], ["TR/ankara", "TR/izmir"])
        self.assertEqual(len(self.fit["seasons"]), 4)

    def test_out_of_sample(self):
        oos = self.fit["out_of_sample"]
        self.assertEqual([o["train"] for o in oos], ["TR/ankara", "TR/izmir"])
        self.assertTrue(all(abs(o["test_worst"]) <= 1 for o in oos))

    def test_single_city_has_no_out_of_sample(self):
        one = [r for r in self.rows if r["city_id"] == "TR/ankara"]
        self.assertEqual(F.fit_model(one)["out_of_sample"], [])

    def test_hanafi_and_interval_recovered(self):
        rows = table({"fajr_angle": 18.5, "isha_interval_min": 90, "asr_school": "hanafi"}, cities=CITIES[:1])
        m = F.fit_model(rows)["model"]
        self.assertAlmostEqual(m["fajr_angle"], 18.5, delta=0.15)
        self.assertEqual(m["isha_interval_min"], 90)
        self.assertIsNone(m["isha_angle"])
        self.assertEqual(m["asr_school"], "hanafi")

    def test_rows_with_missing_prayers(self):
        rows = [{k: v for k, v in r.items() if k not in ("asr", "isha")} for r in self.rows[:10]]
        f = F.fit_model(rows)
        self.assertNotIn("asr", f["residuals"]["per_prayer"])
        self.assertIsNone(f["model"]["asr_school"])


class Seasonal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = table({"fajr_angle": 18.5, "isha_interval_min": 90}, rule=dict(RAMADAN, isha_interval_min=120),
                         cities=CITIES[:1], days=(3, 10, 17, 24))

    def test_rule_given(self):
        f = F.fit_model(self.rows, [dict(RAMADAN, isha_interval_min=120)])
        self.assertEqual(f["model"]["isha_interval_min"], 90)
        self.assertLessEqual(abs(f["residuals"]["worst"]), 1)

    def test_rule_value_fitted(self):
        f = F.fit_model(self.rows, [dict(RAMADAN, isha_interval_min=None)])
        rule = f["model"]["seasonal"][0]
        self.assertEqual(rule["isha_interval_min"], 120)
        self.assertTrue(rule["fitted"])

    def test_without_the_rule_ramadan_misses(self):
        f = F.fit_model(self.rows)
        self.assertGreaterEqual(abs(f["residuals"]["per_prayer"]["isha"]["worst"]), 10)
        march = f["residuals"]["per_month"]["isha"]["2026-03"]["worst"]
        self.assertGreaterEqual(abs(march), 10)


class Provenance(unittest.TestCase):
    def test_stated_value_kept_when_it_reproduces_and_flagged_when_not(self):
        rows = table(DIYANET_LIKE, cities=CITIES[:1])
        f = F.fit_model(rows)
        stated = {"fajr_angle": 18, "isha_angle": 19, "offsets_min": DIYANET_LIKE["offsets_min"]}
        by = {"fajr_angle": "stated_by_computer", "isha_angle": "stated_secondary", "offsets_min": "stated_by_sanctioner"}
        params, prov, flags = F.with_provenance(f, rows, stated, by, 1)
        self.assertEqual(prov["fajr_angle"], "stated_by_computer")
        self.assertEqual(params["fajr_angle"], 18)
        self.assertEqual(prov["offsets_min"], "stated_by_sanctioner")
        self.assertEqual(prov["isha_angle"], "fitted")
        self.assertAlmostEqual(params["isha_angle"], 17, delta=0.15)
        self.assertEqual(len(flags), 1)
        self.assertIn("isha_angle", flags[0])


if __name__ == "__main__":
    unittest.main()


class TableFiles(unittest.TestCase):
    """methods.table_rows reads multi-city tables from data/timetables/tables (OCR rows need no cached page)."""
    def test_multi_city_ocr_table(self):
        import json
        import tempfile
        import methods as M
        rows = table(DIYANET_LIKE, months=(1, 4, 7, 10), days=(5,))
        ocr = [{"date": r["date"], "city_id": r["city_id"], "ocr": [{k: r[k] for k in P.PRAYERS}] * 2} for r in rows]
        t = {"source_id": "a1", "source_url": "https://diyanet.gov.tr/takvim.pdf", "rounds": False,
             "transcription": {"method": "ocr", "transcribers": ["agent-1", "agent-2"]}, "rows": ocr}
        cities = {cid: {"lat": lat, "lon": lon, "tz": tz} for cid, lat, lon, tz in CITIES}
        old = M.TABLES
        with tempfile.TemporaryDirectory() as d:
            M.TABLES = d
            try:
                with open(Path(d) / "TR.a1.takvim.json", "w", encoding="utf-8") as f:
                    json.dump(t, f)
                got, urls = M.table_rows({"iso2": "XX_TEST", "parts": {}}, "a1", cities, {"diyanet.gov.tr"})
                self.assertEqual(got, [])           # another country's file is not read
                got, urls = M.table_rows({"iso2": "TR", "parts": {}}, "a1", cities, {"diyanet.gov.tr"})
            finally:
                M.TABLES = old
        self.assertEqual(len(got), 8)
        self.assertTrue(all(r["own"] for r in got))
        self.assertEqual(urls, ["https://diyanet.gov.tr/takvim.pdf"])
        from checks import reproduction_grade
        f = F.fit_model(got)
        self.assertEqual(reproduction_grade(f, got)[0], "R1")
