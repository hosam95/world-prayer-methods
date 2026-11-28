"""praycalc against AlAdhan: unit cases plus a sample of the sampled shards (skipped when they are absent)."""
import collections
import glob
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import praycalc as P  # noqa: E402

SHARDS = Path(__file__).resolve().parents[2] / "sampling" / "data" / "shards"

# Fixed offsets AlAdhan builds into some methods (displayed minus astronomical, minutes), measured on the
# shards with this calculator; every other method has none. Asr is left out: AlAdhan's Asr differs by +-1
# minute on about half of all days for every method (internal noise; its two endpoints also disagree on Asr).
ALADHAN_OFFSETS = {
    "Diyanet İşleri Başkanlığı, Turkey (experimental)": {"sunrise": -7, "dhuhr": 5, "asr": 4, "maghrib": 7},
    "Morocco": {"dhuhr": 5, "maghrib": 5},
    "Dubai (experimental)": {"sunrise": -3, "dhuhr": 3, "asr": 3, "maghrib": 3},
    "Comunidade Islamica de Lisboa": {"dhuhr": 5},
}


def params_of(method_params, method_name):
    p = {"fajr_angle": method_params.get("Fajr")}
    i, m = method_params.get("Isha"), method_params.get("Maghrib")
    if isinstance(i, str):
        p["isha_interval_min"] = float(i.split()[0])
    else:
        p["isha_angle"] = i
    if isinstance(m, str):
        p["maghrib_interval_min"] = float(m.split()[0])
    elif m is not None:
        p["maghrib_angle"] = m
    p["offsets_min"] = ALADHAN_OFFSETS.get(method_name)
    return p


class Units(unittest.TestCase):
    def test_julian_epoch(self):
        self.assertEqual(P.julian(2000, 1, 1), 2451544.5)

    def test_hhmm_rounds_to_nearest(self):
        self.assertEqual(P.hhmm(5 * 60 + 12.49), "05:12")
        self.assertEqual(P.hhmm(5 * 60 + 12.5), "05:13")
        self.assertIsNone(P.hhmm(None))

    def test_diff_wraps_midnight(self):
        self.assertEqual(P.diff_minutes("00:01", 23 * 60 + 59), 2)

    def test_offsets_sign(self):
        base = {"fajr_angle": 18, "isha_angle": 17}
        a = P.compute("2026-06-01", 39.95, 32.87, "Europe/Istanbul", base)
        b = P.compute("2026-06-01", 39.95, 32.87, "Europe/Istanbul", dict(base, offsets_min={"sunrise": -7}))
        self.assertAlmostEqual(b["sunrise"] - a["sunrise"], -7, places=6)

    def test_isha_interval_follows_maghrib(self):
        p = {"fajr_angle": 18.5, "isha_interval_min": 90, "maghrib_interval_min": 3}
        t = P.compute("2026-03-01", 21.42, 39.83, "Asia/Riyadh", p)
        self.assertAlmostEqual(t["isha"] - t["maghrib"], 90, places=6)

    def test_hanafi_asr_is_later(self):
        base = {"fajr_angle": 18, "isha_angle": 18}
        s = P.compute("2026-01-15", 24.86, 67.0, "Asia/Karachi", dict(base, asr_school="standard"))
        h = P.compute("2026-01-15", 24.86, 67.0, "Asia/Karachi", dict(base, asr_school="hanafi"))
        self.assertGreater(h["asr"], s["asr"] + 30)

    def test_polar_day_gives_none_not_an_error(self):
        t = P.compute("2026-06-21", 69.65, 18.96, "Europe/Oslo", {"fajr_angle": 18, "isha_angle": 17})
        self.assertIsNone(t["sunrise"])
        self.assertIsNotNone(t["dhuhr"])

    def test_high_latitude_angle_based_fills_fajr_and_isha(self):
        t = P.compute("2026-06-21", 59.33, 18.07, "Europe/Stockholm", {"fajr_angle": 18, "isha_angle": 17})
        self.assertIsNotNone(t["fajr"])
        self.assertIsNotNone(t["isha"])
        self.assertIsNone(P.compute("2026-06-21", 59.33, 18.07, "Europe/Stockholm",
                                    {"fajr_angle": 18, "isha_angle": 17}, high_lat="none")["fajr"])

    def test_missing_isha_parameter_gives_none(self):
        self.assertIsNone(P.compute("2026-01-01", 30, 31, "Africa/Cairo", {"fajr_angle": 19.5})["isha"])


@unittest.skipUnless(SHARDS.is_dir(), "sampled shards not present (CityData/sampling/data is git-ignored)")
class AgainstAlAdhan(unittest.TestCase):
    """Every 5th day of every 25th shard below 48 degrees: each prayer but Asr exact on >= 99% of days,
    Asr within +-1 minute on >= 95% (AlAdhan's Asr is noisy, and its built-in Asr offsets vary, for example
    Diyanet +3 to +5). Record utc_offset is used (tzdata and AlAdhan differ for a few zones)."""

    def test_sample(self):
        exact, asr_ok, n_other, n_asr = 0, 0, 0, 0
        misses = collections.Counter()
        orig = P.utc_offset_hours
        try:
            for path in sorted(glob.glob(str(SHARDS / "*" / "*.json")))[::25]:
                d = json.load(open(path, encoding="utf-8"))
                if abs(d["lat"]) > 48:
                    continue
                base = params_of(d["method_params"], d["method_name"])
                for r in d["records"][::5]:
                    if r["quality"] != "ok":
                        continue
                    P.utc_offset_hours = lambda _d, _tz, o=r["utc_offset"]: o
                    p = dict(base, asr_school="hanafi" if r["asr_school"] == "Hanafi" else "standard")
                    t = P.compute(r["date"], d["lat"], d["lon"], d["tz"], p)
                    for k in P.PRAYERS:
                        diff = P.diff_minutes(r[k], t[k])
                        if k == "asr":
                            n_asr += 1
                            asr_ok += abs(diff) <= 1
                        else:
                            n_other += 1
                            exact += diff == 0
                            if diff:
                                misses[(d["method_name"], k, diff)] += 1
        finally:
            P.utc_offset_hours = orig
        self.assertGreater(n_other, 1000)
        self.assertGreaterEqual(exact / n_other, 0.99, misses.most_common(5))
        self.assertGreaterEqual(asr_ok / n_asr, 0.95)


if __name__ == "__main__":
    unittest.main()
