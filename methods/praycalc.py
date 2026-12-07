"""Prayer times from a method's parameters, for checking official timetables (T1). No network, stdlib only.

A port of the PrayTimes.org algorithm (Hamid Zarrabi-Zadeh, v2), the engine behind AlAdhan, with one pass of
refinement as AlAdhan uses. Parameters follow the checks.py schema (fajr_angle, isha_angle or isha_interval_min,
maghrib_angle or maghrib_interval_min, asr_school, offsets_min). Offsets are displayed time minus astronomical
time in minutes, so -7 on sunrise shows sunrise 7 minutes earlier. Times are rounded to the nearest minute
like PrayTimes. The calculator is checked against the sampled AlAdhan shards (tests/test_praycalc.py).
"""
import math
from datetime import date, datetime
from zoneinfo import ZoneInfo

RISE_SET_ANGLE = 0.833          # refraction + solar semi-diameter, sea level


def rise_set_angle(elevation_m=None):
    """Sun's depression at sunrise/sunset; an observer at height h metres sees 0.0347*sqrt(h) deg further
    (the PrayTimes/Meeus dip of the horizon). Used only when a table's place carries a cited elevation (D-043)."""
    return RISE_SET_ANGLE + (0.0347 * elevation_m ** 0.5 if elevation_m else 0)
PRAYERS = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")


def _dsin(d): return math.sin(math.radians(d))
def _dcos(d): return math.cos(math.radians(d))
def _dtan(d): return math.tan(math.radians(d))
def _darcsin(x): return math.degrees(math.asin(x))
def _darccos(x): return math.degrees(math.acos(x))
def _darctan2(y, x): return math.degrees(math.atan2(y, x))
def _darccot(x): return math.degrees(math.atan(1 / x))
def _fix(a, b): return a - b * math.floor(a / b)


def julian(y, m, d):
    if m <= 2:
        y, m = y - 1, m + 12
    a = math.floor(y / 100)
    b = 2 - a + math.floor(a / 4)
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + b - 1524.5


def sun_position(jd):
    """(declination degrees, equation of time hours)."""
    D = jd - 2451545.0
    g = _fix(357.529 + 0.98560028 * D, 360)
    q = _fix(280.459 + 0.98564736 * D, 360)
    L = _fix(q + 1.915 * _dsin(g) + 0.020 * _dsin(2 * g), 360)
    e = 23.439 - 0.00000036 * D
    ra = _fix(_darctan2(_dcos(e) * _dsin(L), _dcos(L)) / 15, 24)
    return _darcsin(_dsin(e) * _dsin(L)), q / 15 - ra


class _Day:
    def __init__(self, d, lat, lon):
        self.lat = lat
        self.jd = julian(d.year, d.month, d.day) - lon / (15 * 24)

    def mid_day(self, t):
        return _fix(12 - sun_position(self.jd + t)[1], 24)

    def sun_angle_time(self, angle, t, ccw=False):
        """Hours (local mean time) when the sun is `angle` degrees below the horizon; NaN if never."""
        decl = sun_position(self.jd + t)[0]
        noon = self.mid_day(t)
        x = (-_dsin(angle) - _dsin(decl) * _dsin(self.lat)) / (_dcos(decl) * _dcos(self.lat))
        if not -1 <= x <= 1:
            return float("nan")
        T = _darccos(x) / 15
        return noon - T if ccw else noon + T

    def asr_time(self, factor, t):
        decl = sun_position(self.jd + t)[0]
        angle = -_darccot(factor + _dtan(abs(self.lat - decl)))
        return self.sun_angle_time(angle, t)


def utc_offset_hours(d, tz):
    return ZoneInfo(tz).utcoffset(datetime(d.year, d.month, d.day, 12)).total_seconds() / 3600


def compute(d, lat, lon, tz, params, high_lat="angle_based"):
    """Times for one date as {prayer: minutes after local midnight (float, unrounded) or None}.

    params: checks.py parameter dict; optional sun_epoch "event" (default: the sun's position at each time) or
    "day_start" (once per date, as Diyanet computes). asr_school None means standard. high_lat: "angle_based" (AlAdhan's
    default) or "none". None means the time does not exist with these parameters (for example sunrise on a
    polar day); T1 checks only use dates where the official timetable has all six times.
    """
    if isinstance(d, str):
        d = date.fromisoformat(d)
    p = params or {}
    day = _Day(d, lat, lon)
    fajr_a = p.get("fajr_angle")
    isha_a = p.get("isha_angle")
    # initial guesses in hours, as PrayTimes; one refinement pass with day portions
    t = {"fajr": 5, "sunrise": 6, "dhuhr": 12, "asr": 13, "sunset": 18, "maghrib": 18, "isha": 18}
    t = {k: v / 24 for k, v in t.items()}
    if p.get("sun_epoch") == "day_start":   # the sun's position taken once per date, at day start (Diyanet, D-041)
        t = {k: (v if k == "dhuhr" else 0) for k, v in t.items()}
    factor = 2 if p.get("asr_school") == "hanafi" else 1
    rs = rise_set_angle(p.get("elevation_m"))
    raw = {
        "fajr": day.sun_angle_time(fajr_a, t["fajr"], ccw=True) if fajr_a is not None else float("nan"),
        "sunrise": day.sun_angle_time(rs, t["sunrise"], ccw=True),
        "dhuhr": day.mid_day(t["dhuhr"]),
        "asr": day.asr_time(factor, t["asr"]),
        "sunset": day.sun_angle_time(rs, t["sunset"]),
        "maghrib": (day.sun_angle_time(p["maghrib_angle"], t["maghrib"]) if p.get("maghrib_angle") is not None
                    else day.sun_angle_time(rs, t["maghrib"])),
        "isha": day.sun_angle_time(isha_a, t["isha"]) if isha_a is not None else float("nan"),
    }
    zone = utc_offset_hours(d, tz)
    for k in raw:
        raw[k] += zone - lon / 15
    no_night = math.isnan(raw["sunrise"]) or math.isnan(raw["sunset"])   # polar day or night: no reference
    if high_lat == "angle_based" and not no_night:
        night = _fix(raw["sunrise"] - raw["sunset"], 24)
        if fajr_a is not None:
            portion = fajr_a / 60 * night
            if math.isnan(raw["fajr"]) or _fix(raw["sunrise"] - raw["fajr"], 24) > portion:
                raw["fajr"] = raw["sunrise"] - portion
        if isha_a is not None:
            portion = isha_a / 60 * night
            if math.isnan(raw["isha"]) or _fix(raw["isha"] - raw["sunset"], 24) > portion:
                raw["isha"] = raw["sunset"] + portion
        if p.get("maghrib_angle") is not None:
            portion = p["maghrib_angle"] / 60 * night
            if math.isnan(raw["maghrib"]) or _fix(raw["maghrib"] - raw["sunset"], 24) > portion:
                raw["maghrib"] = raw["sunset"] + portion
    if p.get("maghrib_interval_min") is not None:
        raw["maghrib"] = raw["sunset"] + p["maghrib_interval_min"] / 60
    if p.get("isha_interval_min") is not None:
        raw["isha"] = raw["maghrib"] + p["isha_interval_min"] / 60
    offs = p.get("offsets_min") or {}
    out = {}
    for k in PRAYERS:
        v = raw[k] + (offs.get(k) or 0) / 60
        out[k] = None if math.isnan(v) else _fix(v, 24) * 60
    return out


def hhmm(minutes):
    """Rounded 'HH:MM' like PrayTimes (nearest minute)."""
    if minutes is None:
        return None
    m = int(math.floor(minutes + 0.5)) % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


def to_minutes(s):
    h, m = s.strip()[:5].split(":")
    return int(h) * 60 + int(m)


def diff_minutes(official, computed_min):
    """official 'HH:MM' minus computed (rounded), wrapped to [-720, 720)."""
    d = to_minutes(official) - to_minutes(hhmm(computed_min))
    return (d + 720) % 1440 - 720
