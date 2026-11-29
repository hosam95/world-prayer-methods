"""Tests for the rules added after the phase F review (DECISIONS.md D-007 to D-010)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import covers_city, fill_parameters, quote_in_text, unsupported_parameters  # noqa: E402

OK = {"status": "verified", "secondary_forced": False}
REJ = {"status": "rejected", "secondary_forced": False}


def claim(supports, url="https://a.gov/x", source_type="primary"):
    return {"supports": supports, "source_url": url, "source_type": source_type}


class QuoteLoose(unittest.TestCase):
    def test_citation_markers_in_page_ignored(self):
        self.assertTrue(quote_in_text("Both communities are present on the island",
                                      "Both communities[4][7] are present on the island"))

    def test_spaces_inside_brackets_ignored(self):
        self.assertTrue(quote_in_text("the Green Mosque (Turkish: Yesil Camii)",
                                      "the Green Mosque ( Turkish : Yesil Camii )"))

    def test_joined_words_match_long_quote(self):
        self.assertTrue(quote_in_text("Salah Tider Valg en by København Odense",
                                      "SalahTider Valgenby København Odense"))

    def test_joined_words_need_a_long_quote(self):
        self.assertFalse(quote_in_text("fajr 18 isha 17", "fajr18isha17"))

    def test_different_text_still_rejected(self):
        self.assertFalse(quote_in_text("Fajr is at 18 degrees below the horizon",
                                       "Fajr is at 19 degrees below the horizon"))


class Digits(unittest.TestCase):
    def test_bengali_and_devanagari_digits(self):
        self.assertTrue(quote_in_text("৩ মিনিট", "3 মিনিট"))
        self.assertTrue(quote_in_text("१८ डिग्री", "18 डिग्री"))


class FillParameters(unittest.TestCase):
    def test_fills_null_from_verified_primary(self):
        p, filled = fill_parameters({"fajr_angle": None}, [(claim({"fajr_angle": 15}), OK)])
        self.assertEqual(p["fajr_angle"], 15)
        self.assertEqual(filled, {"fajr_angle": ["https://a.gov/x"]})

    def test_never_overwrites_a_stated_value(self):
        p, filled = fill_parameters({"fajr_angle": 18}, [(claim({"fajr_angle": 15}), OK)])
        self.assertEqual(p["fajr_angle"], 18)
        self.assertEqual(filled, {})

    def test_ignores_rejected_and_secondary(self):
        p, filled = fill_parameters({}, [(claim({"fajr_angle": 15}), REJ),
                                         (claim({"isha_angle": 15}, source_type="secondary"), OK)])
        self.assertEqual(filled, {})

    def test_disagreeing_claims_fill_nothing(self):
        p, filled = fill_parameters({}, [(claim({"fajr_angle": 15}), OK), (claim({"fajr_angle": 18}), OK)])
        self.assertNotIn("fajr_angle", filled)

    def test_fills_asr_school(self):
        p, _ = fill_parameters({}, [(claim({"asr_school": "hanafi"}), OK)])
        self.assertEqual(p["asr_school"], "hanafi")


class Unsupported(unittest.TestCase):
    def test_value_without_verified_claim_is_listed(self):
        self.assertEqual(unsupported_parameters({"fajr_angle": 19.5, "isha_angle": 17.5},
                                                [(claim({"isha_angle": 17.5}), OK), (claim({"fajr_angle": 19.5}), REJ)]),
                         ["fajr_angle"])


class Covers(unittest.TestCase):
    def test_scope(self):
        self.assertTrue(covers_city({"scope": "national"}, "AU/sydney"))
        self.assertTrue(covers_city({"scope": "community", "cities": ["AU/sydney"]}, "AU/sydney"))
        self.assertFalse(covers_city({"scope": "community", "cities": []}, "AU/canberra"))


if __name__ == "__main__":
    unittest.main()
