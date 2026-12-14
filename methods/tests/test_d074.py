import unittest
import checks as K

ROW = {"date": "2026-01-01", "fajr": "05:22", "sunrise": "06:41", "dhuhr": "12:06", "asr": "15:46",
       "maghrib": "17:27", "isha": "18:45"}
ORDER = ["fajr", "dhuhr", "asr", "maghrib", "isha", "sunrise"]
TEXT = "01 5-16 5-22 12-06 3-46 5-27 6-45 6-41\n06 5-18 5-24 12-08 3-49 5-30 6-48 6-42"


class DeclaredOrder(unittest.TestCase):
    def test_needs_declared_order(self):
        self.assertFalse(K.row_in_text(ROW, TEXT))

    def test_declared_order_with_dash(self):
        self.assertTrue(K.row_in_text(ROW, TEXT, printed_order=ORDER))

    def test_wrong_values_fail(self):
        bad = dict(ROW, asr="15:47")
        self.assertFalse(K.row_in_text(bad, TEXT, printed_order=ORDER))

    def test_order_must_cover_every_time(self):
        self.assertFalse(K.row_in_text(ROW, TEXT, printed_order=["fajr", "dhuhr", "asr", "maghrib"]))

    def test_other_order_fails(self):
        self.assertFalse(K.row_in_text(ROW, TEXT, printed_order=["sunrise"] + ORDER[:-1]))


if __name__ == "__main__":
    unittest.main()
