"""D-042: end-to-end grading rules in methods.grade_country / grade_city: schedule_of, research-added
sources and not_reproduced cities. Every path and fetch is faked in a temp directory; the real data
folder is never read or written."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import methods as M  # noqa: E402
import praycalc as P  # noqa: E402


def hhmm(m):
    m = round(m) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


TABLE_URL = "https://table.example.org/times"
CLAIM_URL = "https://table.example.org/about"   # same registrable domain: the table is on the source's own site

PAGES = {}   # url -> page text, read by the fake load_page


def fake_load_page(url):
    return {"ok": True, "text": PAGES.get(url, ""), "error": None, "raw": None}


def fake_judge_claims(claims):
    verified = {"status": "verified", "reasons": [], "secondary_forced": False, "numbers_missing": []}
    return [(c, verified) for c in claims]


def synth_rows():
    """2 cities x 4 seasons of exact times from praycalc (Fajr 18, Isha 17), as a printed table holds them."""
    rows = []
    for city, lat, lon in (("a", 35.0, 10.0), ("b", 36.0, 11.0)):
        for d in ("2026-01-10", "2026-04-10", "2026-07-10", "2026-10-10"):
            c = P.compute(d, lat, lon, "Africa/Tunis", {"fajr_angle": 18, "isha_angle": 17})
            rows.append(dict({k: hhmm(c[k]) for k in P.PRAYERS}, date=d, lat=lat, lon=lon,
                             tz="Africa/Tunis", city_id=city))
    return rows


def primary_claim(kind="operational"):
    return {"source_url": CLAIM_URL, "source_type": "primary", "evidence_kind": kind, "about": "timetable",
            "publisher": "the body itself", "quote": "the schedule is computed by this body",
            "quote_language": "en"}


def source(sid, name, roles=None, **extra):
    return {"id": sid, "name": name, "type": None, "authority_type": None, "authority_scope": "national",
            "scope": {"level": "country", "regions": [], "cities": [], "community": None},
            "roles": {r: [] for r in M.K.TIMING_ROLES}, **(roles and {"roles": roles} or {}),
            "valid_from": None, "valid_to": None, "superseded_by": None, "seasonal": [], **extra}


def country_doc():
    return {"iso2": "ZZ",
            "qwen": {"claims": [],
                     "authorities": [{"id": "a1", "name": "ZZ national authority", "scope": "national",
                                      "cities": [], "parameters": None}]},
            "parts": {},
            "script_judgment": {"authorities": {"a1": {"tier": "T3"}}}}


class GradingSandbox(unittest.TestCase):
    """A temp data dir wired into methods, with every page verified and every table row found in its page."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = self.tmp.name
        self.tables = os.path.join(root, "tables")
        os.makedirs(self.tables)
        os.makedirs(os.path.join(root, "sources_timing"))
        os.makedirs(os.path.join(root, "countries"))
        os.makedirs(os.path.join(root, "cities"))
        PAGES.clear()
        self.addCleanup(PAGES.clear)
        for name, val in (("SOURCES_TIMING", os.path.join(root, "sources_timing")),
                          ("TABLES", self.tables), ("TIMETABLES", root),
                          ("CITIES", os.path.join(root, "cities")), ("COUNTRIES", os.path.join(root, "countries")),
                          ("load_page", fake_load_page), ("judge_claims", fake_judge_claims)):
            p = mock.patch.object(M, name, val)
            p.start()
            self.addCleanup(p.stop)

    def write_sources(self, *sources):
        rec = {"iso2": "ZZ", "sources": list(sources)}
        M.write_json(os.path.join(M.SOURCES_TIMING, "ZZ.json"), rec)

    def write_table(self, fname, source_id, rows, **extra):
        t = {"source_id": source_id, "source_url": TABLE_URL, "transcription": "text", "rows": rows, **extra}
        M.write_json(os.path.join(self.tables, fname), t)
        PAGES[TABLE_URL] = "\n".join("  ".join(r[k] for k in P.PRAYERS) for r in rows)
        return t


class ScheduleOf(GradingSandbox):
    def test_a1_reproduces_s2s_table(self):
        rows = synth_rows()
        self.write_sources(source("a1", "ZZ national authority", schedule_of="s2"),
                           source("s2", "Research producer", roles={"computes": [primary_claim()]},
                                  imported_from="research"))
        self.write_table("ZZ.research.json", "s2", rows)
        doc = country_doc()
        ctx = M.grade_country(doc, {})
        sj = doc["script_judgment"]
        a1 = sj["authorities"]["a1"]
        s2 = sj["timing_sources"]["s2"]
        self.assertIn(a1["reproduction"], ("R1", "R2"))
        self.assertEqual(a1["reproduction"], s2["reproduction"])
        self.assertTrue(any("tables of s2" in w for w in a1["reproduction_reasons"]))
        self.assertIn("a1", ctx)


class ResearchAddedSources(GradingSandbox):
    def test_research_source_graded_but_not_used_by_cities(self):
        rows = synth_rows()
        self.write_sources(source("a1", "ZZ national authority", schedule_of="s2"),
                           source("s2", "Research producer", roles={"computes": [primary_claim()]},
                                  imported_from="research"))
        self.write_table("ZZ.research.json", "s2", rows)
        doc = country_doc()
        ctx = M.grade_country(doc, {})
        s2 = doc["script_judgment"]["timing_sources"]["s2"]
        self.assertEqual(s2["name"], "Research producer")
        self.assertIn(s2["standing"], ("S1", "S2", "S3", "S4"))
        self.assertIn(s2["reproduction"], ("R1", "R2", "R3", "R4"))
        self.assertIn(s2["grade"], ("A", "B", "C", "D"))
        self.assertNotIn("s2", ctx)   # cities only use the sources their answers name


class NotReproduced(GradingSandbox):
    def test_missed_city_capped_at_r3_with_the_reason(self):
        rows = synth_rows()
        self.write_sources(source("a1", "ZZ national authority",
                                  roles={"computes": [primary_claim(), primary_claim("sanction")]}))
        self.write_table("ZZ.national.json", "a1", rows,
                         not_reproduced=[{"city_id": "ZZ/b", "why": "its own Isha rows sit 4 min off"}])
        doc = country_doc()
        ctx = M.grade_country(doc, {})
        self.assertEqual(M.not_reproduced("ZZ", ["a1"]), {"ZZ/b": "its own Isha rows sit 4 min off"})
        self.assertEqual(M.not_reproduced("ZZ", ["nobody"]), {})

        cdoc = {"city_id": "ZZ/b",
                "qwen": {"applies": "confirmed", "claims": []},
                "script_judgment": {"authority_id": "a1"}}
        M.grade_city(cdoc, doc, ctx)
        sj = cdoc["script_judgment"]
        self.assertEqual(sj["reproduction"], "R3")
        self.assertTrue(any("its own Isha rows sit 4 min off" in w for w in sj["reproduction_reasons"]))
        self.assertEqual(sj["grade"], M.K.combined_grade(sj["standing"], "R3"))


class ControlWithoutScheduleOf(GradingSandbox):
    def test_authority_without_tables_is_r4(self):
        self.write_sources(source("a1", "ZZ national authority"))
        doc = country_doc()
        ctx = M.grade_country(doc, {})
        a1 = doc["script_judgment"]["authorities"]["a1"]
        self.assertEqual(a1["reproduction"], "R4")
        self.assertTrue(any("no usable model" in w for w in a1["reproduction_reasons"]))
        self.assertIn("a1", ctx)


if __name__ == "__main__":
    unittest.main()