"""Unit tests for the text and domain helpers in CityData/methods/checks.py (no network, no third-party packages)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import (  # noqa: E402
    is_secondary_domain,
    looks_governmental,
    numbers_in,
    quote_in_text,
    registrable_domain,
)


class QuoteInTextTests(unittest.TestCase):
    def test_ignores_arabic_harakat_and_tatweel(self):
        # The page spells فجر with fatha, sukun and tatweel; the quote is plain.
        self.assertTrue(quote_in_text("الفجر", "الفَجْـر"))

    def test_arabic_indic_digits(self):
        # Eastern Arabic-Indic digits in the quote match ASCII digits in the page.
        self.assertTrue(quote_in_text("١٨ درجة", "18 درجة"))

    def test_curly_quotes_match_straight_quotes(self):
        self.assertTrue(quote_in_text('the word “fajr” is here', 'the word "fajr" is here'))

    def test_extra_whitespace_in_page_ignored(self):
        self.assertTrue(quote_in_text("fajr is at 18", "fajr   is\nat\n18"))

    def test_sentence_fragments_order_matters(self):
        quote = "Fajr is at eighteen degrees below the horizon. Isha is at seventeen degrees below it"
        s1, s2 = quote.split(". ")
        in_order = f"intro text here. {s1} other unrelated sentences in between. {s2} tail."
        reversed_order = f"intro text here. {s2} other unrelated sentences in between. {s1} tail."
        self.assertTrue(quote_in_text(quote, in_order))
        self.assertFalse(quote_in_text(quote, reversed_order))

    def test_empty_quote_is_false(self):
        self.assertFalse(quote_in_text("", "anything at all"))


class NumbersInTests(unittest.TestCase):
    def test_comma_and_dot_decimals_and_eastern_digits(self):
        self.assertEqual(numbers_in("18,5 and 18.5"), [18.5, 18.5])
        self.assertEqual(numbers_in("۱۸"), [18.0])


class RegistrableDomainTests(unittest.TestCase):
    def test_eTLD_plus_one(self):
        self.assertEqual(registrable_domain("https://www.diyanet.gov.tr/x"), "diyanet.gov.tr")
        self.assertEqual(registrable_domain("https://news.bbc.co.uk/"), "bbc.co.uk")
        self.assertEqual(registrable_domain("https://a.b.example.org/p"), "example.org")


class IsSecondaryDomainTests(unittest.TestCase):
    def test_known_and_unknown_domains(self):
        self.assertTrue(is_secondary_domain("https://api.aladhan.com/v1"))
        self.assertTrue(is_secondary_domain("https://en.wikipedia.org/wiki/X"))
        self.assertFalse(is_secondary_domain("https://namazvakitleri.diyanet.gov.tr/"))


class LooksGovernmentalTests(unittest.TestCase):
    def test_gov_and_non_gov_hosts(self):
        self.assertTrue(looks_governmental("https://www.e-solat.gov.my/"))
        self.assertFalse(looks_governmental("https://example.com/"))


if __name__ == "__main__":
    unittest.main()
