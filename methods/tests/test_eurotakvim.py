"""eurotakvim.py: the published European criteria, and Diyanet's printed tables (D-133)."""
import os
import sys
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eurotakvim as E
import highlat as H
import methods as M
import praycalc as P

YEAR = [(date(2026, 1, 1) + timedelta(i)).isoformat() for i in range(365)]


def diff(a, b):
    return abs((a - b + 720) % 1440 - 720)


class EuroTakvim(unittest.TestCase):
    def test_printed_rows(self):
        # Diyanet, Zurich (namazvakitleri.diyanet.gov.tr), summer: Isha as printed, 2027 rows
        for day, isha in (("2027-05-20", "22:54"), ("2027-06-01", "23:00"), ("2027-06-21", "23:10"), ("2027-07-10", "23:02")):
            self.assertLessEqual(diff(E.times(day, 47.377, 8.541, "Europe/Zurich")["isha"], P.to_minutes(isha)), 1.5, day)

    def test_local_tables(self):
        cities, worst = M.load_cities(), {}
        for name in ("DE.a1.diyanet_yearly_2026", "NL.a1.diyanet_yearly_2026"):
            for r in (M.read_json(os.path.join(H.TABLES, name + ".json")) or {"rows": []})["rows"]:
                c = cities.get(r["city_id"]) or {}
                t = E.times(r["date"], *(r.get(k, c.get(k)) for k in ("lat", "lon", "tz")))
                for p in P.PRAYERS:
                    key = r["city_id"], p in ("fajr", "isha")
                    worst[key] = max(worst.get(key, 0), diff(t[p], P.to_minutes(r[p])))
        if not worst:
            self.skipTest("tables are local only")
        for (city, estimated), w in worst.items():
            tie = city == "NL/the-hague"                                    # a near tie, see the module text
            self.assertLess(w, 9 if estimated and tie else 2.6, city)

    def test_every_prayer_every_day_to_the_pole_and_in_order(self):
        for lat in (44.6, 52, 60, 66, 70, 78, -50, -68):
            for d in YEAR[::5]:
                t = E.times(d, lat, 15, "UTC")
                self.assertTrue(all(t[p] is not None for p in P.PRAYERS if p != "asr"), (lat, d))
                base = t["dhuhr"]
                after = [(t[p] - base) % 1440 for p in ("maghrib", "isha", "fajr", "sunrise")]
                self.assertEqual(after, sorted(after), (lat, d))

    def test_five_hour_minimum(self):
        for lat, d in ((65.5, "2026-06-21"), (70, "2026-06-21"), (70, "2026-12-21")):
            t = E.times(d, lat, 20, "UTC")
            night = (t["sunrise"] - t["maghrib"]) % 1440
            self.assertGreaterEqual(min(night, 1440 - night), 299, (lat, d))

    def test_no_jump_from_day_to_day(self):
        for lat in (46, 50, 55, 58):
            v = [E.times(d, lat, 10, "UTC")["isha"] for d in YEAR]
            self.assertLess(max(diff(a, b) for a, b in zip(v, v[1:])), 13, lat)

    def test_fitter_uses_a_declared_formula(self):
        import fit as F
        rows = []
        for city, lat, lon in (("A", 48.2, 16.4), ("B", 52.5, 13.4)):
            for d in YEAR[::30]:
                t = E.times(d, lat, lon, "Europe/Vienna")
                rows.append(dict({p: P.hhmm(round(t[p])) for p in P.PRAYERS}, date=d, city_id=city, lat=lat, lon=lon, tz="Europe/Vienna"))
        f = F.fit_model(rows, None, "eurotakvim")
        self.assertEqual((f["model"]["formula"], f["residuals"]["worst"], len(f["out_of_sample"])), ("eurotakvim", 0, 2))
        params, prov, flags = F.with_provenance(f, rows, {"fajr_angle": 15}, {"fajr_angle": "stated_by_computer"}, 1)
        self.assertEqual((params["fajr_angle"], prov["fajr_angle"], flags), (18, "stated_by_formula", []))

    def test_declared_sources_exist_and_are_quoted(self):
        d = M.read_json(M.FORMULAS)
        for key, s in d["sources"].items():
            iso, aid = key.split(".")
            doc = M.read_json(os.path.join(M.DATA, "countries", iso + ".json"))
            self.assertIn(aid, [a["id"] for a in doc["qwen"]["authorities"]])
            self.assertIn(s["formula"], d["formulas"])
            for e in s["evidence"]:
                pg = M.load_page(e["source_url"])
                if pg and pg["ok"]:                 # cached pages are local only
                    self.assertIn(" ".join(e["quote"].split()), " ".join(pg["text"].split()))

    def test_below_the_limit_only_angles(self):
        t, c = E.times("2026-06-21", 41, 29, "Europe/Istanbul"), P.compute("2026-06-21", 41, 29, "Europe/Istanbul", {"fajr_angle": 18, "isha_angle": 16})
        self.assertLess(diff(t["fajr"], c["fajr"]), 1.5)


if __name__ == "__main__":
    unittest.main()
