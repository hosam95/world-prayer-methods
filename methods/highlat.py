"""Which high-latitude rule reproduces each printed timetable (D-128). Stdlib only; a measurement, not a ruling.

Where twilight lasts all night, or ends very late, every authority replaces the Fajr and Isha angles by some rule, and
the rules differ by up to an hour. This module measures, for each local table with rows at or above MIN_LAT, which rule
comes closest to the printed times. It changes no grade: `fit.py` keeps praycalc's angle_based default.

A rule gives the gap in minutes between Fajr and sunrise, or between sunset and Isha:
    angle          the angle alone (no rule; no time where the sun never gets that low)
    angle_based    at most angle/60 of the night (praycalc and AlAdhan default)
    night_share    at most a share of the night
    interval       at most a number of minutes
    ref_share      the night share that the angle has at a reference latitude, where the angle is not reached
    ref_share_cap  the same, also used as an upper limit
    moonsighting   the Moonsighting Committee's seasonal limit (up to 55 degrees), 1/7 of the night above

Parameters are chosen on every second row and scored on the others, so `test` is out of sample.
    python highlat.py            print the result and write data/high_latitude_fit.json
"""
import functools
import glob
import json
import math
import os
from datetime import date

import praycalc as P

HERE = os.path.dirname(os.path.abspath(__file__))
TABLES = os.path.join(HERE, "data", "timetables", "tables")
OUT = os.path.join(HERE, "data", "high_latitude_fit.json")
MIN_LAT = 45.0
NO_TIME = 999.0                                     # error booked when a rule gives no time
ANGLES = [a / 10 for a in range(120, 206)]
OFFSETS = range(-5, 11)
JOINT_ANGLES = [a / 2 for a in range(24, 41)]       # 12.0 .. 20.0 in half degrees, for the ALL_YEAR rules
ALL_YEAR = ("ref_share_cap", "moonsighting")        # rules that can also limit the times of long nights
MAX_ROWS = 400                                      # per table, evenly thinned: keeps the run under a minute


@functools.lru_cache(None)
def sun(d, lat, lon, tz):
    """(sunrise, sunset) in minutes after midnight, or None."""
    c = P.compute(d, lat, lon, tz, {}, high_lat="none")
    return None if c["sunrise"] is None or c["maghrib"] is None else (c["sunrise"], c["maghrib"])


@functools.lru_cache(None)
def night(d, lat, lon, tz):
    s = sun(d, lat, lon, tz)
    return None if s is None else (s[0] - s[1]) % 1440


@functools.lru_cache(None)
def angle_gap(d, lat, lon, tz, angle, prayer):
    """Minutes between the angle's time and sunrise (fajr) or sunset (isha); None where it is not reached."""
    s = sun(d, lat, lon, tz)
    t = P.compute(d, lat, lon, tz, {f"{prayer}_angle": angle}, high_lat="none")[prayer]
    if s is None or t is None:
        return None
    return (s[0] - t) % 1440 if prayer == "fajr" else (t - s[1]) % 1440


# Minutes at 0 and per degree/55 at the season's turning points A-D (Moonsighting Committee's general twilight)
# base minutes, then the four slopes. Isha has three published variants: general, red (ahmer) and white (abyad) twilight
_SEASON = {"fajr": (75, 28.65, 19.44, 32.74, 48.10), "isha": (75, 25.60, 2.050, -9.210, 6.140),
           "ahmer": (62, 17.40, -7.160, 5.120, 19.44), "abyad": (75, 25.60, 7.160, 36.84, 81.84)}


def moonsighting_gap(d, lat, n, prayer):
    """prayer: "fajr", "isha" (general), "ahmer" or "abyad"."""
    if abs(lat) > 55:
        return n / 7
    base, *slopes = _SEASON[prayer]
    a, b, c, e = (base + k / 55 * abs(lat) for k in slopes)
    day = date.fromisoformat(d)
    leap = day.year % 4 == 0 and (day.year % 100 != 0 or day.year % 400 == 0)
    length = 366 if leap else 365
    doy = day.timetuple().tm_yday
    since = (doy + 10) % length if lat >= 0 else (doy - (173 if leap else 172)) % length
    for start, span, x, y in ((0, 91, a, b), (91, 46, b, c), (137, 46, c, e), (183, 46, e, c), (229, 46, c, b)):
        if since < start + span:
            return x + (y - x) / span * (since - start)
    return b + (a - b) / 91 * (since - 275)


def gap(rule, value, place, angle, prayer):
    """The rule's gap in minutes, or None. place = (date, lat, lon, tz)."""
    if rule == "seasonal_curve":            # the gap itself, as a yearly wave: a0 + sum of cos and sin terms (D-140)
        x = 2 * math.pi * (date.fromisoformat(place[0]) - date(2026, 1, 1)).days / 365.2422
        return value[0] + sum(value[2 * k - 1] * math.cos(k * x) + value[2 * k] * math.sin(k * x)
                              for k in range(1, len(value) // 2 + 1))
    n = night(*place)
    if n is None:
        return None
    if rule == "window":                    # a printed summer window with its own gap, the plain angle outside (D-144)
        md = place[0][5:7] + place[0][8:10]
        for w in value:
            if w["from"] <= md <= w["to"]:
                if "angle" in w:                # a season with its own angle, optionally with a limit (D-166)
                    g = angle_gap(*place, w["angle"], prayer)
                    caps = [w["cap"]] if "cap" in w else []
                    if "until" in w:            # Isha no later, or Fajr no earlier, than a clock time
                        clock = int(w["until"][:2]) * 60 + int(w["until"][3:])
                        caps.append(sun(*place)[0] - clock if prayer == "fajr" else clock - sun(*place)[1])
                    return min([x for x in [g, *caps] if x is not None], default=None)
                return sum(c * (n / 100) ** i for i, c in enumerate(w["gap"]))
        g = angle_gap(*place, angle, prayer)
        # the sun does not reach the angle on a day next to the window: use the nearest end of the window, if that has a
        # gap of its own; a season with only an angle leaves the day to the angle/60 limit (D-182)
        near = value[0 if md < value[0]["from"] else -1].get("gap")
        return g if g is not None or near is None else sum(c * (n / 100) ** i for i, c in enumerate(near))
    g = angle_gap(*place, angle, prayer)
    if rule == "angle":
        return g
    if rule in ("ref_share", "ref_share_cap"):
        if rule == "ref_share" and g is not None:
            return g
        d, lat, lon, tz = place
        if abs(lat) <= value:
            return g
        ref = (d, math.copysign(value, lat), lon, tz)
        rg = angle_gap(*ref, angle, prayer)
        cap = None if rg is None else rg / night(*ref) * n
        return g if cap is None else cap if g is None else min(g, cap)
    cap = {"angle_based": lambda: angle / 60 * n, "night_share": lambda: value * n, "interval": lambda: value,
           "moonsighting": lambda: moonsighting_gap(place[0], place[1], n, value or prayer)}[rule]()
    return cap if g is None else min(g, cap)


CANDIDATES = ([("angle", None), ("angle_based", None), ("moonsighting", None), ("moonsighting", "ahmer"), ("moonsighting", "abyad")]
              + [(r, v) for r in ("ref_share", "ref_share_cap") for v in (45.0, 48.0)]
              + [("night_share", round(s / 200, 3)) for s in range(20, 101)]
              + [("interval", m) for m in range(45, 151, 5)])


def stats(errors):
    e = sorted(errors)
    k = len(e)
    return {"n": k, "mean": round(sum(e) / k, 1), "p95": round(e[min(k - 1, int(0.95 * k))]), "worst": round(e[-1]),
            "within_3": round(100 * sum(x <= 3 for x in e) / k), "within_5": round(100 * sum(x <= 5 for x in e) / k)}


def errors(rule, value, obs, angle, offset, prayer):
    out = []
    for place, printed in obs:
        g = gap(rule, value, place, angle, prayer)
        out.append(NO_TIME if g is None else min(NO_TIME, abs(g + offset - printed)))
    return out


def winter_angle(obs, prayer):
    """(angle, offset) from the rows with long nights (over 11 h), where no rule bites; None without such rows."""
    win = [o for o in obs if night(*o[0]) > 660]
    if len(win) < 4:
        return None
    best = None
    for a in ANGLES:
        g = [angle_gap(*pl, a, prayer) for pl, _ in win]
        if None in g:
            continue
        for off in OFFSETS:
            e = [abs(x + off - p) for x, (_, p) in zip(g, win)]
            score = (sum(e) / len(e) + 0.02 * abs(off), a, off)
            if best is None or score < best:
                best = score
    return best and best[1:]


def joint_angle(rule, value, obs, prayer):
    """(angle, offset) for a rule that also limits winter times, so the winter rows alone would mislead."""
    best = None
    for a in JOINT_ANGLES:
        d = sorted(p - g if (g := gap(rule, value, pl, a, prayer)) is not None else NO_TIME for pl, p in obs)
        off = max(OFFSETS[0], min(OFFSETS[-1], round(d[len(d) // 2])))
        score = (sum(min(NO_TIME, abs(x - off)) for x in d) / len(d) + 0.02 * abs(off), a, off)
        if best is None or score < best:
            best = score
    return best[1:]


def observations(rows, prayer):
    """[(place, printed gap)] of rows that print the prayer and have a sunrise and a sunset."""
    out = []
    for r in rows:
        place = (r["date"], r["lat"], r["lon"], r["tz"])
        s = sun(*place) if r.get(prayer) else None
        if s:
            t = P.to_minutes(r[prayer])
            out.append((place, (s[0] - t) % 1440 if prayer == "fajr" else (t - s[1]) % 1440))
    return out


def measure(rows, prayer):
    obs = observations(rows, prayer)
    wa = winter_angle(obs, prayer)
    if wa is None:
        return None
    short = [o for o in obs if night(*o[0]) <= 660]
    train, test = short[::2], short[1::2]
    if len(train) < 4 or len(test) < 4:
        return None
    setting, ranked = {}, []
    for i, (r, v) in enumerate(CANDIDATES):
        if prayer == "fajr" and v in ("ahmer", "abyad"):
            continue
        setting[i] = joint_angle(r, v, obs[::2], prayer) if r in ALL_YEAR else wa
        ranked.append((stats(errors(r, v, train, *setting[i], prayer))["mean"], i))
    ranked.sort()
    families, seen = [], set()
    for _, i in ranked:
        r, v = CANDIDATES[i]
        key = (r, v if r.startswith(("ref", "moon")) else None)      # the best value of each family
        if key not in seen:
            seen.add(key)
            angle, off = setting[i]
            families.append({"rule": r, "value": v, "angle": angle, "offset_min": off,
                             "test": stats(errors(r, v, test, angle, off, prayer))})
    return {"best": families[0], "others": families[1:]}


def load_rows(path, cities):
    with open(path, encoding="utf-8") as f:
        t = json.load(f)
    rows = []
    for r in t.get("rows") or []:
        c = cities.get(r.get("city_id")) or {}
        w = {k: r.get(k, c.get(k)) for k in ("lat", "lon", "tz")}
        if None not in w.values() and abs(w["lat"]) >= MIN_LAT:
            rows.append(dict(r, **w))
    step = max(1, math.ceil(len(rows) / MAX_ROWS))
    return t, rows[::step]


def main():
    import methods as M
    cities = M.load_cities()
    out = {}
    for path in sorted(glob.glob(os.path.join(TABLES, "*.json"))):
        name = os.path.basename(path)[:-5]
        t, rows = load_rows(path, cities)
        if not rows:
            continue
        lats = [r["lat"] for r in rows]
        res = {p: measure(rows, p) for p in ("fajr", "isha")}
        if not any(res.values()):
            print(f"{name}: too few rows ({len(rows)})")
            continue
        out[name] = {"source": f"{name[:2]}.{t.get('source_id')}", "lat": [round(min(lats), 1), round(max(lats), 1)],
                     "rows": len(rows), **res}
        for p, m in res.items():
            if m:
                b, ab = m["best"], next(x for x in [m["best"]] + m["others"] if x["rule"] == "angle_based")
                print(f"{name} {p} {b['angle']}{b['offset_min']:+d}: {b['rule']} {b['value']} {b['test']} | angle_based "
                      f"mean {ab['test']['mean']} p95 {ab['test']['p95']}")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
