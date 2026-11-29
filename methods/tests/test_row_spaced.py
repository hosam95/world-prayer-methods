"""Rows printed with hour and minute in separate columns (DECISIONS.md D-031)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import row_in_text  # noqa: E402

ROW = {"fajr": "05:35", "sunrise": "07:11", "dhuhr": "11:57", "asr": "14:16", "maghrib": "16:43", "isha": "18:07"}


class Spaced(unittest.TestCase):
    def test_columns_on_one_line_match(self):
        self.assertTrue(row_in_text(ROW, "17 Su 28 5  35  7  11  11  57  14  16  16  43  18  07  12"))

    def test_colon_form_still_matches(self):
        self.assertTrue(row_in_text(ROW, "17.01. 05:35 07:11 11:57 14:16 16:43 18:07"))

    def test_times_with_text_between_do_not_match(self):
        self.assertFalse(row_in_text(ROW, "5  35 Ut 7  11 Sr 11  57 Ce 14  16 Pe 16  43 Su 18  07"))

    def test_minutes_only_row_does_not_match(self):
        self.assertFalse(row_in_text(ROW, "13 Ut 24   36   13   56   12   37   03   40"))


if __name__ == "__main__":
    unittest.main()
