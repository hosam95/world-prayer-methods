"""Unit tests for the official-timetable (T1) rules in CityData/methods/checks.py."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import T1_MIN_ROWS, T1_TOLERANCE, row_in_text, t1_summary, validate_timetable_answer  # noqa: E402

ROW = {"date": "2026-10-17", "fajr": "05:31", "sunrise": "06:54", "dhuhr": "12:39", "asr": "15:43",
       "maghrib": "18:14", "isha": "19:32"}
CITY_IDS = ["TR/ankara"]


class Schema(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_timetable_answer({"city_id": "TR/ankara", "rows": [ROW]}, CITY_IDS), [])

    def test_null_city_is_allowed(self):
        self.assertEqual(validate_timetable_answer({"city_id": None, "rows": []}, CITY_IDS), [])

    def test_unknown_city(self):
        self.assertTrue(validate_timetable_answer({"city_id": "TR/x", "rows": []}, CITY_IDS))

    def test_bad_time_and_date(self):
        errors = validate_timetable_answer({"city_id": None, "rows": [dict(ROW, asr="3:43 PM", date="17.10.2026")]},
                                           CITY_IDS)
        self.assertTrue(any("asr" in e for e in errors))
        self.assertTrue(any("date" in e for e in errors))

    def test_too_many_rows(self):
        self.assertTrue(validate_timetable_answer({"city_id": None, "rows": [ROW] * 11}, CITY_IDS))


class RowInText(unittest.TestCase):
    def test_diyanet_row(self):
        page = "17 Ekim 2026 Cumartesi|6 Cemaziyelevvel 1448|05:31|06:54|12:39|15:43|18:14|19:32|18 Ekim"
        self.assertTrue(row_in_text(ROW, page))

    def test_order_matters(self):
        self.assertFalse(row_in_text(ROW, "06:54 05:31 12:39 15:43 18:14 19:32"))

    def test_far_apart_fails(self):
        self.assertFalse(row_in_text(ROW, "05:31 06:54 12:39 " + "x" * 200 + " 15:43 18:14 19:32"))

    def test_invented_time_fails(self):
        self.assertFalse(row_in_text(dict(ROW, isha="19:33"), "05:31 06:54 12:39 15:43 18:14 19:32"))

    def test_dots_unpadded_and_12_hour(self):
        self.assertTrue(row_in_text(ROW, "5.31 6.54 12.39 3.43 6.14 7.32"))

    def test_eastern_digits(self):
        self.assertTrue(row_in_text(ROW, "٠٥:٣١ ٠٦:٥٤ ١٢:٣٩ ١٥:٤٣ ١٨:١٤ ١٩:٣٢"))

    def test_no_partial_number_match(self):
        self.assertFalse(row_in_text(ROW, "105:31 06:54 12:39 15:43 18:14 19:32"))


def diffs(value=0, n=T1_MIN_ROWS):
    return {k: [value] * n for k in ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")}


class Summary(unittest.TestCase):
    def test_pass(self):
        s = t1_summary(diffs(1), T1_MIN_ROWS, "standard", "standard")
        self.assertTrue(s["passed"], s["reasons"])
        self.assertEqual(s["suggested_offsets"], {})

    def test_too_few_rows(self):
        self.assertFalse(t1_summary(diffs(0, 3), 3, "standard", "standard")["passed"])

    def test_beyond_tolerance_and_suggested_offset(self):
        d = diffs(0)
        d["sunrise"] = [-14] * T1_MIN_ROWS          # Turkey dry run: +7 written where -7 was meant
        s = t1_summary(d, T1_MIN_ROWS, "standard", "standard")
        self.assertFalse(s["passed"])
        self.assertEqual(s["suggested_offsets"], {"sunrise": -14})

    def test_tolerance_edge(self):
        self.assertTrue(t1_summary(diffs(T1_TOLERANCE), T1_MIN_ROWS, "hanafi", "hanafi")["passed"])
        self.assertFalse(t1_summary(diffs(T1_TOLERANCE + 1), T1_MIN_ROWS, "hanafi", "hanafi")["passed"])

    def test_unstated_asr_school_does_not_pass(self):
        s = t1_summary(diffs(0), T1_MIN_ROWS, None, "standard")
        self.assertFalse(s["passed"])
        self.assertEqual(s["asr_school_fit"], "standard")

    def test_wrong_asr_school_does_not_pass(self):
        self.assertFalse(t1_summary(diffs(0), T1_MIN_ROWS, "hanafi", "standard")["passed"])


if __name__ == "__main__":
    unittest.main()
