"""norway.py against days read from bonnetid.no that its anchors were not taken from (D-140)."""
import datetime as dt
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import events as E
import methods as M
import norway as N
import praycalc as P

PRINTED = {                         # fajr, dhuhr, asr, maghrib, isha, with the largest miss allowed
    "NO/bergen": (3, "2026-03-26 04:09 12:54 16:51 19:12 21:05|2026-05-26 03:34 13:45 18:09 22:42 23:22|2026-09-21 05:09 13:36 16:40 19:47 21:41"),
    "NO/oslo": (3, "2026-03-25 03:53 12:32 16:28 18:47 20:44|2026-05-19 03:29 13:23 17:41 22:01 22:54|2026-10-26 05:18 12:05 14:38 16:42 18:33"),
    "NO/oslo ": (4, "2027-01-20 06:38 12:32 14:07 16:04 18:09|2027-04-10 03:48 13:28 16:59 20:26 22:13|2027-04-20 03:33 13:25 17:11 20:50 22:24|"
                    "2027-06-20 02:52 13:28 18:00 22:49 23:29|2027-08-20 03:16 13:30 17:20 21:02 22:23|2027-11-20 06:09 12:07 13:45 15:43 17:46"),
    "NO/trondheim": (3, "2026-01-15 06:52 00:00 00:00 15:24 17:53|2026-06-15 02:05 00:00 00:00 23:36 00:16"),
    "NO/troms": (8, "2026-04-19 03:44 12:54 16:17 19:55 21:44|2026-06-15 04:37 12:56 16:07 19:33 20:54|2026-12-13 04:55 11:44 14:22 17:10 18:24"),
}


class Norway(unittest.TestCase):
    def test_printed_days(self):
        cities = M.load_cities()
        for cid, (limit, text) in PRINTED.items():
            c = cities[cid.strip()]
            for line in text.split("|"):
                day, *v = line.split()
                t = N.times(day, c["lat"], c["lon"], c["tz"])
                for p, printed in zip(("fajr", "dhuhr", "asr", "maghrib", "isha"), v):
                    if cid == "NO/trondheim" and p in ("dhuhr", "asr"):
                        continue                                  # not among the columns read for Trondheim
                    self.assertLessEqual(abs((P.to_minutes(printed) - math.floor(t[p]) + 720) % 1440 - 720), limit, (cid, day, p))

    def test_a_sunset_after_midnight_keeps_the_40_minutes(self):
        """D-177: Tromsø on the days next to the midnight sun, under a polar rule other than the source's."""
        c = next(c for cid, c in M.load_cities().items() if cid.startswith("NO/troms"))
        for day in ("2027-05-17", "2027-07-26", "2027-07-27"):
            t = N.times(day, c["lat"], c["lon"], c["tz"], polar=False)
            self.assertGreater(t["maghrib"], 1440, day)
            self.assertGreaterEqual(t["isha"], t["maghrib"] + 40, day)

    def test_far_north_of_tromso(self):
        """D-183: Longyearbyen has no sunrise on days that Tromsø's calendar treats as ordinary."""
        r = E.resolve("NO/oslo")
        for i in range(0, 365, 3):
            day = (dt.date(2035, 1, 1) + dt.timedelta(i)).isoformat()
            t = E.compute(r, day, 78.2232, 15.6267, "Arctic/Longyearbyen")
            m = [P.to_minutes(t[k]) for k in P.PRAYERS]
            self.assertTrue(all((b - a + 720) % 1440 >= 720 for a, b in zip(m, m[1:])), (day, t))

    def test_every_day_is_in_order(self):
        for cid, c in M.load_cities().items():
            if cid.startswith("NO/"):
                for i in range(0, 1461, 2):
                    t = N.times((dt.date(2027, 1, 1) + dt.timedelta(days=i)).isoformat(), c["lat"], c["lon"], c["tz"])
                    v = [t[p] for p in P.PRAYERS]
                    self.assertEqual(v, sorted(v), (cid, i))

    def test_events_use_it(self):
        self.assertEqual(E.resolve("NO/oslo")["source"], "NO.a1")
        self.assertLessEqual(abs(P.to_minutes(E.events("NO/oslo", "2026-06-16")["isha"]) - P.to_minutes("23:27")), 3)


if __name__ == "__main__":
    unittest.main()
