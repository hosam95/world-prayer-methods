"""Unit tests for the schema checks in CityData/methods/checks.py (no network, no third-party packages)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checks import validate_city_answer, validate_country_answer, validate_params_answer  # noqa: E402

CITY_IDS = ["TR/istanbul", "TR/ankara"]


def judgment():
    return {"confidence": "high", "reasoning": "r", "doubts": [], "contested": False}


def claim():
    return {"authority_id": "a1", "about": "parameters", "source_url": "https://diyanet.gov.tr/x",
            "source_type": "primary", "publisher": "Diyanet", "quote": "imsak 18 derece",
            "quote_language": "tr", "quote_gloss_en": "fajr 18 degrees", "supports": {"fajr_angle": 18}}


def country():
    return {"iso2": "TR",
            "authorities": [{"id": "a1", "name": "Diyanet", "type": "ministry", "scope": "national",
                             "parameters": {"fajr_angle": 18, "isha_angle": 17}}],
            "claims": [claim()], "city_exceptions": [], "qwen_judgment": judgment()}


def params():
    return {"authority_id": "a1", "parameters": {"fajr_angle": 18, "isha_angle": 17},
            "official_timetable_url": None, "claims": [claim()], "qwen_judgment": judgment()}


def city():
    return {"city_id": "TR/istanbul", "applies": "national", "authority_id": "a1", "new_authority": None,
            "differs_from_country": False, "edge_cases": [], "claims": [], "qwen_judgment": judgment()}


class CountryAnswer(unittest.TestCase):
    def assertError(self, d, field, **kw):
        errors = validate_country_answer(d, "TR", CITY_IDS, **kw)
        self.assertTrue(errors, "expected an error")
        self.assertTrue(any(field in e for e in errors), f"no error mentions {field!r}: {errors}")

    def test_valid(self):
        self.assertEqual(validate_country_answer(country(), "TR", CITY_IDS), [])

    def test_not_an_object(self):
        self.assertTrue(validate_country_answer([], "TR", CITY_IDS))

    def test_wrong_iso2(self):
        d = country(); d["iso2"] = "XX"
        self.assertError(d, "iso2")

    def test_duplicate_authority_ids(self):
        d = country(); d["authorities"].append(dict(d["authorities"][0]))
        self.assertError(d, "authorities")

    def test_unknown_scope(self):
        d = country(); d["authorities"][0]["scope"] = "planet"
        self.assertError(d, "scope")

    def test_claim_with_unknown_authority(self):
        d = country(); d["claims"][0]["authority_id"] = "zz"
        self.assertError(d, "authority_id")

    def test_non_http_url(self):
        d = country(); d["claims"][0]["source_url"] = "ftp://x"
        self.assertError(d, "source_url")

    def test_angle_out_of_range(self):
        d = country(); d["authorities"][0]["parameters"]["fajr_angle"] = 40
        self.assertError(d, "fajr_angle")

    def test_isha_angle_and_interval_exclusive(self):
        d = country(); d["authorities"][0]["parameters"]["isha_interval_min"] = 90
        self.assertError(d, "isha_interval_min")

    def test_unknown_exception_city(self):
        d = country(); d["city_exceptions"] = [{"city_id": "TR/nowhere", "reason": "x"}]
        self.assertError(d, "city_exceptions")

    def test_missing_judgment(self):
        d = country(); del d["qwen_judgment"]
        self.assertError(d, "qwen_judgment")

    def test_bad_confidence(self):
        d = country(); d["qwen_judgment"]["confidence"] = "certain"
        self.assertError(d, "confidence")

    def test_unknown_supports_key(self):
        d = country(); d["claims"][0]["supports"] = {"colour": 1}
        self.assertError(d, "supports")

    def test_overlong_quote(self):
        d = country(); d["claims"][0]["quote"] = "x" * 1300
        self.assertError(d, "quote")

    def test_boolean_is_not_a_number(self):
        d = country(); d["authorities"][0]["parameters"]["fajr_angle"] = True
        self.assertError(d, "fajr_angle")

    def test_parameters_required_by_default(self):
        d = country(); del d["authorities"][0]["parameters"]
        self.assertError(d, "parameters")

    def test_parameters_optional_in_authority_stage(self):
        d = country(); del d["authorities"][0]["parameters"]
        self.assertEqual(validate_country_answer(d, "TR", CITY_IDS, require_params=False), [])

    def test_authority_stage_still_checks_given_parameters(self):
        d = country(); d["authorities"][0]["parameters"]["fajr_angle"] = 40
        self.assertError(d, "fajr_angle", require_params=False)

    def test_city_list_scope_uses_known_ids(self):
        d = country(); d["authorities"][0].update(scope="city_list", cities=["TR/izmir"])
        self.assertError(d, "cities")


class ParamsAnswer(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_params_answer(params(), "a1"), [])

    def test_wrong_authority(self):
        errors = validate_params_answer(params(), "a2")
        self.assertTrue(any("authority_id" in e for e in errors), errors)

    def test_claim_for_other_authority(self):
        d = params(); d["claims"][0]["authority_id"] = "a9"
        self.assertTrue(validate_params_answer(d, "a1"))

    def test_offsets_unknown_prayer(self):
        d = params(); d["parameters"]["offsets_min"] = {"tahajjud": 2}
        self.assertTrue(any("offsets_min" in e for e in validate_params_answer(d, "a1")))

    def test_offsets_valid(self):
        d = params(); d["parameters"]["offsets_min"] = {"fajr": 0, "dhuhr": 5, "maghrib": 5}
        self.assertEqual(validate_params_answer(d, "a1"), [])


class CityAnswer(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_city_answer(city(), "TR/istanbul", ["a1"]), [])

    def test_wrong_city(self):
        self.assertTrue(validate_city_answer(city(), "TR/ankara", ["a1"]))

    def test_unknown_authority(self):
        d = city(); d["authority_id"] = "a7"
        self.assertTrue(any("authority_id" in e for e in validate_city_answer(d, "TR/istanbul", ["a1"])))

    def test_no_authority_needs_unknown_or_split(self):
        d = city(); d["authority_id"] = None
        self.assertTrue(validate_city_answer(d, "TR/istanbul", ["a1"]))
        d["applies"] = "unknown"
        self.assertEqual(validate_city_answer(d, "TR/istanbul", ["a1"]), [])

    def test_bad_edge_case(self):
        d = city(); d["edge_cases"] = ["volcano"]
        self.assertTrue(any("edge_cases" in e for e in validate_city_answer(d, "TR/istanbul", ["a1"])))

    def test_differs_must_be_bool(self):
        d = city(); d["differs_from_country"] = "no"
        self.assertTrue(validate_city_answer(d, "TR/istanbul", ["a1"]))

    def test_new_authority_and_its_claims(self):
        d = city()
        d.update(applies="city_specific", authority_id=None,
                 new_authority={"id": "c1", "name": "Mufti of X", "type": "fatwa_body", "scope": "city_list",
                                "cities": [], "parameters": {"fajr_angle": 18, "isha_angle": 17}})
        c = claim(); c["authority_id"] = "c1"
        d["claims"] = [c]
        self.assertEqual(validate_city_answer(d, "TR/istanbul", ["a1"]), [])


if __name__ == "__main__":
    unittest.main()
