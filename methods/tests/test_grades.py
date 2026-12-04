"""Standing (S1-S4), reproduction (R1-R4), the combined grade and table rows (0.3.0, D-038, D-039, D-040)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import (combined_grade, reproduction_grade, standing_grade, usable_rows,  # noqa: E402
                    check_claim)

OK = {"status": "verified", "secondary_forced": False}
NO = {"status": "rejected", "secondary_forced": False}
SRC = {"id": "a1"}


def claim(kind, url="https://awqaf.gov.example/p", source_type="primary", v=OK):
    c = {"source_url": url, "source_type": source_type}
    if kind:
        c["evidence_kind"] = kind
    return (c, v)


class Standing(unittest.TestCase):
    def test_s1_needs_sanction_and_operational(self):
        self.assertEqual(standing_grade(SRC, [claim("sanction"), claim("operational", "https://news.example/a")])[0], "S1")

    def test_s2_sanction_plus_independent_usage(self):
        claims = [claim("sanction"), claim("usage", "https://news.example/a", "secondary")]
        self.assertEqual(standing_grade(SRC, claims, {"gov.example"})[0], "S2")

    def test_s2_operational_plus_independent_usage(self):
        claims = [claim("operational", "https://tv.example/x"), claim("usage", "https://news.example/a", "secondary")]
        self.assertEqual(standing_grade(SRC, claims, {"gov.example"})[0], "S2")

    def test_usage_on_own_domain_or_app_is_not_independent(self):
        own = [claim("sanction"), claim("usage", "https://awqaf.gov.example/u")]
        self.assertEqual(standing_grade(SRC, own, {"gov.example"})[0], "S3")
        app = [claim("sanction"), claim("usage", "https://muslimpro.com/x", "secondary")]
        self.assertEqual(standing_grade(SRC, app, {"gov.example"})[0], "S3")

    def test_secondary_sanction_does_not_count(self):
        claims = [claim("sanction", "https://blog.example/x", "secondary"), claim("operational", "https://n.example/a")]
        self.assertEqual(standing_grade(SRC, claims)[0], "S3")

    def test_untyped_claims_infer_nothing(self):
        grade, reasons = standing_grade(SRC, [claim(None)])
        self.assertEqual(grade, "S3")
        self.assertTrue(any("evidence_kind" in r for r in reasons))

    def test_s4(self):
        self.assertEqual(standing_grade(None, [claim("sanction")])[0], "S4")
        self.assertEqual(standing_grade(SRC, [claim("sanction", v=NO)])[0], "S4")
        self.assertEqual(standing_grade(SRC, [])[0], "S4")
        self.assertEqual(standing_grade(dict(SRC, valid_to="2008-12-01"), [claim("sanction")])[0], "S4")
        self.assertEqual(standing_grade(dict(SRC, valid_to="2030-01-01"), [claim("sanction")], today="2026-12-04")[0], "S3")

    def test_evidence_kind_schema(self):
        errors = []
        check_claim(errors, "c", {"about": "usage", "source_url": "https://x.example", "source_type": "primary",
                                  "publisher": "p", "quote": "q", "quote_language": "en", "evidence_kind": "rumour"}, set())
        self.assertTrue(any("evidence_kind" in e for e in errors))


def rows(cities=("A",), months=(1,), own=True, rounds=False, days=(5,)):
    return [{"city_id": c, "date": f"2026-{m:02d}-{d:02d}", "own": own, "rounds": rounds}
            for c in cities for m in months for d in days]


def fit_of(rs, worst=1, oos_worst=0, seasonal=()):
    places = sorted({r["city_id"] for r in rs})
    from fit import season
    return {"residuals": {"worst": worst}, "rows": len(rs), "cities": places,
            "months": sorted({r["date"][:7] for r in rs}), "seasons": sorted({season(r["date"]) for r in rs}),
            "model": {"seasonal": list(seasonal)},
            "out_of_sample": [{"train": p, "test_worst": oos_worst} for p in places] if len(places) > 1 else []}


class Reproduction(unittest.TestCase):
    def test_r1(self):
        rs = rows(("A", "B"), (1, 4, 7, 10))
        self.assertEqual(reproduction_grade(fit_of(rs), rs)[0], "R1")

    def test_r1_needs_out_of_sample(self):
        rs = rows(("A", "B"), (1, 4, 7, 10))
        grade, reasons, _ = reproduction_grade(fit_of(rs, oos_worst=3), rs)
        self.assertEqual(grade, "R2")
        self.assertTrue(any("out-of-sample" in r for r in reasons))

    def test_r1_needs_seasonal_window_covered(self):
        rs = rows(("A", "B"), (1, 4, 7, 10))
        rule = {"name": "Ramadan Isha", "windows": [{"from": "2026-02-18", "to": "2026-03-19"}], "isha_interval_min": 120}
        self.assertEqual(reproduction_grade(fit_of(rs, seasonal=[rule]), rs)[0], "R2")
        rs2 = rs + rows(("A",), (3,))
        self.assertEqual(reproduction_grade(fit_of(rs2, seasonal=[rule]), rs2)[0], "R1")

    def test_r2_one_city_several_months(self):
        rs = rows(("A",), (1, 2, 3), days=(1, 15))
        self.assertEqual(reproduction_grade(fit_of(rs), rs)[0], "R2")

    def test_one_month_fit_is_r3(self):
        rs = rows(("A",), (10,), days=(1, 5, 10, 15, 20))
        self.assertEqual(reproduction_grade(fit_of(rs), rs)[0], "R3")

    def test_tolerance(self):
        rs = rows(("A",), (1, 2, 3), days=(1, 15))
        self.assertEqual(reproduction_grade(fit_of(rs, worst=2), rs)[0], "R4")
        self.assertEqual(reproduction_grade(fit_of(rs, worst=2), rs, stated_method=True)[0], "R3")
        rr = rows(("A",), (1, 2, 3), days=(1, 15), rounds=True)
        self.assertEqual(reproduction_grade(fit_of(rr, worst=2), rr)[0:3:2], ("R2", 2))

    def test_copy_is_r3(self):
        rs = rows(("A", "B"), (1, 4, 7, 10), own=False)
        self.assertEqual(reproduction_grade(fit_of(rs), rs)[0], "R3")

    def test_stated_only_and_nothing(self):
        self.assertEqual(reproduction_grade(None, [], stated_method=True)[0], "R3")
        self.assertEqual(reproduction_grade(None, [])[0], "R4")


class Combined(unittest.TestCase):
    def test_table(self):
        cases = {("S1", "R1"): "A", ("S2", "R2"): "A", ("S1", "R3"): "B", ("S3", "R1"): "B", ("S3", "R2"): "B",
                 ("S3", "R3"): "C", ("S1", "R4"): "C", ("S3", "R4"): "C", ("S4", "R1"): "D", ("S4", "R4"): "D"}
        for (s, r), g in cases.items():
            self.assertEqual(combined_grade(s, r), g, (s, r))


class TimingSourceSchema(unittest.TestCase):
    def test_errors(self):
        from checks import validate_timing_sources
        good = {"sources": [{"id": "a1", "type": None, "scope": {"level": "country"},
                             "roles": {"sanctions": [{"about": "usage", "source_url": "https://x.example",
                                                      "source_type": "primary", "publisher": "p", "quote": "q",
                                                      "quote_language": "en", "evidence_kind": "sanction"}]},
                             "valid_from": "1983", "seasonal": [{"windows": [{"from": "2026-02-18", "to": "2026-03-19"}]}]}]}
        self.assertEqual(validate_timing_sources(good), [])
        bad = {"sources": [{"id": "a1", "type": "ministry", "scope": {"level": "planet"}, "roles": {"approves": []},
                            "valid_to": "Dec 2008", "seasonal": [{"windows": []}]}]}
        self.assertEqual(len(validate_timing_sources(bad)), 5)


class TableRows(unittest.TestCase):
    def test_text_rows_pass(self):
        t = {"transcription": "text", "rows": [{"date": "2026-01-01", "fajr": "05:00"}]}
        self.assertEqual(len(usable_rows(t)), 1)

    def test_ocr_needs_two_agreeing_transcribers(self):
        a = {"fajr": "05:00", "isha": "19:00"}
        rows_ = [{"date": "2026-01-01", "ocr": [a, dict(a)]}, {"date": "2026-01-02", "ocr": [a, dict(a, isha="19:01")]}]
        t = {"transcription": {"method": "ocr", "transcribers": ["x", "y"]}, "rows": rows_}
        got = usable_rows(t)
        self.assertEqual([r["date"] for r in got], ["2026-01-01"])
        self.assertEqual(got[0]["isha"], "19:00")
        self.assertNotIn("ocr", got[0])
        self.assertEqual(usable_rows(dict(t, transcription={"method": "ocr", "transcribers": ["x", "x"]})), [])


if __name__ == "__main__":
    unittest.main()
