"""D-060: right-to-left text rows."""
import unittest
import checks as K

ROW = {"fajr": "04:13", "sunrise": "05:29", "dhuhr": "11:28", "asr": "14:52", "maghrib": "17:27", "isha": "18:57"}


class RtlRows(unittest.TestCase):
    def test_forward(self):
        self.assertTrue(K.row_in_text(ROW, "04:13 05:29 11:28 14:52 17:27 18:57"))

    def test_reverse_order(self):
        self.assertTrue(K.row_in_text(ROW, "0:38 18:43 18:57 17:27 14:52 11:28 05:29 04:13 1442"))

    def test_scrambled_order_fails(self):
        self.assertFalse(K.row_in_text(ROW, "18:57 14:52 17:27 11:28 05:29 04:13"))

    def test_reverse_needs_four_times(self):
        self.assertFalse(K.row_in_text({"fajr": "04:13", "dhuhr": "11:28"}, "11:28 04:13"))


if __name__ == "__main__":
    unittest.main()
