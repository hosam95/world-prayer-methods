"""Unit tests for run carry-over and side findings in CityData/methods/checks.py (no network)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import MAX_FINDINGS, carry_claims, check_findings  # noqa: E402


def claim(url, quote="imsak 18 derece"):
    return {"authority_id": "a1", "source_url": url, "quote": quote}


def part(claims, earlier=(), errors=()):
    return {"qwen": {"claims": list(claims)}, "earlier_claims": list(earlier), "schema_errors": list(errors)}


class CarryClaims(unittest.TestCase):
    def test_first_run_has_nothing_to_carry(self):
        self.assertEqual(carry_claims(None, {"claims": [claim("https://a.org")]}), [])

    def test_claims_missing_from_new_run_are_kept(self):
        """Turkey dry run: a primary press release found in run 1 was missed in run 2."""
        old = part([claim("https://diyanet.gov.tr/press"), claim("https://a.org")])
        kept = carry_claims(old, {"claims": [claim("https://a.org")]})
        self.assertEqual([c["source_url"] for c in kept], ["https://diyanet.gov.tr/press"])

    def test_same_quote_with_different_spacing_is_one_claim(self):
        old = part([claim("https://a.org", "imsak  18 derece")])
        self.assertEqual(carry_claims(old, {"claims": [claim("https://a.org", "imsak 18 derece")]}), [])

    def test_claims_accumulate_over_runs(self):
        old = part([claim("https://b.org")], earlier=[claim("https://a.org")])
        kept = carry_claims(old, {"claims": []})
        self.assertEqual(sorted(c["source_url"] for c in kept), ["https://a.org", "https://b.org"])

    def test_invalid_old_answer_is_not_carried(self):
        old = part([claim("https://b.org")], earlier=[claim("https://a.org")], errors=["bad"])
        self.assertEqual([c["source_url"] for c in carry_claims(old, {"claims": []})], ["https://a.org"])


def finding(**kw):
    f = {"category": "high_latitude_ruling", "country": "NO", "source_url": "https://e-cfr.org/x",
         "quote": "verbatim", "quote_language": "en", "why": "polar rule"}
    f.update(kw)
    return f


class Findings(unittest.TestCase):
    def test_none_and_empty(self):
        self.assertEqual(check_findings(None), ([], []))
        self.assertEqual(check_findings([]), ([], []))

    def test_valid(self):
        valid, errors = check_findings([finding()])
        self.assertEqual((len(valid), errors), (1, []))

    def test_invalid_ones_are_dropped_not_fatal(self):
        valid, errors = check_findings([finding(), finding(category="gossip"), finding(source_url="x")])
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(errors), 2)

    def test_cap(self):
        valid, errors = check_findings([finding()] * (MAX_FINDINGS + 2))
        self.assertEqual(len(valid), MAX_FINDINGS)
        self.assertTrue(any("only the first" in e for e in errors))

    def test_country_code(self):
        self.assertEqual(len(check_findings([finding(country="Norway")])[0]), 0)
        self.assertEqual(len(check_findings([finding(country=None)])[0]), 1)

    def test_not_a_list(self):
        self.assertEqual(check_findings("x")[0], [])


class Normalize(unittest.TestCase):
    """Grouped-check trial: Qwen wrote offsets flat ("sunrise_offset_min": -7) in 11 of 27 city answers."""

    def test_flat_offsets_in_supports(self):
        from checks import normalize_answer
        d = {"cities": [{"claims": [{"supports": {"sunrise_offset_min": -7, "maghrib_offset_min": 7}}]}]}
        normalize_answer(d)
        self.assertEqual(d["cities"][0]["claims"][0]["supports"], {"offsets_min": {"sunrise": -7, "maghrib": 7}})

    def test_flat_offsets_in_parameters_keep_existing(self):
        from checks import normalize_answer
        d = {"parameters": {"fajr_angle": 18, "offsets_min": {"dhuhr": 5}, "asr_offset": 4, "dhuhr_offset_min": 9}}
        normalize_answer(d)
        self.assertEqual(d["parameters"], {"fajr_angle": 18, "offsets_min": {"dhuhr": 5, "asr": 4}})

    def test_valid_answers_untouched(self):
        from checks import normalize_answer
        d = {"supports": {"fajr_angle": 18}, "parameters": {"offsets_min": {"fajr": 0}}}
        self.assertEqual(normalize_answer(dict(d)), d)


if __name__ == "__main__":
    unittest.main()
