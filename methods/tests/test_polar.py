"""The rules for polar days and the user's own settings (D-174)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eurotakvim as T
import events as E
import praycalc as P

MURMANSK = ("RU/murmansk", "2023-11-30")        # the sun is up for an hour and a half
PRINTED_MURMANSK = "06:17 08:01 12:39 15:25 17:12 18:46"      # severpost.ru/docs/story/iwIIOktc7kM.jpg


def times(city, day, **user):
    e = E.events(city, day, user=user)
    return [P.to_minutes(e[k]) for k in P.PRAYERS]


class Polar(unittest.TestCase):
    def near(self, got, printed, within):
        for k, a, b in zip(P.PRAYERS, got, printed.split()):
            self.assertLessEqual(abs((a - P.to_minutes(b) + 720) % 1440 - 720), within, (k, got, printed))

    def test_the_default_is_the_muslim_world_league(self):
        self.assertEqual(E.polar_rules()["default"], "mwl")
        for city in ("RU/murmansk", "TR/istanbul"):
            self.assertEqual(E.resolve(city)["polar"], "mwl")
        day = "2027-06-21"                      # midnight sun: the clock times of latitude 45
        c = E._data()[2]["RU/murmansk"]
        at45 = E.compute(E.resolve("RU/murmansk"), day, 45, c["lon"], c["tz"])
        self.assertEqual(times("RU/murmansk", day), [P.to_minutes(at45[k]) for k in P.PRAYERS])

    def test_tromso_keeps_its_own_table_until_the_user_chooses(self):
        self.assertEqual(E.resolve("NO/troms")["polar"], "source")
        day = "2027-01-01"
        self.assertNotEqual(times("NO/troms", day), times("NO/troms", day, polar="mwl"))

    def test_rules_change_only_the_days_they_name(self):
        for rule in E.polar_rules()["rules"]:
            self.assertEqual(times("TR/istanbul", "2027-06-21"), times("TR/istanbul", "2027-06-21", polar=rule))
        self.assertEqual(times("RU/murmansk", "2027-03-20"), times("RU/murmansk", "2027-03-20", polar="short_days"))

    def test_short_days_matches_the_murmansk_islamic_centre(self):
        """Computed from the TsDUM method, not fitted: the centre's sheet of November 2023, within 4 minutes."""
        self.near(times(*MURMANSK, polar="short_days"), PRINTED_MURMANSK, 4)

    def test_egypt_uses_local_dawn_and_the_intervals_of_mecca(self):
        t = times("RU/murmansk", "2027-02-01", polar="egypt")
        self.assertEqual(t[0], times("RU/murmansk", "2027-02-01")[0])
        self.assertEqual(t[5] - t[4], 90)
        self.assertEqual(times("RU/murmansk", "2027-03-20", polar="egypt"), times("RU/murmansk", "2027-03-20"))

    def test_diyanet_tromso(self):
        """Printed at namazvakitleri.diyanet.gov.tr for Tromsø, read 2026-12-23. The start of dawn differs most in May."""
        for day, printed in (("2026-12-23", "06:29 09:18 11:48 11:48 14:18 16:32"), ("2027-02-07", "05:17 08:50 12:03 12:48 15:07 18:16"),
                             ("2027-08-13", "02:22 03:26 12:54 17:13 22:13 23:11"), ("2027-11-22", "05:39 09:05 11:35 11:37 14:05 16:58")):
            self.near(times("NO/troms", day, polar="diyanet"), printed, 1)

    def test_a_rule_can_be_changed_in_detail(self):
        rule = dict(E.polar_rules()["rules"]["short_days"], min_day_h=1)
        self.assertEqual(times(*MURMANSK, polar=rule), times(*MURMANSK))
        rule = dict(E.polar_rules()["rules"]["mwl"], latitude=48)
        self.assertNotEqual(times("RU/murmansk", "2027-06-21", polar=rule), times("RU/murmansk", "2027-06-21"))
        self.assertRaises(ValueError, times, *MURMANSK, polar="nobody")


class User(unittest.TestCase):
    def test_minutes_move_one_prayer(self):
        a, b = times("EG/al-qahirah-cairo", "2027-05-05"), times("EG/al-qahirah-cairo", "2027-05-05", minutes={"asr": 7})
        self.assertEqual([y - x for x, y in zip(a, b)], [0, 0, 0, 7, 0, 0])

    def test_a_changed_value_always_shows(self):
        """Also where a high-latitude rule, a mosque habit or a whole-day formula would have hidden it."""
        for city in ("GB/london", "TR/istanbul", "DE/berlin", "NO/oslo", "RU/murmansk", "SA/ar-riyad-riyadh"):
            a, b = times(city, "2027-03-01"), times(city, "2027-03-01", parameters={"fajr_angle": 9})
            self.assertGreater(b[0], a[0], city)
            self.assertNotEqual(times(city, "2027-03-01", parameters={"isha_interval_min": 200})[5], a[5], city)
            self.assertNotEqual(times(city, "2027-03-01", parameters={"asr_school": "standard"})[3],
                                times(city, "2027-03-01", parameters={"asr_school": "hanafi"})[3], city)
        before = E.resolve("GB/london")
        times("GB/london", "2027-03-01", parameters={"fajr_angle": 9})
        self.assertEqual(E.resolve("GB/london"), before)        # the city's own method is left alone

    def test_the_other_prayers_stay_as_they_were(self):
        """D-176: Hanafi Asr in Berlin or Volgograd must not move the summer Fajr and Isha."""
        for city in ("DE/berlin", "NO/oslo", "NO/troms", "RU/volgograd", "RU/moskva-moscow", "GB/london", "SA/ar-riyad-riyadh"):
            for day, ramadan in (("2027-02-20", True), ("2027-05-20", False), ("2027-06-21", False), ("2027-12-21", False)):
                t = [E.events(city, day, ramadan, u) for u in (None, {"parameters": {"asr_school": "hanafi"}}, {"parameters": {"fajr_angle": 13}})]
                for k in P.PRAYERS:
                    if k != "asr":
                        self.assertEqual(t[0][k], t[1][k], (city, day, k))
                    if k != "fajr":
                        self.assertEqual(t[0][k], t[2][k], (city, day, k))

    def test_a_fixed_dhuhr_is_not_called_in_the_time_of_asr(self):
        """D-178: Egypt's rule moves St Petersburg's June day so far that Asr begins before the mosques' 13:20."""
        egypt = {"polar": "egypt"}
        self.assertEqual(E.events("RU/saint-petersburg", "2028-06-05")["dhuhr"], "13:20")
        t = E.events("RU/saint-petersburg", "2028-06-05", False, egypt)
        self.assertEqual((t["dhuhr"], t["asr"]), ("09:40", "13:52"))
        self.assertEqual(E.events("RU/saint-petersburg", "2028-03-05", False, egypt)["dhuhr"], "13:20")

    def test_a_real_sunset_next_to_the_polar_days_is_used(self):
        """D-179: a method that takes the sun once a day must not lose the first sunsets after the midnight sun."""
        for city, day, sunrise, maghrib in (("RU/novy-urengoy", "2028-07-01", "00:01", "23:45"), ("RU/murmansk", "2028-07-22", "01:05", "00:29"),
                                            ("RU/murmansk", "2027-01-11", "12:42", "13:21")):
            t = E.events(city, day)
            self.assertEqual((t["sunrise"], t["maghrib"], t["estimated"]), (sunrise, maghrib, False), (city, day))

    def test_paris_keeps_the_printed_isha_without_its_night_rule(self):
        """D-180: the Grand Mosque prints 18:26 on 20 December 2026, 90 minutes after sunset."""
        for user in (None, {"high_latitude": None}):
            self.assertEqual(E.events("FR/paris", "2026-12-20", False, user)["isha"], "18:26")

    def test_a_users_night_rule_keeps_the_citys_minutes(self):
        """D-181: a rule that limits nothing on a long night must not move Taipei's Fajr by its 10 minutes."""
        rule = {"rule": "night_share", "value": 1 / 7, "angle": 18}
        free = {"rule": "night_share", "value": 0.5, "angle": 18}
        self.assertEqual(E.events("TW/taipei", "2027-12-10")["fajr"], "05:17")
        self.assertEqual(E.events("TW/taipei", "2027-12-10", False, {"high_latitude": {"fajr": free}})["fajr"], "05:17")
        self.assertEqual(E.events("TW/taipei", "2027-12-10", False, {"high_latitude": {"fajr": rule}})["fajr"], "05:17")

    def test_a_fixed_adhan_never_leaves_its_prayers_time(self):
        """D-181: clock times of a far-away city, and Dakar's own Asr."""
        self.assertEqual(E.events("SN/dakar", "2027-02-12")["asr"], "16:46")
        r = E.resolve("MU/port-louis")
        t = E.compute(r, "2027-06-21", 41.01, 28.98, "Europe/Istanbul")
        self.assertEqual((t["asr"], t["isha"]), ("18:21", "22:43"))

    def test_every_citys_method_works_at_any_latitude(self):
        """D-182: Montreal's seasons have no gap of their own, which failed far from Montreal."""
        seen = set()
        for c in E._data()[2]:
            r = E.resolve(c)
            key = repr((r["parameters"], r["high_latitude"], r["adhan"]))
            if key in seen or not (r["high_latitude"] or r["parameters"].get("formula")):
                continue
            seen.add(key)
            for lat in (-60, -50, 0, 50, 60, 72):
                for day in ("2027-01-01", "2027-04-25", "2027-06-21", "2027-08-20", "2027-12-10"):
                    t = E.compute(r, day, lat, -73.6, "America/Toronto")
                    self.assertTrue(all(t[k] for k in P.PRAYERS), (c, lat, day))

    def test_diyanets_rule_keeps_the_users_values(self):
        """D-184: Diyanet's rule holds all year from 66 degrees, so it must not swallow what the user changed."""
        def t(day, **user):
            return E.events("NO/troms", day, False, dict(user, polar="diyanet"))
        plain = t("2027-03-20")
        own = t("2027-03-20", parameters={"fajr_angle": 12, "isha_angle": 12, "asr_school": "hanafi"})
        self.assertGreater(own["fajr"], plain["fajr"])
        self.assertLess(own["isha"], plain["isha"])
        self.assertGreater(own["asr"], plain["asr"])
        self.assertEqual([own[k] for k in ("sunrise", "dhuhr", "maghrib")], [plain[k] for k in ("sunrise", "dhuhr", "maghrib")])
        night = t("2027-03-20", high_latitude={"isha": {"rule": "interval", "value": 60, "angle": 17}})
        self.assertEqual([k for k in P.PRAYERS if night[k] != plain[k]], ["isha"])
        for day in ("2027-06-21", "2027-12-21"):            # no sunrise or sunset: the rule decides
            self.assertEqual(t(day), t(day, parameters={"fajr_angle": 12, "asr_school": "hanafi"}))

    def test_unknown_settings_are_refused(self):
        self.assertRaises(ValueError, times, "EG/al-qahirah-cairo", "2027-05-05", minute={"asr": 7})


if __name__ == "__main__":
    unittest.main()
