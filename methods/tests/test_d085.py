import unittest
import checks as K

ROW = {"date": "2025-03-21", "fajr": "04:43", "sunrise": "06:07", "dhuhr": "12:11", "maghrib": "18:34"}
TEXT = "1 Farvardin 4:436:0712:1118:1518:3423:22\n2 Farvardin 4:416:0512:1118:1618:3523:21"


class JoinedTimes(unittest.TestCase):
    def test_needs_declaration(self):
        self.assertFalse(K.row_in_text(ROW, TEXT))

    def test_joined_row_matches(self):
        row = dict(ROW)
        self.assertTrue(K.row_in_text(row, "1 Farvardin 4:436:0712:1118:34", joined=True))

    def test_printed_only_column_in_declared_order(self):
        row = dict(ROW, sunset_printed="18:15", midnight_printed="23:22")
        order = ["fajr", "sunrise", "dhuhr", "sunset_printed", "maghrib", "midnight_printed"]
        self.assertFalse(K.row_in_text(row, TEXT, joined=True))
        self.assertTrue(K.row_in_text(row, TEXT, printed_order=order, joined=True))
        self.assertFalse(K.row_in_text(dict(row, sunset_printed="18:16"), TEXT, printed_order=order, joined=True))

    def test_wrong_value_fails(self):
        self.assertFalse(K.row_in_text(dict(ROW, dhuhr="12:12"), "4:436:0712:1118:34", joined=True))

    def test_needs_four_times(self):
        row = {"date": "2025-03-21", "fajr": "04:43", "sunrise": "06:07", "dhuhr": "12:11"}
        self.assertFalse(K.row_in_text(row, "4:436:0712:11", joined=True))

    def test_not_inside_longer_number(self):
        self.assertFalse(K.row_in_text(ROW, "14:436:0712:1118:34", joined=True))


if __name__ == "__main__":
    unittest.main()
