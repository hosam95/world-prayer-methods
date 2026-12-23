"""Norway's joint timetable (Islamsk Råd Norge, bonnetid.no), as read off its monthly pages (D-140).

The site itself names the dawn it uses "Morgengry 16" and the dusk "Kveldsgry 15". The rest is described from the printed
times of 2026; no text of the council states it:
  Fajr     16 degrees. In spring it stops at one clock time (`hold`), in autumn it leaves another; between them it is never
           later than 60 minutes before sunrise.
  Isha     15 degrees. From late March to mid-September it follows a straight line between two printed times (`line`) and is
           never earlier than 40 minutes after Maghrib.
  Dhuhr    solar noon + 5 minutes, + 10 from 20 March to 20 September.   Maghrib  sunset + 5.   Sunrise  as it is.
  Asr      two shadows in winter time, one shadow in summer time (the site calls both; its table prints these).
  Tromsø   around the midnight sun and the polar night the day has Mecca's length around Tromsø's own noon, with a straight
           transition over the weeks in between (`POLAR`, `POLAR_TWILIGHT`). Its Asr is a fixed share of the afternoon.
"""
import datetime as D

import praycalc as P

# clock minutes are Norwegian legal time as printed (all of these dates are in summer time)
CITIES = {
    "oslo": {"lat": 59.92, "lon": 10.77, "hold": (217, 197), "line": ((401, 1322, 531, 1386), (801, 1365, 904, 1328))},
    "bergen": {"lat": 60.39, "lon": 5.33, "hold": (239, 224), "line": ((401, 1333, 516, 1390), (801, 1381, 906, 1333))},
    "trondheim": {"lat": 63.42, "lon": 10.42, "hold": (249, 216), "line": ((401, 1334, 511, 1396), (801, 1395, 906, 1337))},
    "tromsø": {"lat": 69.66, "lon": 18.95, "hold": (228, 222), "line": ((401, 1309, 419, 1304), (901, 1305, 919, 1299))},
}
MECCA = 21.4225
# (first day, last day) -> weight of the Mecca-length day at the two ends
WINTER = ((1031, 1129, 0, 1), (1129, 1231, 1, 1), (101, 108, 1, 1), (108, 208, 1, 0))
POLAR = ((414, 425, 0, 1), (425, 818, 1, 1), (818, 901, 1, 0)) + WINTER
POLAR_TWILIGHT = ((419, 430, 0, 1), (430, 814, 1, 1), (814, 823, 1, 0)) + WINTER       # Fajr and Isha
TROMSO_ASR = 0.4835         # of the time from the printed Dhuhr to the printed Maghrib


def _day(year, md):
    return D.date(year, md // 100, md % 100)


def nearest(lat, lon):
    return min(CITIES, key=lambda c: (CITIES[c]["lat"] - lat) ** 2 + ((CITIES[c]["lon"] - lon) / 2) ** 2)


def _summer_time(day, tz):
    z = P.ZoneInfo(tz)
    return bool(D.datetime(day.year, day.month, day.day, 12, tzinfo=z).dst())


def _normal(d, lat, lon, tz, spec):
    day = D.date.fromisoformat(d)
    q = {"fajr_angle": 16, "isha_angle": 15, "asr_school": "standard" if _summer_time(day, tz) else "hanafi"}
    t = P.compute(d, lat, lon, tz, q, high_lat="none")
    t["dhuhr"] += 10 if _day(day.year, 320) <= day <= _day(day.year, 920) else 5
    if t["maghrib"] is None or t["sunrise"] is None:
        return t
    t["maghrib"] = t["dhuhr"] + (t["maghrib"] - t["dhuhr"]) % 1440 + 5        # the sun can set after midnight
    if t["isha"] is not None and t["isha"] < t["maghrib"]:
        t["isha"] += 1440
    autumn = day > _day(day.year, 621)
    if _day(day.year, 315) <= day <= _day(day.year, 930):
        hold = spec["hold"][autumn] - (0 if _summer_time(day, tz) else 60)
        t["fajr"] = hold if t["fajr"] is None else max(t["fajr"], hold)
        a, va, b, vb = spec["line"][autumn]
        x = va + (vb - va) * (day - _day(day.year, a)).days / (_day(day.year, b) - _day(day.year, a)).days
        x -= 0 if _summer_time(day, tz) else 60
        t["isha"] = max(t["maghrib"] + 40, x if t["isha"] is None else min(x, t["isha"]))
    if t["fajr"] is not None and spec is not CITIES["tromsø"]:
        t["fajr"] = min(t["fajr"], t["sunrise"] - 60)
    return t


def _mecca(d, lon, tz, dhuhr):
    t = P.compute(d, MECCA, lon, tz, {"fajr_angle": 18, "isha_angle": 18, "asr_school": "standard"}, high_lat="none")
    return dict(t, maghrib=t["maghrib"] + 5, dhuhr=dhuhr)


def _blend(prayer, d, lat, lon, tz, spec, plain, mecca):
    day = D.date.fromisoformat(d)
    for a, b, wa, wb in POLAR_TWILIGHT if prayer in ("fajr", "isha") else POLAR:
        first, last = _day(day.year, a), _day(day.year, b)
        if first <= day <= last:
            w = wa + (wb - wa) * (day - first).days / (last - first).days
            if w == 1:
                return mecca[prayer]
            # the ordinary day of the transition's outer end, carried along as minutes from solar noon
            edge = (first if wa == 0 else last).isoformat()
            noon = [P.compute(x, lat, lon, tz, {}, high_lat="none")["dhuhr"] for x in (d, edge)]
            normal = _normal(edge, lat, lon, tz, spec)[prayer]
            return None if normal is None else (1 - w) * (normal + noon[0] - noon[1]) + w * mecca[prayer]
    return plain[prayer]


def times(d, lat, lon, tz, polar=True):
    """{prayer: minutes after midnight, unrounded; the site prints whole minutes rounded down} for an ISO date.
    polar False: Tromsø without the council's own days around the midnight sun and the polar night."""
    name = nearest(lat, lon)
    t = _normal(d, lat, lon, tz, CITIES[name])
    if name == "tromsø" and not polar and None not in (t["fajr"], t["sunrise"]):       # its spring clock time can pass the sunrise
        noon = t["dhuhr"]
        t["fajr"] = noon - max((noon - t["fajr"]) % 1440, (noon - t["sunrise"]) % 1440 + 60)
    if name == "tromsø" and polar:
        m = _mecca(d, lon, tz, t["dhuhr"])
        t = {k: _blend(k, d, lat, lon, tz, CITIES[name], t, m) for k in ("fajr", "sunrise", "maghrib", "isha")} | {"dhuhr": t["dhuhr"]}
        # far north of Tromsø a time can be missing on its ordinary days; events.compute fills it (D-183)
        t["asr"] = None if t["maghrib"] is None else t["dhuhr"] + TROMSO_ASR * (t["maghrib"] - t["dhuhr"])
        if None not in (t["sunrise"], t["fajr"]) and t["sunrise"] <= t["fajr"]:               # the real sun is up before this dawn; keep the day in order
            t["sunrise"] = t["fajr"] + 60
    return {k: t[k] for k in P.PRAYERS}
