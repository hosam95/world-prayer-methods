"""The common European timetable of Diyanet and the European Council for Fatwa and Research (D-133). Stdlib only.

Criteria published at https://awqatsalah.com/sub/34/tespit-kriterleri ("Vakit Tespit Kriterleri"), in use from 2023 at
latitudes of 44.5 degrees and more:
  - true Fajr 18 degrees, true Isha 16 degrees; sunrise - 7, Dhuhr + 5, Asr + 4, Maghrib + 7 minutes (temkin);
  - where Isha would fall after a third of the shar'i night (Maghrib to Fajr), it is Maghrib + that third;
    Fajr is then sunrise minus 18/16 of the same third;
  - in the weeks without true Fajr, the third's share of the night on the last day that had one is kept;
  - the change is gradual: it starts when the true time is 20 minutes short of the estimated one;
  - a day or a night is never shorter than five hours.

Read by us, not stated: the gradual change is linear in clock time up to the last day with a true Fajr (or 21 June
where it never fails); the night runs between the printed Maghrib and sunrise; a short night is widened evenly on
both sides. Observed in the printed tables, not stated: a day on which the sun passes 18 degrees by less than MARGIN counts
as having no true Fajr. Where that day is still a near tie (The Hague, Helsinki), a small difference in coordinates
moves it and the summer Fajr and Isha by up to about 10 minutes. `tests/test_eurotakvim.py` checks the result against printed tables.
"""
import functools
from datetime import date, timedelta

import praycalc as P

MIN_LAT = 44.5
FAJR, ISHA = 18, 16
MARGIN = 0.02                                       # degrees past 18 for a day to count as having a true Fajr
TEMKIN = {"sunrise": -7, "dhuhr": 5, "asr": 4, "maghrib": 7}
LEAD = 20                                           # minutes before the estimated time at which the change starts
MIN_SPAN = 300                                      # shortest day or night


def _raw(d, lat, lon):
    """Unrounded UTC minutes, unwrapped around local noon: fajr and sunrise before it, maghrib and isha after it."""
    c = P.compute(d, lat, lon, "UTC", {"fajr_angle": FAJR, "isha_angle": ISHA, "sun_epoch": "day_start"},
                  high_lat="none")
    if c["fajr"] is not None and abs(lat) >= MIN_LAT:
        deeper = P.compute(d, lat, lon, "UTC", {"fajr_angle": FAJR + MARGIN, "isha_angle": ISHA,
                                                "sun_epoch": "day_start"}, high_lat="none")
        if deeper["fajr"] is None:
            c["fajr"] = None
    mean = 720 - 4 * lon                            # noon may fall on the other side of midnight UTC near longitude 180 (D-181)
    noon = mean + (c["dhuhr"] - mean + 720) % 1440 - 720
    out = {"noon": noon, "asr": None if c["asr"] is None else noon + (c["asr"] - noon) % 1440}
    for k in ("fajr", "sunrise"):
        out[k] = None if c[k] is None else noon - (noon - c[k]) % 1440
    for k in ("maghrib", "isha"):
        out[k] = None if c[k] is None else noon + (c[k] - noon) % 1440
    return out


@functools.lru_cache(None)
def _year(year, lat, lon):
    """{date: {fajr, sunrise, dhuhr, asr, maghrib, isha}} in UTC minutes of the date, for one calendar year."""
    first, last = (date(year - 1, 12, 31), date(year + 1, 1, 2)) if lat >= 0 else (date(year - 1, 7, 1), date(year + 1, 7, 1))
    days = [first + timedelta(i) for i in range((last - first).days + 1)]   # a southern summer crosses the new year
    raw = [_raw(d, lat, lon) for d in days]
    n = len(days)
    for d, r in zip(days, raw):                     # printed sunrise and maghrib, with the five-hour minimum
        if r["sunrise"] is None:
            polar_day = (lat >= 0) == (3 <= d.month <= 9)
            half = (1440 - MIN_SPAN) / 2 if polar_day else MIN_SPAN / 2
            mid = r["noon"] + TEMKIN["dhuhr"]           # as in Diyanet's calendar for Tromsø (D-174)
            r["rise"], r["set"] = mid - half, mid + half
        else:
            r["rise"], r["set"] = r["sunrise"] + TEMKIN["sunrise"], r["maghrib"] + TEMKIN["maghrib"]
            day = min(max(r["set"] - r["rise"], MIN_SPAN), 1440 - MIN_SPAN)
            mid = (r["set"] + r["rise"]) / 2 if day != MIN_SPAN else r["noon"] + TEMKIN["dhuhr"]
            r["rise"], r["set"] = mid - day / 2, mid + day / 2
        if r["sunrise"] is None and (lat >= 0) != (3 <= d.month <= 9):      # polar night: Asr with Dhuhr, as printed
            r["asr"] = r["noon"] + TEMKIN["dhuhr"] - TEMKIN["asr"]
    for i, r in enumerate(raw):
        nxt, prv = raw[min(i + 1, n - 1)], raw[max(i - 1, 0)]
        r["after"] = nxt["rise"] + 1440 - r["set"]      # the night that follows
        r["before"] = r["rise"] + 1440 - prv["set"]     # the night that precedes
    out = [dict(fajr=r["fajr"], isha=r["isha"]) for r in raw]
    if abs(lat) >= MIN_LAT:
        for i, d in enumerate(days):
            if (d.month, d.day) == ((6, 21) if lat >= 0 else (12, 21)):
                _estimate(i, raw, out)
    return {d.isoformat(): {"fajr": o["fajr"], "sunrise": r["rise"], "dhuhr": r["noon"] + TEMKIN["dhuhr"],
                            "asr": None if r["asr"] is None else r["asr"] + TEMKIN["asr"], "maghrib": r["set"],
                            "isha": o["isha"]} for d, r, o in zip(days, raw, out)}


def _third(r):
    """A third of the shar'i night of a day with a true Fajr."""
    return (r["before"] - (r["rise"] - r["fajr"])) / 3


def _estimate(solstice, raw, out):
    n = len(raw)
    for step in (-1, 1):                            # from the solstice back to spring, and on to autumn
        if raw[solstice]["fajr"] is not None:
            edge = solstice
        else:
            edge = solstice
            while 0 <= edge + step < n and raw[edge]["fajr"] is None:
                edge += step
            q = _third(raw[edge]) / raw[edge]["before"]
            for i in range(solstice, edge, step):
                out[i] = {"isha": raw[i]["set"] + q * raw[i]["after"],
                          "fajr": raw[i]["rise"] - q * raw[i]["before"] * FAJR / ISHA}
        t = _third(raw[edge])
        end = {"isha": raw[edge]["set"] + t, "fajr": raw[edge]["rise"] - t * FAJR / ISHA}
        for k, sign in (("isha", 1), ("fajr", -1)):
            true = raw[edge][k]
            if true is not None and sign * (true - end[k]) <= -LEAD:
                continue                            # the true time never comes close: no estimate needed
            start = edge                            # last day whose true time is still 20 minutes short
            while 0 <= start + step < n and (raw[start][k] is None or sign * (raw[start][k] - end[k]) > -LEAD):
                start += step
            span = abs(edge - start) or 1
            a = end[k] - sign * LEAD
            for i in range(edge, start, step):
                out[i][k] = a + (end[k] - a) * (1 - abs(i - edge) / span)


def times(d, lat, lon, tz):
    """{prayer: minutes after local midnight, unrounded} like praycalc.compute, or None for a missing Asr."""
    if isinstance(d, date):
        d = d.isoformat()
    off = P.utc_offset_hours(date.fromisoformat(d), tz) * 60
    return {k: None if v is None else (v + off) % 1440 for k, v in _year(int(d[:4]), lat, lon)[d].items()}
