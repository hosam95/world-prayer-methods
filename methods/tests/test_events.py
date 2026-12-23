"""events.py: every listed city gets six adhan times, in order, every day (D-138)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import events as E
import methods as M
import praycalc as P

DAYS = ("2027-03-25", "2027-06-21", "2027-09-10", "2027-12-21", "2033-02-18", "2036-06-21")      # 2033-02-18 is a Friday


PRINTED_ID = (
    ("ID/bandung", "2026-02-01", "05:43", "18:23"),
    ("ID/bandung", "2026-06-15", "05:51", "17:49"),
    ("ID/bandung", "2026-12-28", "05:28", "18:14"),
    ("ID/jakarta", "2026-02-01", "05:52", "18:21"),
    ("ID/jakarta", "2026-06-15", "05:57", "17:49"),
    ("ID/jakarta", "2026-12-28", "05:36", "18:12"),
)

# printed days of the mosques of D-169
D169 = (
    ("CA/edmonton", "2026-06-21", "02:56 05:03 13:37 18:04 22:07 23:22"),
    ("CA/edmonton", "2026-08-21", "04:00 06:23 13:38 17:34 20:48 23:04"),
    ("CA/edmonton", "2026-12-21", "07:37 09:48 13:34 15:03 17:16 19:24"),
    ("CA/calgary", "2026-06-21", "03:51 05:21 13:38 18:00 21:55 23:25"),
    ("CA/calgary", "2026-12-21", "08:07 09:37 13:34 15:15 17:32 19:02"),
    ("CA/toronto", "2026-06-21", "03:45 05:36 13:19 18:40 21:03 22:40"),
    ("CA/toronto", "2026-12-21", "06:21 07:48 12:16 15:01 16:44 18:02"),
    ("CA/ottawa", "2026-06-21", "03:17 05:15 13:05 17:15 20:55 22:54"),
    ("CA/ottawa", "2026-12-21", "06:10 07:40 12:01 14:06 16:23 17:53"),
    ("CA/vancouver", "2026-01-01", "06:10 08:05 12:26 14:40 16:29 18:02"),
    ("CA/vancouver", "2026-06-21", "02:43 05:06 13:24 18:46 21:28 23:09"),
)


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
                            (2, "TH/krung-thep-maha-nakhon-bangkok 2026-01-01 05:18 12:23 15:38 18:03 19:19"),
                            (2, "BG/sofia 2026-01-01 06:14 12:35 14:49 17:10 18:39"),
                            (2, "BG/sofia 2026-07-01 03:36 13:35 17:39 21:16 23:14"),
                            (2, "CY/lefkosia-nicosia 2026-07-03 03:52 12:58 16:45 20:14 21:46"),
                            (2, "LU/luxembourg-ville 2026-01-01 07:08 12:39 14:28 16:45 18:10"),
                            (3, "LU/luxembourg-ville 2026-07-01 03:35 13:39 17:57 21:46 23:43"),
                            (3, "SI/ljubljana 2026-06-01 02:28 13:02 17:10 20:52 22:45"),
                            (3, "SI/ljubljana 2026-12-27 05:48 12:05 14:07 16:29 18:11"),
                            (3, "IS/reykjavik 2026-12-20 08:31 13:25 13:46 15:29 16:59"),
                            (3, "IS/reykjavik 2026-06-21 02:15 13:30 18:21 00:04 01:34"),
                            (1, "MU/port-louis 2026-12-20 04:25 12:45 17:00 18:50 20:15"),
                            (1, "MU/port-louis 2026-06-18 05:35 12:45 16:15 17:41 19:15"),
                            (9, "HR/zagreb 2021-09-10 04:38 12:53 16:25 19:23 20:52"),
                            (1, "AU/melbourne 2026-01-01 04:07 13:24 17:17 20:45 22:32"),
                            (3, "AU/sydney 2026-06-24 05:31 12:01 - 16:55 18:25"),
                            (3, "AU/sydney 2026-12-18 03:55 12:56 - 20:05 21:35"),
                            (1, "FR/paris 2026-11-15 06:22 12:40 14:47 17:13 18:40"),
                            (1, "FR/paris 2026-12-20 07:00 12:53 14:39 16:59 18:26"),
                            (1, "FR/toulouse 2026-12-06 06:47 12:46 14:59 17:23 18:43"),
                            (1, "DK/kbenhavn-copenhagen 2024-03-11 04:31 12:25 15:22 18:12 19:53"),
                            (1, "DK/kbenhavn-copenhagen 2024-04-09 03:57 13:16 16:57 20:10 22:06"),
                            (1, "GF/cayenne 2026-12-20 05:30 12:27 15:50 18:22 19:24"),
                            (1, "MK/skopje 2026-12-21 06:04 11:39 13:48 16:13 17:27"),
                            (1, "MK/skopje 2025-01-09 06:08 11:48 14:03 16:28 17:41"),
                            (5, "BD/dhaka 2026-12-20 05:25 12:45 15:45 17:21 19:00"),
                            (5, "BD/dhaka 2026-11-15 05:05 12:45 15:45 17:17 19:00"),
                            (1, "PS/jerusalem 2026-01-01 05:12 11:42 14:27 16:52 18:13"),
                            (1, "PS/jerusalem 2026-06-30 03:57 12:42 16:22 19:54 21:27"),
                            (1, "BN/bandar-seri-begawan 2026-12-14 04:56 12:16 15:38 18:10 19:25"),
                            (1, "LT/vilnius 2026-12-20 06:23 12:21 13:44 16:00 17:55"),
                            (1, "LT/vilnius 2026-06-21 03:13 13:26 17:54 22:07 23:19"),
                            (1, "PA/ciudad-de-panama-panama-city 2026-12-20 05:12 12:16 16:26 18:04 19:15"),
                            (2, "ZA/cape-town 2026-12-20 03:47 12:44 16:29 19:56 21:34"),
                            (3, "PL/warszawa-warsaw 2026-03-10 04:22 11:46 14:50 17:33 19:05")):
            city, day, *printed = line.split()
            e = E.events(city, day)
            for p, v in zip(("fajr", "dhuhr", "asr", "maghrib", "isha"), printed):
                if v != "-":                        # printed, but not used (D-146: Lakemba's Asr)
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

    def test_no_value_is_left_blank(self):
        """D-163: every city has angles and an Asr school, and what no source states is named in `assumed`."""
        for cid in E._data()[2]:
            r = E.resolve(cid)
            self.assertTrue(E.complete(r["parameters"]), cid)
            self.assertIn(r["parameters"]["asr_school"], ("standard", "hanafi"), cid)
            self.assertEqual(r["basis"] == "convention", "fajr" in r["assumed"], cid)

    def test_places_without_a_source_take_a_named_city(self):
        like = E._data()[1]["like"]
        for iso, s in like.items():
            if iso == "note":
                continue
            self.assertIn(s["city"], E._data()[2], iso)
            self.assertNotEqual(E.resolve(s["city"])["basis"], "convention", iso)
        tel, jer = E.resolve("IL/tel-aviv"), E.resolve("IL/jerusalem")
        self.assertEqual(tel["basis"], "country")
        self.assertEqual(tel["parameters"]["fajr_angle"], jer["parameters"]["fajr_angle"])
        self.assertEqual(tel["parameters"]["offsets_min"], {})

    def test_assumed_maghrib_is_never_before_sunset(self):
        cities = E._data()[2]
        for cid, c in cities.items():
            r = E.resolve(cid)
            if r["basis"] != "convention":
                continue
            for day in ("2027-01-15", "2027-06-21"):
                t = E.start_times(r, day, c["lat"], c["lon"], c["tz"], False)
                self.assertGreaterEqual(t["maghrib"], t["sunset"] - 0.01, cid)

    def test_countries_added_from_local_tables(self):
        """D-164: rows printed by the Georgian administration (2019) and Darul Uloom Trinidad (2026)."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        rows = (("GE/tbilisi", 41.64, 41.64, "2019-05-06", "04:13 05:58 13:15 17:08 20:23 21:58"),   # Adjara, at Batumi
                ("GE/tbilisi", 41.64, 41.64, "2019-06-03", "03:33 05:34 13:16 17:17 20:49 22:39"),
                ("TT/port-of-spain", None, None, "2026-01-01", "05:09 06:24 12:15 16:18 17:58 19:11"),
                ("TT/port-of-spain", None, None, "2026-12-31", "05:08 06:24 12:14 16:17 17:58 19:10"))
        for cid, lat, lon, day, printed in rows:
            c = E._data()[2][cid]
            t = E.start_times(E.resolve(cid), day, lat or c["lat"], lon or c["lon"], c["tz"], False)
            for k, p in zip(("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"), printed.split()):
                self.assertLessEqual(abs(t[k] - mins(p)), 3.5 if (cid, k) == ("GE/tbilisi", "fajr") else 1.5, (cid, day, k))

    def test_west_africa(self):
        """D-167: CODISS's printed start times; the press's clock times for Dhuhr and Asr; Nigeria outside Abuja."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        c = E._data()[2]["CI/abidjan"]
        for day, printed in (("2024-07-07", "04:53 12:21 15:47 18:35 19:45"), ("2024-07-12", "04:54 12:22 15:48 18:35 19:45")):
            t = E.start_times(E.resolve("CI/abidjan"), day, c["lat"], c["lon"], c["tz"], False)
            for k, p in zip(("fajr", "dhuhr", "asr", "maghrib", "isha"), printed.split()):
                self.assertLessEqual(abs(round(t[k]) - mins(p)), 1, (day, k))
        e = E.events("CI/abidjan", "2024-07-07")
        self.assertEqual((e["dhuhr"], e["asr"]), ("13:00", "16:00"))
        self.assertEqual([E.resolve(x)["parameters"]["fajr_angle"] for x in ("NG/abuja", "NG/kano", "NE/niamey")], [19.5, 18, 18])

    def test_british_mosques(self):
        """D-171: midsummer and midwinter days printed by one mosque per city."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        for cid, day, printed in (
                ("GB/glasgow", "2026-06-21", "01:33 04:26 13:25 17:51 22:13 23:03"),
                ("GB/glasgow", "2026-12-21", "06:29 08:40 12:21 13:33 15:52 18:06"),
                ("GB/bristol", "2027-06-21", "01:30 04:53 13:17 18:50 - 22:36"),
                ("GB/bristol", "2027-12-21", "06:29 08:12 12:14 14:18 - 17:48"),
                ("GB/leicester", "2026-06-21", "02:22 04:37 13:09 18:50 - 22:46"),
                ("GB/leicester", "2026-12-21", "06:29 08:11 12:06 14:09 - 17:35"),
                ("GB/leeds", "2027-06-21", "03:15 04:32 13:08 17:36 21:44 23:01"),
                ("GB/leeds", "2027-12-21", "06:10 08:19 12:05 13:33 15:50 18:00"),
                ("GB/birmingham", "2026-06-21", "02:30 04:44 13:14 18:49 21:34 22:34"),
                ("GB/birmingham", "2026-12-21", "06:46 08:16 12:10 14:09 15:55 17:35"),
                ("GB/liverpool", "2026-06-21", "02:31 04:43 13:19 17:41 21:47 23:07"),
                ("GB/liverpool", "2026-12-21", "06:27 08:25 12:15 13:40 15:57 17:17"),
                ("GB/manchester", "2025-07-11", "01:14 04:54 13:15 18:51 21:34 22:30"),
                ("GB/manchester", "2026-12-21", "06:11 08:23 12:07 14:05 15:51 18:03"),
                ("GB/edinburgh", "2026-06-21", "03:12 04:26 13:17 17:47 22:05 23:14"),
                ("GB/edinburgh", "2026-12-21", "06:20 08:42 12:13 13:28 15:42 17:54"),
                ("GB/newcastle-upon-tyne", "2026-06-21", "02:24 04:27 13:09 17:39 21:51 23:13"),
                ("GB/newcastle-upon-tyne", "2026-12-21", "06:46 08:29 12:05 13:27 15:41 17:22")):
            e = E.events(cid, day)
            for k, p in zip(("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"), printed.split()):
                if p != "-":
                    self.assertLessEqual(abs(mins(e[k]) - mins(p)), 5, (cid, day, k))

    def test_russian_regions(self):
        """D-170: midsummer and midwinter days printed by the regional muftiates."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        for cid, day, printed in (
                ("RU/moskva-moscow", "2026-06-21", "01:49 03:40 12:36 17:03 21:23 23:14"),
                ("RU/moskva-moscow", "2026-12-21", "06:36 08:53 12:33 13:45 16:03 17:57"),
                ("RU/nizhny-novgorod", "2026-06-21", "01:25 03:15 12:30 17:30 20:57 22:47"),
                ("RU/nizhny-novgorod", "2026-12-21", "06:58 08:36 12:30 13:49 15:28 17:06"),
                ("RU/rostov-on-don", "2026-06-21", "02:46 04:26 12:25 17:10 20:19 21:59"),
                ("RU/rostov-on-don", "2026-12-21", "06:24 08:04 12:23 14:41 16:34 18:14"),
                ("RU/samara", "2026-06-21", "02:12 04:11 12:48 18:23 21:15 22:45"),
                ("RU/samara", "2026-12-21", "06:41 08:52 12:42 14:36 16:28 18:13"),
                ("RU/krasnoyarsk", "2025-06-21", "02:11 04:01 13:10 18:41 21:38 23:08"),
                ("RU/krasnoyarsk", "2025-12-21", "07:27 09:17 13:10 15:05 16:15 17:45"),
                ("RU/saratov", "2026-06-21", "02:46 04:39 13:05 18:41 21:23 23:03"),
                ("RU/saratov", "2026-12-21", "07:15 09:00 13:01 15:06 16:54 18:34"),
                ("RU/saint-petersburg", "2019-06-21", "01:25 03:37 13:20 20:00 22:25 23:57"),
                ("RU/saint-petersburg", "2023-12-21", "08:01 10:00 13:20 14:34 15:55 17:54")):
            e = E.events(cid, day)
            for k, p in zip(("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"), printed.split()):
                self.assertLessEqual(abs((mins(e[k]) - mins(p) + 720) % 1440 - 720), 6, (cid, day, k))

    def test_ukraine_all_year(self):
        """D-168: printed days of DUMU's Kyiv calendar for 2026."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        for day, printed in (("2026-01-01", "06:09 07:49 12:06 13:53 16:14 17:44"), ("2026-05-11", "03:27 05:07 12:59 17:08 20:42 22:12"),
                             ("2026-06-21", "02:56 04:36 13:04 17:25 21:24 23:04"), ("2026-09-21", "04:54 06:34 12:56 16:16 19:07 20:37")):
            e = E.events("UA/kyiv-kiev", day)
            for k, p in zip(("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"), printed.split()):
                self.assertLessEqual(abs(mins(e[k]) - mins(p)), 3, (day, k))

    def test_mosque_tables_of_canada_and_japan(self):
        """D-166: printed days of the Islamic Centre of Quebec, the Manitoba Islamic Association and Nagoya Mosque."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        rows = (("CA/montreal", "2026-03-07", "04:43 06:22 12:10 15:16 17:53 19:30"),      # last day of winter time: Isha 18
                ("CA/montreal", "2026-03-08", "05:41 07:20 13:10 16:16 18:54 20:14"),      # summer time: Isha 15
                ("CA/montreal", "2026-04-30", "03:45 05:44 12:57 16:49 20:03 21:37"),
                ("CA/winnipeg", "2026-06-21", "03:32 05:20 13:31 17:50 21:44 23:00"),
                ("CA/winnipeg", "2026-12-21", "07:45 09:24 13:28 15:14 17:31 19:10"),      # Manitoba keeps summer time
                *D169,
                ("JP/nagoya", "2026-12-01", "05:13 06:41 11:42 14:22 16:41 18:05"))
        for cid, day, printed in rows:
            c = E._data()[2][cid]
            t = E.start_times(E.resolve(cid), day, c["lat"], c["lon"], c["tz"], False)
            for k, p in zip(("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"), printed.split()):
                self.assertLessEqual(abs(t[k] - mins(p)), 3.5, (cid, day, k))
        self.assertEqual(E.resolve("JP/tokyo-tokyo")["parameters"]["asr_school"], "hanafi")

    def test_european_tables(self):
        """D-165: printed days of the Czech unified table, the mufti of Xanthi, Belgrade and Vaduz."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        rows = (("CZ/praha-prague", "2026-03-01", "05:37 06:44 12:20 15:08 17:46 18:53"),
                ("CZ/praha-prague", "2026-06-11", "03:03 04:49 13:06 17:20 21:13 22:59"),
                ("CZ/praha-prague", "2026-12-11", "06:32 07:48 12:01 13:44 16:04 17:21"),
                ("RS/beograd-belgrade", "2026-02-19", "04:54 06:32 11:52 14:44 17:12 18:45"),
                ("LI/vaduz", "2026-12-22", "06:14 07:59 12:25 14:22 16:42 18:14"))
        for cid, day, printed in rows:
            c = E._data()[2][cid]
            t = E.start_times(E.resolve(cid), day, c["lat"], c["lon"], c["tz"], False)
            for k, p in zip(("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"), printed.split()):
                self.assertLessEqual(abs(t[k] - mins(p)), 2.5, (cid, day, k))

    def test_hyderabad_follows_its_mosque_chart(self):
        """D-164: rows of Safa Baitul Maal's perpetual chart; Ramadan Fajr stays at dawn."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        for day, fajr, maghrib in (("2026-01-01", "05:41", "17:58"), ("2026-05-01", "04:46", "18:42"), ("2026-09-01", "05:01", "18:36")):
            e = E.events("IN/hyderabad", day, False)
            self.assertLessEqual(abs(mins(e["fajr"]) - mins(fajr)), 1, day)
            self.assertLessEqual(abs(mins(e["maghrib"]) - mins(maghrib)), 1, day)
            self.assertEqual(mins(e["fajr"]) - mins(E.events("IN/hyderabad", day, True)["fajr"]), 13)

    def test_burkina_dawn(self):
        """D-164: end of eating in Ramadan; the prayer 15 min later in the rest of the year."""
        r = E.resolve("BF/ouagadougou")
        self.assertEqual(r["assumed"], ["asr_school", "isha"])
        f = lambda ramadan: E.events("BF/ouagadougou", "2025-03-05", ramadan)["fajr"]
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        self.assertEqual(mins(f(False)) - mins(f(True)), 15)

    def test_indonesian_cities_use_their_height(self):
        """D-172: the ministry's printed days for Bandung (about 700 m) and Jakarta (sea level)."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        for cid, day, sunrise, maghrib in PRINTED_ID:
            e = E.events(cid, day)
            self.assertLessEqual(abs(mins(e["sunrise"]) - mins(sunrise)), 1, (cid, day))
            self.assertLessEqual(abs(mins(e["maghrib"]) - mins(maghrib)), 1, (cid, day))
        heights = {c for c in E._data()[2] if E.resolve(c)["parameters"].get("horizon") == "elevation"}
        self.assertEqual(heights, set(E._heights()))

    def test_polar_margins_keep_the_order(self):
        """D-172: a printed margin of some minutes never puts a prayer before the one it follows."""
        mins = lambda s: int(s[:2]) * 60 + int(s[3:])
        for cid, day in (("RU/apatity", "2035-01-07"), ("RU/murmansk", "2034-07-23"), ("RU/vorkuta", "2027-07-15"),
                         ("RU/norilsk", "2027-07-25"), ("RU/talnakh", "2033-01-14")):
            e = E.events(cid, day)
            v = [mins(e[k]) for k in ("dhuhr", "asr", "maghrib", "isha")]
            for a, b in zip(v, v[1:]):
                self.assertLess((b - a) % 1440, 720, (cid, day))


if __name__ == "__main__":
    unittest.main()
