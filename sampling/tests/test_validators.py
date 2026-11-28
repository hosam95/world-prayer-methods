"""Unit tests for CityData/sampling/validators.py (no network, no third-party packages)."""
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validators import (  # noqa: E402
    LAT_ADJ_ENUM,
    ValidationError,
    aladhan_date,
    build_records,
    expected_days,
    is_degenerate,
    normalise_calendar,
    parse_time,
    utc_offset_at_noon,
)

YEAR = 2026
TZ = "Europe/London"
CITY = {"city": "Testville", "country": "Testland"}
TIMINGS = {
    "Fajr": "05:12 (BST)",
    "Sunrise": "06:45 (BST)",
    "Dhuhr": "12:03 (BST)",
    "Asr": "14:51 (BST)",
    "Maghrib": "17:58 (BST)",
    "Isha": "19:32 (BST)",
}


def make_entry(d, *, method_id=3, school="STANDARD", tz=TZ, lat_adj="ANGLE_BASED",
               hijri_day=12, hijri_month=7, timings=None, gregorian=None,
               omit_lat_adj=False):
    """Build a synthetic AlAdhan calendar entry for one day."""
    t = dict(TIMINGS)
    if timings:
        t.update(timings)
    from datetime import datetime
    from zoneinfo import ZoneInfo
    abbr = datetime(d.year, d.month, d.day, 12, tzinfo=ZoneInfo(tz)).tzname()
    t = {k: v.replace("(BST)", f"({abbr})") for k, v in t.items()}   # realistic abbreviation for the date
    meta = {"method": {"id": method_id}, "school": school, "timezone": tz}
    if not omit_lat_adj:
        meta["latitudeAdjustmentMethod"] = lat_adj
    return {
        "timings": t,
        "date": {
            "gregorian": {"date": gregorian if gregorian is not None else aladhan_date(d)},
            "hijri": {"day": str(hijri_day), "month": {"number": str(hijri_month)}},
        },
        "meta": meta,
    }


def make_entries(year=YEAR, **kw):
    return [make_entry(d, **kw) for d in expected_days(year)]


class ParseTimeTests(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_time("05:12"), "05:12")
        self.assertEqual(parse_time("00:00"), "00:00")
        self.assertEqual(parse_time("23:59"), "23:59")

    def test_with_timezone_suffix(self):
        self.assertEqual(parse_time("05:12 (BST)"), "05:12")
        self.assertEqual(parse_time("19:32 (GMT+05)"), "19:32")

    def test_strips_surrounding_whitespace(self):
        self.assertEqual(parse_time("  05:12  "), "05:12")

    def test_bad_inputs_raise(self):
        for bad in ["5:12", "05:123", "05-12", "abcd", "", "05:12 extra", "05", "05:12:00"]:
            with self.assertRaises(ValidationError, msg=f"should reject {bad!r}"):
                parse_time(bad)

    def test_out_of_range_values_raise(self):
        for bad in ["24:00", "12:60", "99:00", "00:61"]:
            with self.assertRaises(ValidationError, msg=f"should reject {bad!r}"):
                parse_time(bad)


class NormaliseCalendarTests(unittest.TestCase):
    def test_list_payload_returned_as_is(self):
        a, b = object(), object()
        self.assertEqual(normalise_calendar({"data": [a, b]}), [a, b])

    def test_annual_dict_ordered_by_month_number(self):
        m1, m3, m10 = [["jan"], ["mar"], ["oct"]]
        # Lexicographic order would be "1", "10", "3"; numeric must be "1", "3", "10".
        payload = {"data": {"10": m10, "1": m1, "3": m3}}
        self.assertEqual(normalise_calendar(payload), ["jan", "mar", "oct"])

    def test_missing_data_raises(self):
        with self.assertRaises(ValidationError):
            normalise_calendar({})
        with self.assertRaises(ValidationError):
            normalise_calendar({"data": "nope"})
        with self.assertRaises(ValidationError):
            normalise_calendar({"data": None})


class BuildRecordsHappyPathTests(unittest.TestCase):
    def test_returns_365_records_with_expected_fields(self):
        entries = make_entries()  # method 3, STANDARD, ANGLE_BASED
        records = build_records(CITY, entries, YEAR, 3, "Standard", TZ, 51.5074, -0.1278, "unit-test")
        self.assertEqual(len(records), 365)

        r0 = records[0]
        self.assertEqual(r0["city"], "Testville")
        self.assertEqual(r0["country"], "Testland")
        self.assertEqual(r0["lat"], 51.5074)
        self.assertEqual(r0["lon"], -0.1278)
        self.assertEqual(r0["tz"], TZ)
        self.assertEqual(r0["date"], "2026-01-01")
        self.assertEqual(r0["method"], "MuslimWorldLeague")  # METHOD_ENUM[3]
        self.assertEqual(r0["method_id"], 3)
        self.assertEqual(r0["asr_school"], "Standard")
        self.assertEqual(r0["hijri_day"], 12)
        self.assertEqual(r0["hijri_month_number"], 7)
        self.assertEqual(r0["utc_offset"], 0.0)
        self.assertEqual(r0["fajr"], "05:12")
        self.assertEqual(r0["sunrise"], "06:45")
        self.assertEqual(r0["dhuhr"], "12:03")
        self.assertEqual(r0["asr"], "14:51")
        self.assertEqual(r0["maghrib"], "17:58")
        self.assertEqual(r0["isha"], "19:32")
        self.assertFalse(r0["ramadan"])
        self.assertEqual(r0["high_lat_rule"], "AngleBased")
        self.assertEqual(r0["quality"], "ok")
        self.assertEqual(r0["source"], "unit-test")

        self.assertEqual(records[-1]["date"], "2026-12-31")
        # Summer day carries the BST offset.
        self.assertEqual(records[195]["utc_offset"], 1.0)

    def test_unknown_method_id_falls_back_to_aladhan_id(self):
        entries = make_entries(method_id=13)
        records = build_records(CITY, entries, YEAR, 13, "Standard", TZ, 51.5, -0.12, "unit-test")
        self.assertEqual(records[0]["method"], "AlAdhan:13")
        self.assertEqual(records[0]["method_id"], 13)

    def test_ramadan_only_for_method_4_and_hijri_month_9(self):
        # Method 4 but no day in hijri month 9 -> no ramadan at all.
        records = build_records(CITY, make_entries(method_id=4, hijri_month=7),
                                YEAR, 4, "Standard", TZ, 51.5, -0.12, "unit-test")
        self.assertFalse(any(r["ramadan"] for r in records))

        # Method 3 in hijri month 9 -> still no ramadan.
        records = build_records(CITY, make_entries(method_id=3, hijri_month=9),
                                YEAR, 3, "Standard", TZ, 51.5, -0.12, "unit-test")
        self.assertFalse(any(r["ramadan"] for r in records))

        # Method 4 with exactly one day in hijri month 9 -> only that day is ramadan.
        entries = make_entries(method_id=4, hijri_month=7)
        entries[99]["date"]["hijri"]["month"]["number"] = "9"
        records = build_records(CITY, entries, YEAR, 4, "Standard", TZ, 51.5, -0.12, "unit-test")
        ramadan_days = [r for r in records if r["ramadan"]]
        self.assertEqual(len(ramadan_days), 1)
        self.assertEqual(ramadan_days[0]["date"], "2026-04-10")

    def test_high_lat_rule_mapping(self):
        for api, enum in LAT_ADJ_ENUM.items():
            records = build_records(CITY, make_entries(lat_adj=api),
                                    YEAR, 3, "Standard", TZ, 51.5, -0.12, "unit-test")
            self.assertTrue(all(r["high_lat_rule"] == enum for r in records), f"lat adj {api}")
        # Missing key defaults to AngleBased.
        records = build_records(CITY, make_entries(omit_lat_adj=True),
                                YEAR, 3, "Standard", TZ, 51.5, -0.12, "unit-test")
        self.assertTrue(all(r["high_lat_rule"] == "AngleBased" for r in records))

    def test_degenerate_times_flagged_in_quality(self):
        entries = make_entries()
        entries[0]["timings"]["Sunrise"] = "05:12 (BST)"  # collapsed: Fajr == Sunrise
        records = build_records(CITY, entries, YEAR, 3, "Standard", TZ, 51.5, -0.12, "unit-test")
        self.assertEqual(records[0]["quality"], "degenerate")
        self.assertTrue(all(r["quality"] == "ok" for r in records[1:]))


class BuildRecordsRejectionTests(unittest.TestCase):
    def assert_rejected(self, entries, method_id=3, school="Standard", tz=TZ):
        with self.assertRaises(ValidationError):
            build_records(CITY, entries, YEAR, method_id, school, tz, 51.5, -0.12, "unit-test")

    def test_wrong_entry_count(self):
        self.assert_rejected(make_entries()[:-1])  # 364 entries
        self.assert_rejected(make_entries() + [make_entry(date(YEAR, 1, 1))])  # 366

    def test_shifted_dates(self):
        # Every date shifted one day late (entry 0 says 02-01-2026).
        entries = make_entries()
        days = expected_days(YEAR)
        for e, d in zip(entries, days):
            e["date"]["gregorian"]["date"] = aladhan_date(d + timedelta(days=1))
        self.assert_rejected(entries)

    def test_mismatched_single_date(self):
        entries = make_entries()
        entries[50]["date"]["gregorian"]["date"] = "99-99-9999"
        self.assert_rejected(entries)

    def test_wrong_method_id(self):
        self.assert_rejected(make_entries(method_id=4), method_id=3)

    def test_wrong_school(self):
        # Requested Hanafi (expects HANAFI echo) but entries say STANDARD.
        self.assert_rejected(make_entries(school="STANDARD"), school="Hanafi")
        # Requested standard (expects STANDARD echo) but entries say HANAFI.
        self.assert_rejected(make_entries(school="HANAFI"), school="Standard")

    def test_wrong_timezone(self):
        self.assert_rejected(make_entries(tz="Asia/Kolkata"))

    def test_malformed_time(self):
        for bad_time in ["5:12", "24:00", "12:60", "garbage"]:
            entries = make_entries()
            entries[0]["timings"]["Fajr"] = bad_time
            self.assert_rejected(entries, )

    def test_missing_time(self):
        entries = make_entries()
        del entries[0]["timings"]["Isha"]
        with self.assertRaises((ValidationError, KeyError)):
            build_records(CITY, entries, YEAR, 3, "Standard", TZ, 51.5, -0.12, "unit-test")


class IsDegenerateTests(unittest.TestCase):
    def test_normal_times_not_degenerate(self):
        self.assertFalse(is_degenerate({
            "fajr": "05:12", "sunrise": "06:45", "dhuhr": "12:03",
            "asr": "14:51", "maghrib": "17:58", "isha": "19:32"}))

    def test_collapsed_pairs_flagged(self):
        normal = {"fajr": "05:12", "sunrise": "06:45", "dhuhr": "12:03",
                  "asr": "14:51", "maghrib": "17:58", "isha": "19:32"}
        t = dict(normal); t["sunrise"] = t["fajr"]
        self.assertTrue(is_degenerate(t))
        t = dict(normal); t["isha"] = t["maghrib"]
        self.assertTrue(is_degenerate(t))
        t = dict(normal); t["maghrib"] = t["sunrise"]
        self.assertTrue(is_degenerate(t))


class UtcOffsetAtNoonTests(unittest.TestCase):
    def test_europe_london_winter(self):
        self.assertEqual(utc_offset_at_noon("Europe/London", date(2026, 1, 15)), 0.0)

    def test_europe_london_summer(self):
        self.assertEqual(utc_offset_at_noon("Europe/London", date(2026, 7, 15)), 1.0)

    def test_asia_kolkata(self):
        self.assertEqual(utc_offset_at_noon("Asia/Kolkata", date(2026, 3, 10)), 5.5)


if __name__ == "__main__":
    unittest.main()


from validators import flag_school_consistency  # noqa: E402


class ReviewFixTests(unittest.TestCase):
    def test_near_degenerate_cases_flagged(self):
        base = {"fajr": "05:00", "sunrise": "06:30", "dhuhr": "12:00", "asr": "15:00", "maghrib": "17:30", "isha": "19:00"}
        self.assertFalse(is_degenerate(base))
        self.assertTrue(is_degenerate(dict(base, asr="12:00")))                 # Asr == Dhuhr
        self.assertTrue(is_degenerate(dict(base, asr="17:31")))                 # Asr after Maghrib
        self.assertTrue(is_degenerate(dict(base, sunrise="11:49", dhuhr="11:50", asr="11:50", maghrib="11:50")))
        self.assertTrue(is_degenerate(dict(base, sunrise="11:00", maghrib="11:30", asr="11:20")))   # daylight < 60 min

    def test_midnight_wrapped_maghrib_not_flagged_as_asr_after_maghrib(self):
        t = {"fajr": "02:00", "sunrise": "03:30", "dhuhr": "13:00", "asr": "17:00", "maghrib": "00:20", "isha": "01:30"}
        self.assertFalse(is_degenerate(t))

    def test_school_consistency(self):
        std = {"date": "2026-01-01", "asr_school": "Standard", "asr": "15:00", "maghrib": "17:30", "quality": "ok"}
        han = {"date": "2026-01-01", "asr_school": "Hanafi", "asr": "14:59", "maghrib": "17:30", "quality": "ok"}
        flag_school_consistency([std, han])
        self.assertEqual((std["quality"], han["quality"]), ("degenerate", "degenerate"))

    def test_offset_from_suffix_winnipeg_style(self):
        from validators import offset_from_suffix
        self.assertEqual(offset_from_suffix("Europe/London", 2026, "BST"), 1.0)
        self.assertEqual(offset_from_suffix("Europe/London", 2026, "GMT"), 0.0)
        self.assertIsNone(offset_from_suffix("Europe/London", 2026, "XYZ"))

    def test_abbreviation_overrides_tzdata_offset(self):
        entries = make_entries()
        for e in entries[-3:]:          # pretend AlAdhan still prints BST in late December
            e["timings"] = {k: v.replace("(GMT)", "(BST)") for k, v in e["timings"].items()}
        recs = build_records({"city": "X", "country": "Y"}, entries, YEAR, 3, "Standard", TZ, 51.5, 0.0, "s")
        self.assertEqual(recs[-1]["utc_offset"], 1.0)
        self.assertIn("tz_note", recs[-1])

