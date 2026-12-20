"""adhan.py and data/adhan_rules.json (D-129)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import adhan as A
import checks as K
import highlat as H
import methods as M
import praycalc as P

DATA = A.load()
TIMES = {"fajr": 400, "sunrise": 500, "dhuhr": 780, "asr": 930, "sunset": 1060, "maghrib": 1065, "isha": 1150}


def table(name):
    t = M.read_json(os.path.join(H.TABLES, name + ".json"))
    return t and t["rows"]


class Adhan(unittest.TestCase):
    def test_turkey_depends_on_ramadan(self):
        r = DATA["sources"]["TR.a1"]["adhan"]
        self.assertEqual(A.adjust(r, TIMES, "2026-12-20", False)["fajr"], 440)
        self.assertEqual(A.adjust(r, TIMES, "2026-03-01", True)["fajr"], 400)

    def test_istanbul_winter_window_crosses_the_new_year(self):
        r = A.rules_for(DATA, "TR.a1", "TR/istanbul")
        for day, fajr in (("2026-11-06", 440), ("2026-11-07", 400), ("2027-01-01", 400), ("2027-03-12", 400), ("2027-03-13", 440)):
            self.assertEqual(A.adjust(r, TIMES, day, False)["fajr"], fajr, day)
        self.assertEqual(A.adjust(A.rules_for(DATA, "TR.a1", "TR/ankara"), TIMES, "2027-01-01", False)["fajr"], 440)
        self.assertEqual(A.rules_for(DATA, "XX.a1"), {})

    def test_balkan_dawn_adhan_is_set_from_sunrise(self):
        for source, offset in (("BA.a1", -35), ("XK.a1", -45)):
            r = A.rules_for(DATA, source)
            out = A.adjust(r, TIMES, "2026-12-20", False)
            self.assertEqual(out["fajr"], TIMES["sunrise"] + offset)
            self.assertEqual({k: v for k, v in out.items() if k != "fajr"}, {k: v for k, v in TIMES.items() if k != "fajr"})
            self.assertEqual(A.adjust(r, TIMES, "2027-02-20", True)["fajr"], TIMES["fajr"])

    def test_other_prayers_and_input_untouched(self):
        before = dict(TIMES)
        out = A.adjust(DATA["sources"]["TR.a1"]["adhan"], TIMES, "2026-12-20", False)
        self.assertEqual(TIMES, before)
        self.assertEqual({k: v for k, v in out.items() if k != "fajr"}, {k: v for k, v in TIMES.items() if k != "fajr"})

    def test_window_is_inclusive(self):
        r = DATA["sources"]["RU.a2"]["timetable"]
        for day, inside in (("2026-05-04", False), ("2026-05-05", True), ("2026-08-07", True), ("2026-08-08", False)):
            self.assertEqual(A.applies(r["isha"][0]["when"], day, False), inside, day)

    def test_south_african_mosques_call_after_the_start(self):
        """Medians of 33 mosques' own azaan tables (D-147); June has its own Fajr gap, Johannesburg its own Dhuhr."""
        r = A.rules_for(DATA, "ZA.a3", "ZA/johannesburg")
        june, december = (A.adjust(r, dict(TIMES, dhuhr=735), d, False) for d in ("2026-06-15", "2026-12-15"))
        self.assertEqual((june["fajr"], december["fajr"]), (TIMES["sunrise"] - 76, TIMES["sunrise"] - 55))
        self.assertEqual((june["dhuhr"], june["asr"]), (765, TIMES["asr"] + 20))
        self.assertEqual(A.adjust(A.rules_for(DATA, "ZA.a3", "ZA/pretoria"), TIMES, "2026-12-15", False)["dhuhr"], 780)

    def test_a_late_fajr_adhan_never_applies_in_ramadan(self):
        """The fast starts at dawn: an event later than the start would let people eat too long (D-148)."""
        for name, src in DATA["sources"].items():
            for city in [None, *(src.get("cities") or {})]:
                r = A.rules_for(DATA, name, city)
                for month in range(1, 13):
                    for day in ("01", "10", "15", "20", "28"):
                        out = A.adjust(r, TIMES, f"2026-{month:02d}-{day}", True)
                        self.assertLessEqual(out["fajr"], TIMES["fajr"], (name, city, month, day))

    def test_islamabad_calendar(self):
        """The printed azan times of the 2015 Nizam-e-Salaat calendar, winter, summer and Friday (D-149)."""
        r = A.rules_for(DATA, "PK.a3", "PK/islamabad")
        got = [A.adjust(r, dict(TIMES, dhuhr=729), d, False)["dhuhr"] for d in ("2026-10-15", "2027-04-14", "2026-04-15", "2026-10-16")]
        self.assertEqual(got, [780, 780, 795, 765])                    # 2026-10-16 is a Friday

    def test_fixed_dhuhr_never_precedes_the_time(self):
        rules = {"dhuhr": [{"fixed": "13:00"}]}
        self.assertEqual(A.adjust(rules, dict(TIMES, dhuhr=784), "2026-02-12", False)["dhuhr"], 784)

    def test_missing_anchor_keeps_the_time(self):
        self.assertEqual(A.adjust({"fajr": [{"anchor": "sunrise", "offset_min": -60}]}, {"fajr": 5}, "2026-01-01", False), {"fajr": 5})

    def test_after_midnight(self):
        self.assertEqual(A.adjust({"isha": [{"anchor": "maghrib", "offset_min": 90}]}, {"maghrib": 1400}, "2026-06-20", False)["isha"], 50)

    def test_quotes_are_on_the_cached_pages(self):
        ev = [e for s in DATA["sources"].values() for e in s["evidence"]] + DATA["high_latitude_evidence"]
        seen = 0
        for e in ev:
            if e.get("browser_only"):               # the page is written by a script: read in a browser
                continue
            pg = M.load_page(e["source_url"])
            if pg and pg["ok"]:
                seen += 1
                self.assertTrue(K.quote_in_text(e["quote"], pg["text"]), e["quote"][:60])
        if not seen:
            self.skipTest("no page cache on this machine")

    def test_rules_reproduce_the_printed_tables(self):
        rows = table("RU.a2.dumrt_csv2026_kazan")
        if rows is None:
            self.skipTest("tables are local only")
        src = DATA["sources"]["RU.a2"]
        for r in rows:
            t = {k: P.to_minutes(r[k]) for k in ("fajr", "sunrise", "dhuhr", "maghrib", "isha")}
            t["sunset"] = t["maghrib"]
            mosque, start = A.adjust(src["adhan"], t, r["date"], False), A.adjust(src["timetable"], t, r["date"], False)
            self.assertLessEqual(abs(mosque["fajr"] - P.to_minutes(r["fajr_mosque_printed"])), 1, r["date"])
            self.assertEqual(mosque["dhuhr"], t["dhuhr"], r["date"])
            self.assertLessEqual(abs(start["fajr"] - t["fajr"]), 1, r["date"])
            self.assertLessEqual(abs(start["isha"] - t["isha"]), 1, r["date"])
        for r in table("TJ.a1.namaz_dushanbe_2025_2026") or []:
            self.assertEqual(r["dhuhr"], "12:40")

    def test_high_latitude_entries_match_the_measurement(self):
        if not os.path.exists(H.OUT):
            self.skipTest("highlat.py has not been run")
        fit = M.read_json(H.OUT)
        for s, e in DATA["high_latitude"].items():
            for p in ("fajr", "isha"):
                if e[p]["rule"] in ("eurotakvim", "norway"):    # checked in test_eurotakvim.py, test_norway.py
                    continue
                if e[p]["rule"] in ("seasonal_curve", "window", "angle"):      # measured separately: checked below
                    continue
                best = fit[e["table"]][p]["best"]
                self.assertEqual((best["rule"], best["value"]), (e[p]["rule"], e[p]["value"]), (s, p))

    def test_window_and_angle_rules_match_the_printed_table(self):
        """Every printed day of the table (Sydney: since its method changed), with the largest miss allowed."""
        limit = {"RU.a2": 4, "FI.a2": 6.1, "XK.a1": 4, "AU.a1": 3}
        for s, e in DATA["high_latitude"].items():
            e = {**e, **e["below_lat"]} if s == "FI.a2" else e          # Helsinki's own curve, used in southern Finland
            if e["fajr"]["rule"] not in ("window", "angle"):
                continue
            for r in table(e["table"]) or []:
                if r["date"] < e.get("valid_from", ""):
                    continue
                if (s, r["date"]) == ("RU.a2", "2026-05-05"):       # prints Fajr 23:54, the evening before (D-144)
                    continue
                c = M.load_cities()[r["city_id"]]
                place = (r["date"], c["lat"], c["lon"], c["tz"])
                sun = P.compute(*place, {}, high_lat="none")
                for p in ("fajr", "isha"):
                    g = H.gap(e[p]["rule"], e[p]["value"], place, e[p]["angle"], p) + e[p]["offset_min"]
                    t = sun["sunrise"] - g if p == "fajr" else sun["maghrib"] + g
                    self.assertLessEqual(abs((P.to_minutes(r[p]) - t + 720) % 1440 - 720), limit[s], (s, p, r["date"]))

    def test_seasonal_curves_match_every_printed_day(self):
        for s, e in DATA["high_latitude"].items():
            for p, sun in (("fajr", "sunrise"), ("isha", "maghrib")):
                if e[p]["rule"] != "seasonal_curve":
                    continue
                for r in table(e["table"]) or []:
                    c = M.load_cities()[r["city_id"]]
                    place = (r["date"], c["lat"], c["lon"], c["tz"])
                    t = P.compute(*place, {}, high_lat="none")[sun]
                    g = H.gap("seasonal_curve", e[p]["value"], place, None, p)
                    self.assertLessEqual(abs(t + (g if p == "isha" else -g) - P.to_minutes(r[p])), 3, (s, p, r["date"]))


if __name__ == "__main__":
    unittest.main()
