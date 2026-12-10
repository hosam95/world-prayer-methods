"""D-043: cited-elevation rules in methods.table_elevations, table_rows, table_page_urls and model_block.
Every path and fetch is faked in a temp directory; the real data folder is never read or written."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fit as F  # noqa: E402
import methods as M  # noqa: E402
import praycalc as P  # noqa: E402


def hhmm(m):
    m = round(m) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


TABLE_URL = "https://table.example.org/times"
ELEV_URL = "https://ency.example.org/bandung"
ROW_URL = "https://table.example.org/times"
QUOTE = "The city of Bandung sits at 768 m above sea level"

PAGES = {}   # url -> page dict, read by the fake load_page


def page(text, ok=True):
    return {"ok": ok, "text": text, "error": None if ok else "HTTP 404", "raw": None}


def fake_load_page(url):
    return PAGES.get(url)


def table(**extra):
    t = {"source_id": "s2", "source_url": TABLE_URL, "transcription": "text", "rows": [], **extra}
    return t


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = self.tmp.name
        self.tables = os.path.join(root, "tables")
        os.makedirs(self.tables)
        for name, val in (("TABLES", self.tables), ("TIMETABLES", root),
                          ("load_page", fake_load_page)):
            p = mock.patch.object(M, name, val)
            p.start()
            self.addCleanup(p.stop)
        PAGES.clear()
        self.addCleanup(PAGES.clear)

    def write_table(self, fname, t):
        M.write_json(os.path.join(self.tables, fname), t)
        return t


class TableElevations(Sandbox):
    def test_valid_elevation_counts(self):
        PAGES[ELEV_URL] = page(QUOTE)
        t = table(elevations={"ZZ/a": {"m": 768, "source_url": ELEV_URL, "quote": QUOTE}})
        self.assertEqual(M.table_elevations(t), {"ZZ/a": 768.0})

    def test_quote_not_in_page_drops_the_place(self):
        PAGES[ELEV_URL] = page("Some other article about a different city.")
        t = table(elevations={"ZZ/a": {"m": 768, "source_url": ELEV_URL, "quote": QUOTE}})
        self.assertEqual(M.table_elevations(t), {})

    def test_quote_stating_another_number_drops_the_place(self):
        PAGES[ELEV_URL] = page("The city of Bandung sits at 905 m above sea level")
        t = table(elevations={"ZZ/a": {"m": 768, "source_url": ELEV_URL,
                                       "quote": "The city of Bandung sits at 905 m above sea level"}})
        self.assertEqual(M.table_elevations(t), {})

    def test_missing_page_drops_the_place(self):
        t = table(elevations={"ZZ/a": {"m": 768, "source_url": ELEV_URL, "quote": QUOTE}})
        self.assertEqual(M.table_elevations(t), {})

    def test_failed_page_drops_the_place(self):
        PAGES[ELEV_URL] = page("", ok=False)
        t = table(elevations={"ZZ/a": {"m": 768, "source_url": ELEV_URL, "quote": QUOTE}})
        self.assertEqual(M.table_elevations(t), {})


def two_city_rows():
    """2 rows, one per city, with exact praycalc times as a printed table holds them."""
    rows = []
    for city, lat, lon in (("a", 35.0, 10.0), ("b", 36.0, 11.0)):
        c = P.compute("2026-04-10", lat, lon, "Africa/Tunis", {"fajr_angle": 18, "isha_angle": 17})
        rows.append(dict({k: hhmm(c[k]) for k in P.PRAYERS}, date="2026-04-10", lat=lat, lon=lon,
                         tz="Africa/Tunis", city_id=city))
    return rows


class TableRows(Sandbox):
    def test_rows_of_the_elevated_city_get_elevation_m(self):
        rows = two_city_rows()
        PAGES[TABLE_URL] = page("\n".join("  ".join(r[k] for k in P.PRAYERS) for r in rows))
        PAGES[ELEV_URL] = page(QUOTE)
        t = self.write_table("ZZ.s2.json", table(rows=rows,
                                                 elevations={"a": {"m": 768, "source_url": ELEV_URL,
                                                                   "quote": QUOTE}}))
        doc = {"iso2": "ZZ", "parts": {}}
        out, urls = M.table_rows(doc, "s2", {}, set())
        self.assertEqual(len(out), 2)
        a = next(r for r in out if r["city_id"] == "a")
        b = next(r for r in out if r["city_id"] == "b")
        self.assertEqual(a["elevation_m"], 768.0)
        self.assertNotIn("elevation_m", b)
        self.assertIn(TABLE_URL, urls)


class TablePageUrls(Sandbox):
    def test_elevation_source_urls_are_listed_once(self):
        rows = two_city_rows()
        PAGES[TABLE_URL] = page("\n".join("  ".join(r[k] for k in P.PRAYERS) for r in rows))
        self.write_table("ZZ.s2.json", table(
            rows=rows,
            elevations={"a": {"m": 768, "source_url": ELEV_URL, "quote": QUOTE},
                        "b": {"m": 250, "source_url": ELEV_URL, "quote": "x sits at 250 m"}}))
        urls = M.table_page_urls()
        self.assertEqual(urls.count(ELEV_URL), 1)
        self.assertIn(TABLE_URL, urls)


class ModelBlock(Sandbox):
    def test_model_block_exports_elevations_m(self):
        """Synthetic rows computed at elevation 768 (city a) and 0 (city b) make the fit pick "elevation"."""
        rows = []
        for city, lat, lon, h in (("a", -6.9, 107.6, 768), ("b", -6.2, 106.8, 0)):
            for d in ("2026-01-10", "2026-04-10", "2026-07-10", "2026-10-10"):
                c = P.compute(d, lat, lon, "Asia/Jakarta",
                              {"fajr_angle": 20, "isha_angle": 18, "elevation_m": h})
                rows.append(dict({k: hhmm(c[k]) for k in P.PRAYERS}, date=d, lat=lat, lon=lon,
                                 tz="Asia/Jakarta", city_id=city, elevation_m=h, own=True))
        fitres = F.fit_model(rows)
        self.assertEqual(fitres["model"]["horizon"], "elevation")
        block = M.model_block(fitres, rows, {}, {}, 1, {}, [TABLE_URL])
        self.assertEqual(block["elevations_m"], {"a": 768, "b": 0})


if __name__ == "__main__":
    unittest.main()