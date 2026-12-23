"""Mosque adhan times from computed or printed prayer times (D-129). Stdlib only.

data/adhan_rules.json lists the sources whose mosques call at another time than the printed start. The caller says
whether the day is in Ramadan: that follows the country's own announcement, which no formula gives.
"""
import json
import os
from datetime import date

import praycalc as P

RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "adhan_rules.json")


def load(path=RULES):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def applies(when, day, ramadan):
    """day is YYYY-MM-DD."""
    if when is None:
        return True
    if when == "ramadan":
        return ramadan
    if when == "outside_ramadan":
        return not ramadan
    if "weekday" in when:                                   # 1 Monday ... 7 Sunday
        return date.fromisoformat(day).isoweekday() == when["weekday"]
    a, b, d = when["from"], when["to"], day[5:]
    return a <= d <= b if a <= b else d >= a or d <= b      # a winter window crosses the new year


def rules_for(data, source, city=None):
    """The adhan rules of a source, with a city's own rules first."""
    src = data["sources"].get(source) or {}
    own = (src.get("cities") or {}).get(city) or {}
    base = src.get("adhan") or {}
    return {p: (own.get(p) or []) + (base.get(p) or []) for p in {**base, **own}}


AFTER = {"fajr": "sunrise", "dhuhr": "asr", "asr": "maghrib", "maghrib": "isha"}


def _apart(a, b):
    """Minutes from a to b, between -720 and 720."""
    return (b - a + 720) % 1440 - 720


def adjust(rules, times, day, ramadan):
    """times ({event: minutes after midnight}, may include "sunset") with the rules that apply on the day. Every
    anchor reads the incoming times, so the order of the rules does not matter; a missing anchor leaves the time."""
    out = dict(times)
    for prayer, options in (rules or {}).items():
        for r in options:
            if not applies(r.get("when"), day, ramadan):
                continue
            if "fixed" in r:
                out[prayer] = P.to_minutes(r["fixed"])
                start, end = times.get(prayer), times.get(AFTER.get(prayer))
                if start is not None and (_apart(out[prayer], start) > 0        # not before the prayer's time (D-181),
                                          or end is not None and _apart(start, end) > 0 >= _apart(out[prayer], end)):
                    out[prayer] = start                     # nor after the next one has begun (D-178)
            elif times.get(r["anchor"]) is not None:
                out[prayer] = (times[r["anchor"]] + r["offset_min"]) % 1440
            break
    return out
