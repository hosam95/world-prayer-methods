"""Pure validation and conversion helpers for the city sampling pipeline (no network, no disk).

Every AlAdhan response is checked here before it can become a dataset record, so a malformed,
mismatched or partial response is rejected instead of silently stored.
"""
import functools
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

PRAYERS = [("Fajr", "fajr"), ("Sunrise", "sunrise"), ("Dhuhr", "dhuhr"),
           ("Asr", "asr"), ("Maghrib", "maghrib"), ("Isha", "isha")]
TIME_RE = re.compile(r"^(\d{2}):(\d{2})(?: \(.*\))?$")   # calendar endpoints append " (TZ)"

# AlAdhan method id -> the module's CalculationMethod enum name (None = module has no such method).
METHOD_ENUM = {0: "Qom", 1: "Karachi", 2: "ISNA", 3: "MuslimWorldLeague", 4: "UmmAlQura",
               5: "EgyptianAuthority", 7: "Tehran", 11: "Singapore", 12: "MuslimsOfFrance", 14: "Russia"}
LAT_ADJ_ENUM = {"MIDDLE_OF_THE_NIGHT": "MiddleOfNight", "ONE_SEVENTH": "SeventhOfNight",
                "ANGLE_BASED": "AngleBased", "NONE": "None"}


class ValidationError(Exception):
    pass


def time_suffix(s):
    """'05:12 (BST)' -> 'BST'; None when there is no suffix."""
    m = re.match(r"^\d{2}:\d{2} \((.*)\)$", str(s).strip())
    return m.group(1) if m else None


def parse_time(s):
    """'05:12' or '05:12 (BST)' -> 'HH:MM'. Raises ValidationError on anything else."""
    m = TIME_RE.match(str(s).strip())
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise ValidationError(f"bad time {s!r}")
    return f"{m.group(1)}:{m.group(2)}"


def aladhan_date(d):
    """date -> DD-MM-YYYY (the only format AlAdhan reads correctly)."""
    return d.strftime("%d-%m-%Y")


def expected_days(year):
    d = date(year, 1, 1)
    out = []
    while d.year == year:
        out.append(d)
        d += timedelta(days=1)
    return out


def utc_offset_at_noon(tz, d):
    return datetime(d.year, d.month, d.day, 12, tzinfo=ZoneInfo(tz)).utcoffset().total_seconds() / 3600.0


def _min(t):
    return int(t[:2]) * 60 + int(t[3:5])


def is_degenerate(times):
    """True when AlAdhan returned collapsed or impossible times (polar day/night): not a valid reference.
    Beyond exact collapses it flags Asr == Dhuhr, Asr at or after Maghrib (when Maghrib has not wrapped
    past midnight) and daylight shorter than 60 minutes (found by independent review)."""
    t = times
    if t["fajr"] == t["sunrise"] or t["maghrib"] == t["isha"] or t["sunrise"] == t["maghrib"]:
        return True
    dh, asr, mg, sr = _min(t["dhuhr"]), _min(t["asr"]), _min(t["maghrib"]), _min(t["sunrise"])
    if asr == dh:
        return True
    if mg > dh and asr >= mg:
        return True
    return (mg - sr) % 1440 < 60


def flag_school_consistency(records):
    """Hanafi Asr must be later than Standard Asr on the same date; otherwise mark both records degenerate.
    Mutates `records` (the Standard and Hanafi records of one city)."""
    std = {r["date"]: r for r in records if r["asr_school"] == "Standard"}
    for r in records:
        if r["asr_school"] != "Hanafi":
            continue
        s_ = std.get(r["date"])
        if s_ is not None and _min(r["asr"]) <= _min(s_["asr"]) and _min(s_["asr"]) <= _min(r["maghrib"]):
            r["quality"] = s_["quality"] = "degenerate"


@functools.lru_cache(maxsize=None)
def _abbreviation_offsets(tz, year):
    z = ZoneInfo(tz)
    seen = {}
    for d in expected_days(year):
        dt = datetime(d.year, d.month, d.day, 12, tzinfo=z)
        seen.setdefault(dt.tzname(), set()).add(dt.utcoffset().total_seconds() / 3600.0)
    return seen


def offset_from_suffix(tz, year, suffix):
    """UTC offset (hours) of the time-zone abbreviation AlAdhan printed (e.g. 'CST'), derived from the
    local tzdata of the same year. Returns None when the abbreviation is unknown or ambiguous.
    AlAdhan's own tzdata can differ from ours (e.g. America/Winnipeg late 2026), so its abbreviation wins."""
    offs = _abbreviation_offsets(tz, year).get(suffix)
    return next(iter(offs)) if offs and len(offs) == 1 else None


def normalise_calendar(payload):
    """Calendar response 'data' -> flat list of day entries in date order.
    Annual responses are {"1": [...], ..., "12": [...]}; monthly responses are a list."""
    data = payload.get("data")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        out = []
        for k in sorted(data, key=lambda x: int(x)):
            out.extend(data[k])
        return out
    raise ValidationError("calendar payload has no data")


def build_records(city, entries, year, method_id, school, tz, lat, lon, source):
    """Validate one (city, Asr school) year of calendar entries and return dataset records.

    Checks: HTTP-level code 200, exactly one entry per day of `year` in order, Gregorian date matches,
    all six times well formed, echoed method id / school / timezone equal the request."""
    days = expected_days(year)
    if len(entries) != len(days):
        raise ValidationError(f"expected {len(days)} days, got {len(entries)}")
    want_school = "HANAFI" if school == "Hanafi" else "STANDARD"
    records = []
    for d, e in zip(days, entries):
        g = e["date"]["gregorian"]["date"]
        if g != aladhan_date(d):
            raise ValidationError(f"date mismatch: expected {aladhan_date(d)}, got {g}")
        meta = e["meta"]
        if int(meta["method"]["id"]) != method_id:
            raise ValidationError(f"{g}: method id {meta['method']['id']} != requested {method_id}")
        if str(meta["school"]).upper() != want_school:
            raise ValidationError(f"{g}: school {meta['school']} != requested {want_school}")
        if meta["timezone"] != tz:
            raise ValidationError(f"{g}: timezone {meta['timezone']} != requested {tz}")
        times = {key: parse_time(e["timings"][api]) for api, key in PRAYERS}
        hij = e["date"]["hijri"]
        suffix = time_suffix(e["timings"]["Dhuhr"])
        off_s = offset_from_suffix(tz, year, suffix) if suffix else None
        off_z = utc_offset_at_noon(tz, d)
        rec = {"city": city["city"], "country": city["country"], "lat": lat, "lon": lon, "tz": tz,
               "date": d.isoformat(), "method": METHOD_ENUM.get(method_id, f"AlAdhan:{method_id}"),
               "method_id": method_id, "asr_school": school,
               "hijri_day": int(hij["day"]), "hijri_month_number": int(hij["month"]["number"]),
               "utc_offset": off_s if off_s is not None else off_z}
        if off_s is not None and off_s != off_z:
            rec["tz_note"] = f"AlAdhan time-zone abbreviation {suffix} implies UTC{off_s:+g}; local tzdata says UTC{off_z:+g}; abbreviation used"
        rec.update(times)
        rec["ramadan"] = (method_id == 4 and rec["hijri_month_number"] == 9)
        rec["high_lat_rule"] = LAT_ADJ_ENUM.get(meta.get("latitudeAdjustmentMethod"), "AngleBased")
        rec["quality"] = "degenerate" if is_degenerate(times) else "ok"
        rec["source"] = source
        records.append(rec)
    return records
