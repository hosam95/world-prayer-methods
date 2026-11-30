"""Unit tests for the judgment rules in CityData/methods/checks.py (no network, no third-party packages)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import (  # noqa: E402
    HIGH_LATITUDE,
    MIN_READABLE_CHARS,
    authority_tier,
    city_flags,
    effective_source_type,
    merge_country,
    overall_judgment,
    param_conflicts,
    verify_claim,
)

AUTH = {"id": "a1", "parameters": {"fajr_angle": 18, "isha_angle": 17}}


def claim(url="https://diyanet.gov.tr/a", source_type="primary", quote="imsak 18 derece", supports=None):
    return {"authority_id": "a1", "about": "parameters", "source_url": url, "source_type": source_type,
            "publisher": "p", "quote": quote, "quote_language": "tr",
            "supports": {"fajr_angle": 18} if supports is None else supports}


def page(text):
    return {"ok": True, "text": text + " filler" * 100, "error": None}


def verified(c):
    return c, verify_claim(c, page(c["quote"]))


def rejected(c):
    return c, verify_claim(c, page("something else entirely"))


class VerifyClaim(unittest.TestCase):
    def test_pending_without_page(self):
        self.assertEqual(verify_claim(claim(), None)["status"], "pending")

    def test_unreadable_when_fetch_failed(self):
        v = verify_claim(claim(), {"ok": False, "text": "", "error": "HTTP 403"})
        self.assertEqual(v["status"], "unreadable")
        self.assertIn("HTTP 403", v["reasons"])

    def test_unreadable_when_text_too_short(self):
        self.assertLess(10, MIN_READABLE_CHARS)
        self.assertEqual(verify_claim(claim(), {"ok": True, "text": "imsak 18 d", "error": None})["status"],
                         "unreadable")

    def test_rejected_when_quote_missing(self):
        self.assertEqual(rejected(claim())[1]["status"], "rejected")

    def test_rejected_when_supported_number_not_in_quote(self):
        c = claim(supports={"fajr_angle": 19})
        v = verify_claim(c, page(c["quote"]))
        self.assertEqual(v["status"], "rejected")
        self.assertEqual(v["numbers_missing"], ["fajr_angle"])

    def test_verified(self):
        self.assertEqual(verified(claim())[1]["status"], "verified")

    def test_text_supports_are_not_number_checked(self):
        c = claim(supports={"asr_school": "hanafi"})
        self.assertEqual(verified(c)[1]["status"], "verified")

    def test_quote_in_page_source_only(self):
        """Kazakhstan deep check: QMDb's method settings sit in an inline script of its own settings page."""
        c = claim(quote="highLatRule: 'AngleBased'", supports={})
        p = dict(page("visible text only"), raw="<script>var s = {highLatRule: 'AngleBased'};</script>")
        v = verify_claim(c, p)
        self.assertEqual(v["status"], "verified")
        self.assertTrue(any("page source" in r for r in v["reasons"]))
        self.assertEqual(verify_claim(c, page("visible text only"))["status"], "rejected")

    def test_primary_on_secondary_domain_is_downgraded(self):
        c, v = verified(claim(url="https://aladhan.com/x"))
        self.assertTrue(v["secondary_forced"])
        self.assertEqual(effective_source_type(c, v), "secondary")

    def test_primary_on_own_domain_stays_primary(self):
        c, v = verified(claim())
        self.assertFalse(v["secondary_forced"])
        self.assertEqual(effective_source_type(c, v), "primary")


class QuoteEdges(unittest.TestCase):
    """Cases found in the Morocco dry run (habous.gov.ma)."""

    def test_trailing_full_stop_ignored(self):
        from checks import quote_in_text
        self.assertTrue(quote_in_text("وفق المذهب المالكي والعقد الاشعري.", "وفق المذهب المالكي والعقد الاشعري وزارة"))

    def test_ellipsis_marks_omission(self):
        from checks import quote_in_text
        page = "The ministry publishes the official times for all regions of the kingdom every year."
        self.assertTrue(quote_in_text("The ministry publishes the official times ... every year", page))
        self.assertFalse(quote_in_text("every year ... The ministry publishes the official times", page))


BOTH = {"quote": "imsak 18 derece, yatsi 17 derece", "supports": {"fajr_angle": 18, "isha_angle": 17}}


class Tiers(unittest.TestCase):
    def test_t2_primary_plus_other_domain(self):
        claims = [verified(claim(**BOTH)), verified(claim(url="https://other.org/b", source_type="secondary", **BOTH))]
        self.assertEqual(authority_tier(AUTH, claims)[0], "T2")

    def test_t3_when_isha_lacks_primary(self):
        claims = [verified(claim()),
                  verified(claim(url="https://other.org/b", source_type="secondary", **BOTH))]
        tier, reasons = authority_tier(AUTH, claims)
        self.assertEqual(tier, "T3")
        self.assertTrue(any("isha_angle" in r for r in reasons))

    def test_t3_offsets_only_primary(self):
        """Turkey dry run: primary claims stated only the offsets, the angles came from secondary sites."""
        offsets = claim(quote="7 dakika temkin", supports={"offsets_min": {"sunrise": -7, "maghrib": 7}})
        claims = [verified(offsets),
                  verified(claim(url="https://one.org/a", source_type="secondary", **BOTH)),
                  verified(claim(url="https://other.org/b", source_type="secondary", **BOTH))]
        self.assertEqual(authority_tier(AUTH, claims)[0], "T3")

    def test_t3_secondary_only(self):
        claims = [verified(claim(url="https://one.org/a", source_type="secondary")),
                  verified(claim(url="https://other.org/b", source_type="secondary"))]
        tier, reasons = authority_tier(AUTH, claims)
        self.assertEqual(tier, "T3")
        self.assertIn("no verified primary claim", reasons)

    def test_t3_one_domain(self):
        claims = [verified(claim()), verified(claim(url="https://www.diyanet.gov.tr/other"))]
        self.assertEqual(authority_tier(AUTH, claims)[0], "T3")

    def test_t3_downgraded_primary_does_not_count(self):
        claims = [verified(claim(url="https://aladhan.com/x", **BOTH)), verified(claim(url="https://other.org/b", **BOTH))]
        self.assertEqual(authority_tier(AUTH, claims)[0], "T3")   # D-037: aladhan.com is not an independent domain
        claims = [verified(claim(url="https://third.org/x", **BOTH)), verified(claim(url="https://other.org/b", **BOTH))]
        self.assertEqual(authority_tier(AUTH, claims)[0], "T2")
        claims = [verified(claim(url="https://aladhan.com/x", **BOTH)),
                  verified(claim(url="https://praytimes.org/b", **BOTH))]
        self.assertEqual(authority_tier(AUTH, claims)[0], "T3")

    def test_t1_with_timetable(self):
        self.assertEqual(authority_tier(AUTH, [verified(claim(**BOTH))], {"passed": True})[0], "T1")

    def test_t1_needs_the_values_stated_by_a_primary_claim(self):   # D-037
        claims = [verified(claim()), verified(claim(url="https://app.org/a", source_type="secondary", **BOTH))]
        self.assertEqual(authority_tier(AUTH, claims, {"passed": True})[0], "T3")

    def test_app_store_is_not_a_second_domain(self):   # D-037
        claims = [verified(claim(**BOTH)), verified(claim(url="https://apps.apple.com/x", source_type="secondary", **BOTH))]
        self.assertEqual(authority_tier(AUTH, claims)[0], "T3")

    def test_failed_timetable_is_not_t1(self):
        self.assertEqual(authority_tier(AUTH, [verified(claim())], {"passed": False})[0], "T3")

    def test_t1_needs_a_verified_primary(self):
        c = claim(url="https://one.org/a", source_type="secondary")
        self.assertEqual(authority_tier(AUTH, [verified(c)], {"passed": True})[0], "T3")

    def test_qwen_contested_does_not_change_tier(self):
        from checks import qwen_flags
        claims = [verified(claim(**BOTH)), verified(claim(url="https://other.org/b", **BOTH))]
        self.assertEqual(authority_tier(AUTH, claims)[0], "T2")
        flags = qwen_flags({"contested": True, "doubts": ["a rival calendar disagrees"]})
        self.assertTrue(flags and "rival calendar" in flags[0])
        self.assertEqual(qwen_flags({"contested": False}), [])
        self.assertTrue(overall_judgment("high", "T2", flags)["needs_human"])

    def test_t4_conflicting_values(self):
        claims = [verified(claim()),
                  verified(claim(url="https://other.org/b", quote="imsak 19.5 derece", supports={"fajr_angle": 19.5}))]
        tier, reasons = authority_tier(AUTH, claims)
        self.assertEqual(tier, "T4")
        self.assertTrue(any("fajr_angle" in r for r in reasons))

    def test_t4_without_parameters(self):
        self.assertEqual(authority_tier({"id": "a1", "parameters": {}}, [verified(claim())])[0], "T4")

    def test_isha_interval_counts_as_parameter(self):
        auth = {"id": "a1", "parameters": {"fajr_angle": 18, "isha_interval_min": 90}}
        q = {"quote": "fajr 18, isha 90 minutes", "supports": {"fajr_angle": 18, "isha_interval_min": 90}}
        claims = [verified(claim(**q)), verified(claim(url="https://other.org/b", **q))]
        self.assertEqual(authority_tier(auth, claims)[0], "T2")

    def test_rejected_claims_never_count(self):
        claims = [rejected(claim()), rejected(claim(url="https://other.org/b"))]
        tier, reasons = authority_tier(AUTH, claims)
        self.assertEqual(tier, "T3")
        self.assertIn("no verified claim", reasons)

    def test_rejected_claim_cannot_create_conflict(self):
        bad = claim(url="https://other.org/b", quote="imsak 19.5 derece", supports={"fajr_angle": 19.5})
        claims = [verified(claim()), rejected(bad)]
        self.assertEqual(param_conflicts(AUTH["parameters"], claims), [])


class Conflicts(unittest.TestCase):
    def test_claim_against_authority(self):
        c = claim(quote="19.5", supports={"fajr_angle": 19.5})
        self.assertEqual(param_conflicts(AUTH["parameters"], [verified(c)]), ["fajr_angle"])

    def test_tolerance(self):
        c = claim(quote="18.0", supports={"fajr_angle": 18.0})
        self.assertEqual(param_conflicts(AUTH["parameters"], [verified(c)]), [])

    def test_claims_against_each_other(self):
        a = claim(quote="isha 17", supports={"isha_angle": 17})
        b = claim(url="https://other.org/b", quote="isha 18", supports={"isha_angle": 18})
        self.assertEqual(param_conflicts({}, [verified(a), verified(b)]), ["isha_angle"])


class Overall(unittest.TestCase):
    def test_agree_strong_t2(self):
        j = overall_judgment("high", "T2")
        self.assertEqual((j["agreement"], j["certainty"], j["needs_human"]), ("agree_strong", "medium", False))

    def test_medium_confidence_counts_as_strong(self):
        self.assertEqual(overall_judgment("medium", "T2")["agreement"], "agree_strong")

    def test_t1_certainty_high(self):
        self.assertEqual(overall_judgment("high", "T1")["certainty"], "high")

    def test_agree_weak(self):
        j = overall_judgment("low", "T3")
        self.assertEqual((j["agreement"], j["certainty"], j["needs_human"]), ("agree_weak", "low", True))

    def test_disagree_high_with_t3(self):
        self.assertEqual(overall_judgment("high", "T3")["agreement"], "disagree")

    def test_disagree_low_with_t2(self):
        j = overall_judgment("low", "T2")
        self.assertEqual((j["agreement"], j["certainty"], j["needs_human"]), ("disagree", "low", True))

    def test_contested(self):
        self.assertEqual(overall_judgment("high", "T4")["agreement"], "contested")

    def test_flags_force_human(self):
        j = overall_judgment("high", "T2", ["x"])
        self.assertTrue(j["needs_human"])
        self.assertEqual(j["flags"], ["x"])


class CityFlags(unittest.TestCase):
    def test_high_latitude_without_rule(self):
        flags, _ = city_flags({"lat": 60}, {"fajr_angle": 18}, None, [])
        self.assertTrue(any("high-latitude" in f for f in flags))

    def test_southern_high_latitude(self):
        flags, _ = city_flags({"lat": -(HIGH_LATITUDE + 1)}, {"fajr_angle": 18}, None, [])
        self.assertTrue(any("high-latitude" in f for f in flags))

    def test_high_latitude_with_rule(self):
        flags, _ = city_flags({"lat": 60}, {"fajr_angle": 18, "high_latitude_rule": "1/7"}, None, [])
        self.assertFalse(any("high-latitude" in f for f in flags))

    def test_polar(self):
        flags, _ = city_flags({"lat": 70}, {"fajr_angle": 18, "high_latitude_rule": "1/7"}, None, [])
        self.assertTrue(any("polar" in f for f in flags))

    def test_no_authority(self):
        flags, _ = city_flags({"lat": 30}, None, None, [])
        self.assertIn("no authority applies", flags)

    def test_aladhan_difference_is_a_note(self):
        flags, notes = city_flags({"lat": 30}, {"fajr_angle": 20}, {"Fajr": 18, "Isha": 17}, [])
        self.assertEqual(flags, [])
        self.assertTrue(notes)

    def test_aladhan_interval_isha(self):
        _, notes = city_flags({"lat": 21}, {"fajr_angle": 18.5, "isha_interval_min": 90},
                              {"Fajr": 18.5, "Isha": "90 min"}, [])
        self.assertEqual(notes, [])

    def test_qwen_sectarian_split(self):
        flags, _ = city_flags({"lat": 30}, {"fajr_angle": 18}, None, ["sectarian_split"])
        self.assertTrue(flags)

    def test_qwen_high_latitude_alone_is_no_flag(self):
        flags, _ = city_flags({"lat": 30}, {"fajr_angle": 18}, None, ["high_latitude"])
        self.assertEqual(flags, [])


def authority_answer():
    return {"iso2": "XX",
            "authorities": [{"id": "a1", "name": "Ministry", "type": "ministry", "scope": "national"},
                            {"id": "a2", "name": "Region", "type": "religious_council", "scope": "region",
                             "regions": ["North"]}],
            "claims": [claim()], "city_exceptions": [],
            "qwen_judgment": {"confidence": "high", "reasoning": "auth", "doubts": ["d0"], "contested": False}}


def params_answer(aid, confidence, contested=False):
    c = claim(); c["authority_id"] = aid
    return {"authority_id": aid, "parameters": {"fajr_angle": 18, "isha_angle": 17},
            "official_timetable_url": f"https://{aid}.example/tt", "claims": [c],
            "qwen_judgment": {"confidence": confidence, "reasoning": aid, "doubts": [f"d-{aid}"],
                              "contested": contested}}


class Merge(unittest.TestCase):
    def test_regional_confidence_does_not_count(self):
        m = merge_country(authority_answer(), {"a1": params_answer("a1", "high"), "a2": params_answer("a2", "low")})
        self.assertEqual(m["qwen_judgment"]["confidence"], "high")

    def test_lowest_national_confidence(self):
        m = merge_country(authority_answer(), {"a1": params_answer("a1", "medium"), "a2": params_answer("a2", "high")})
        self.assertEqual(m["qwen_judgment"]["confidence"], "medium")

    def test_authority_stage_confidence_counts(self):
        a = authority_answer(); a["qwen_judgment"]["confidence"] = "low"
        m = merge_country(a, {"a1": params_answer("a1", "high"), "a2": params_answer("a2", "high")})
        self.assertEqual(m["qwen_judgment"]["confidence"], "low")

    def test_all_authorities_count_without_national(self):
        a = authority_answer(); a["authorities"][0]["scope"] = "community"
        m = merge_country(a, {"a1": params_answer("a1", "high"), "a2": params_answer("a2", "low")})
        self.assertEqual(m["qwen_judgment"]["confidence"], "low")

    def test_incomplete_is_none(self):
        self.assertIsNone(merge_country(authority_answer(), {"a1": params_answer("a1", "high")}))

    def test_merged_content(self):
        a = authority_answer()
        m = merge_country(a, {"a1": params_answer("a1", "high"), "a2": params_answer("a2", "high")})
        self.assertEqual([x["parameters"] for x in m["authorities"]], [{"fajr_angle": 18, "isha_angle": 17}] * 2)
        self.assertEqual(len(m["claims"]), 3)
        self.assertEqual(m["authorities"][0]["official_timetable_url"], "https://a1.example/tt")
        self.assertEqual(m["qwen_judgment"]["doubts"], ["d0", "d-a1", "d-a2"])
        self.assertNotIn("parameters", a["authorities"][0])   # input not mutated

    def test_any_contested(self):
        m = merge_country(authority_answer(), {"a1": params_answer("a1", "high"),
                                               "a2": params_answer("a2", "high", contested=True)})
        self.assertTrue(m["qwen_judgment"]["contested"])
        self.assertEqual(m["qwen_judgment"]["contested_doubts"], ["a2: d-a2"])


if __name__ == "__main__":
    unittest.main()
