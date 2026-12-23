"""When to notify: the six mosque adhan times of any listed city on any date (D-138). Reference for apps.

    python events.py TR/istanbul 2027-01-15 [--ramadan] [--release world-prayer-methods-1.0.1.json]
                     [--polar NAME] [--set '{"parameters": {"fajr_angle": 15}, "minutes": {"asr": 3}}']

With --release the method is read from a release file and nothing else of the repository's data is used.

A city's method is the first of these that is complete, and the answer always says which one it was:
  model       its best-evidenced source's model, if it regenerates that source's table closely
  stated      the Fajr and Isha values stated for the city or by its source
  country     another source of the same country, named in data/defaults.json
  convention  a regional convention, or the method of a named nearby or related place, both in data/defaults.json: no
              evidence of local practice
On top come the source's high-latitude rule and the mosque's own adhan habits (data/adhan_rules.json). Polar days follow
a rule of data/polar_rules.json: the Muslim World League's unless the source prints its own (Tromsø) or the user picks
another (D-174). Every prayer always gets a time. A user can also change any other part of the method (`customise`).
"""
import argparse
import functools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adhan as A
import fit as F
import highlat as H
import methods as M
import norway
import praycalc as P

DEFAULTS = os.path.join(M.DATA, "defaults.json")
POLAR = os.path.join(M.DATA, "polar_rules.json")
ELEVATIONS = os.path.join(M.DATA, "elevations.json")
REFERENCE_LAT = 45
HIGH_LAT = 48            # above it an 18 degree dawn is missing on some summer nights
CLOSE = 4               # mean Fajr and Isha error, minutes, up to which a model that failed the 1-minute test is used
WHOLE_DAY = {**F.FORMULAS, "norway": norway}      # methods that give all six times, with their own polar rules
KEYS = ("fajr_angle", "isha_angle", "isha_interval_min", "asr_school", "offsets_min")


@functools.lru_cache(None)
def _data():
    return A.load(), M.read_json(DEFAULTS), M.load_cities()


@functools.lru_cache(None)
def _heights():
    return M.read_json(ELEVATIONS)["cities"]


@functools.lru_cache(None)
def polar_rules():
    return M.read_json(POLAR)


@functools.lru_cache(None)
def _country(iso2):
    return M.read_json(M.country_file(iso2)) or {}


def complete(p):
    return bool(p) and p.get("fajr_angle") is not None and (p.get("isha_angle") is not None
                                                           or p.get("isha_interval_min") is not None)


def usable(auth):
    """The source's model if it is complete and close to the source's table, or only stated."""
    m = (auth or {}).get("model") or {}
    if not complete(m.get("parameters")):
        return None
    per = (m.get("residuals") or {}).get("per_prayer") or {}
    if any((per.get(k) or {}).get("mean_abs", 0) > CLOSE for k in ("fajr", "isha")):
        return None
    return m["parameters"]


def measured(auth):
    """What an incomplete model does measure closely, to replace the convention's values (Bangladesh prints no Isha)."""
    m = (auth or {}).get("model") or {}
    p, per = m.get("parameters") or {}, (m.get("residuals") or {}).get("per_prayer") or {}
    close = {k for k, v in per.items() if v["mean_abs"] <= 1}
    out = {"offsets_min": {k: v for k, v in (p.get("offsets_min") or {}).items() if k in close}}
    if "fajr" in close:
        out["fajr_angle"] = p["fajr_angle"]
    if "asr" in close:
        out["asr_school"] = p["asr_school"]
    return out


@functools.lru_cache(None)
def resolve(city_id):
    """The method of a city with no gaps (D-163). `assumed` lists the values no source states: all of them for a
    convention, "asr_school" where it was blank, "high_latitude" where the angle-based rule is only our default."""
    r = _resolve(city_id)
    p, assumed = r["parameters"], []
    if r["basis"] == "convention":
        assumed = ["fajr", "isha"]
    if p.get("asr_school") is None:
        p = dict(p, asr_school="standard")      # what the engine always did with a blank; now it is written down
        assumed.append("asr_school")
    elif r["basis"] == "convention":
        assumed.append("asr_school")
    if p.get("horizon") == "elevation":          # sunrise and Maghrib as seen from the city's height (D-172)
        p = dict(p, elevation_m=_heights()[city_id]["m"])
    entry = _data()[1]["sources"].get(city_id.split("/")[0]) or {}
    if r["basis"] == "country":                 # values a printed table lacks, named in defaults.json (D-164)
        assumed += [k for k in entry.get("assumed") or [] if k not in assumed]
    c = _data()[2].get(city_id)
    if c and abs(c["lat"]) >= HIGH_LAT and not r["high_latitude"] and p.get("formula") not in WHOLE_DAY:
        assumed.append("high_latitude")
    return dict(r, parameters=p, assumed=assumed, polar="source" if _norway(r) else polar_rules()["default"])


def _resolve(city_id):
    """{basis, source, name, parameters, high_latitude, adhan} of a city. `source` is "ISO.id" or None."""
    rules, defaults, _ = _data()
    iso2 = city_id.split("/")[0]
    cdoc = _country(iso2)
    auths = (cdoc.get("script_judgment") or {}).get("authorities") or {}
    names = {a["id"]: a["name"] for a in (cdoc.get("qwen") or {}).get("authorities") or []}
    sj = (M.read_json(M.city_file(city_id)) or {}).get("script_judgment") or {}
    best = M.best_source(sj, cdoc)[0] or sj.get("authority_id")
    declared = rules["high_latitude"]

    def answer(basis, sid, params):
        key = f"{iso2}.{sid}" if sid else None
        return {"basis": basis, "source": key, "name": names.get(sid), "parameters": params,
                "high_latitude": declared.get(key), "adhan": A.rules_for(rules, key, city_id)}

    def method(sid):
        """A measured high-latitude rule carries its own angles, so the source's plain model need not be close."""
        hl = declared.get(f"{iso2}.{sid}")
        if not hl:
            return usable(auths.get(sid))
        own = ((auths.get(sid) or {}).get("model") or {}).get("parameters") or {}
        own = {**own, **(hl.get("parameters") or {})}
        return dict(own, fajr_angle=hl["fajr"]["angle"], isha_angle=hl["isha"]["angle"], isha_interval_min=None)

    own = defaults["city_sources"].get(city_id)     # a table of this city that outranks the best source (D-146)
    other = own or defaults["sources"].get(iso2)
    fitted = other and other.get("parameters")      # fitted to a table that the grader does not use for cities
    if method(best) and not (own or fitted and other["id"] == best):
        return answer("model", best, method(best))
    for p in () if own else (sj.get("parameters"), (auths.get(best) or {}).get("parameters")):   # own table first (D-166)
        if complete(p):
            return answer("stated", best, {k: p.get(k) for k in KEYS})
    if fitted:
        out = answer(other.get("basis", "country"), other["id"], (other.get("cities") or {}).get(city_id) or other["parameters"])
        # its own night rule (Paris), and the name of a body that the country file does not list yet
        return dict(out, name=other.get("name") or out["name"], high_latitude=other.get("high_latitude") or out["high_latitude"])
    if other and method(other["id"]):
        return answer("country", other["id"], method(other["id"]))
    like = defaults["like"].get(iso2)               # a place without a source that takes a named city's method (D-163)
    if like and like["city"] != city_id:
        r = _resolve(like["city"])
        p = r["parameters"] if like["offsets"] else dict(r["parameters"], offsets_min={})
        return dict(r, basis=like["basis"], parameters=p, adhan=A.rules_for(rules, None, city_id),
                    source=r["source"] if like["basis"] == "country" else None,
                    name=r["name"] if like["basis"] == "country" else f"{like['why']} ({r['name']})")
    name = next((c for c, isos in defaults["regions"].items() if iso2 in isos), defaults["default"])
    params = {k: defaults["conventions"][name].get(k) for k in KEYS}
    own = measured(auths.get(best))
    params.update(own, offsets_min={**(params["offsets_min"] or {}), **own["offsets_min"]})
    out = answer("convention", None, params)
    return dict(out, name=defaults["conventions"][name]["why"], adhan=A.rules_for(rules, f"{iso2}.{best}", city_id))


def _ramadan(params):
    """The model's Ramadan rule, if any: its dates are one year's, so the caller's flag decides."""
    return [dict(r, windows=[{"from": "0000", "to": "9999"}]) for r in params.get("seasonal") or []
            if "ramadan" in (r.get("name") or "").lower()]


def _without(hl, prayers):
    """High-latitude rules without those of some prayers, also inside below_lat."""
    if not hl or not prayers:
        return hl
    return {k: _without(v, prayers) if k == "below_lat" else v for k, v in hl.items() if k not in prayers}


def customise(r, user):
    """The method with a user's corrections. user: {"parameters": {...}, "high_latitude": {...} or null, "adhan": {...},
    "polar": name or rule} (all optional; "minutes" is applied by compute). A changed Fajr, Isha or Asr value replaces the
    city's special rules for that prayer, which would otherwise hide the change; the other prayers keep theirs (D-176)."""
    r, new = dict(r), (user or {}).get("parameters") or {}
    unknown = set(user or {}) - {"parameters", "high_latitude", "adhan", "polar", "minutes"}
    if unknown:
        raise ValueError(f"unknown settings: {sorted(unknown)}")
    if new:
        p, hl, adhan, own = dict(r["parameters"], **new), r["high_latitude"], dict(r["adhan"] or {}), []
        if new.get("isha_angle") is not None:
            p["isha_interval_min"] = None
        elif new.get("isha_interval_min") is not None:
            p["isha_angle"] = None
        for prayer, keys in (("fajr", ("fajr_angle",)), ("isha", ("isha_angle", "isha_interval_min")), ("asr", ("asr_school",))):
            if any(k in new for k in keys):
                adhan.pop(prayer, None)
                own.append(prayer)
                if prayer == "isha":
                    p["seasonal"] = []              # another Isha in Ramadan
        if (p.get("formula") or ((hl or {}).get("fajr") or {}).get("rule")) in WHOLE_DAY:
            r["own"] = own                          # start_times takes these from the angles, the rest from the formula
        else:
            hl = _without(hl, own)
        r.update(parameters=p, high_latitude=hl, adhan=adhan, changed=own)
    for k in ("high_latitude", "polar"):
        if k in (user or {}):
            r[k] = user[k]
    if "high_latitude" in (user or {}):
        r["parameters"] = dict(r["parameters"], formula=None)       # a whole-day formula would hide the rule
        r.pop("own", None)
        r["night"] = user["high_latitude"]
        r["changed"] = r.get("changed", []) + [k for k in ("fajr", "isha") if k in (r["night"] or {})]
    if (user or {}).get("adhan") is not None:
        r["adhan"] = {**(r["adhan"] or {}), **user["adhan"]}
    return r


def _norway(r):
    return ((r["high_latitude"] or {}).get("fajr") or {}).get("rule") == "norway"


def _span(day, lat, lon, tz):
    """Hours from sunrise to sunset, or None where one of them is missing."""
    t = P.compute(day, lat, lon, tz, {}, high_lat="none")
    return None if t["sunrise"] is None or t["maghrib"] is None else (t["maghrib"] - t["sunrise"]) % 1440 / 60


def polar_applies(rule, day, lat, lon, tz):
    """Does the polar rule replace the local times of this day? Always where the sun does not rise or set."""
    h = _span(day, lat, lon, tz)
    if h is None:
        return True
    if abs(lat) < rule.get("from_latitude", 0):
        return False
    return rule["when"] == "always" or rule["when"] == "day_length" and not rule["min_day_h"] <= h <= rule["max_day_h"]


def polar_times(rule, r, day, lat, lon, tz, ramadan):
    """The six times of a day on which the rule applies."""
    how, side = rule["method"], 1 if lat >= 0 else -1
    fixed = rule.get("latitude", REFERENCE_LAT)
    if how == "diyanet":
        t = dict(WHOLE_DAY["eurotakvim"].times(day, lat, lon, tz))
        t["sunset"] = t["maghrib"]
        if r.get("changed") and _span(day, lat, lon, tz) is not None:       # the user's own values, where the sun rises and sets (D-184)
            plain = dict(r, parameters=dict(r["parameters"], formula=None), high_latitude=r.get("night"))
            mine = start_times(plain, day, lat, lon, tz, ramadan) or {}
            t.update({k: mine[k] for k in r["changed"] if mine.get(k) is not None})
        return t
    if how == "nearest":            # towards the equator until every sign of the day exists
        need = {"fajr_angle": r["parameters"]["fajr_angle"], "isha_angle": r["parameters"].get("isha_angle") or 0.833}
        for x in range(int(abs(lat)), REFERENCE_LAT - 1, -1):
            if None not in P.compute(day, side * x, lon, tz, need, high_lat="none").values():
                break
        return start_times(r, day, side * x, lon, tz, ramadan)
    ref = start_times(r, day, side * fixed, lon, tz, ramadan)
    if how == "latitude":
        return ref
    if how != "mecca":
        raise ValueError(f"unknown polar method: {how}")
    local = P.compute(day, lat, lon, tz, {"fajr_angle": r["parameters"]["fajr_angle"]}, high_lat="none")["fajr"]
    if _span(day, lat, lon, tz) is not None:            # with the source's own rule for a missing dawn
        local = start_times(r, day, lat, lon, tz, ramadan)["fajr"]
    m = rule["mecca"]
    t = P.compute(day, m["lat"], m["lon"], m["tz"], dict(m["parameters"], **(m["ramadan"] if ramadan else {})), high_lat="none")
    start = ref["fajr"] if local is None else local
    out = {k: start + (t[k] - t["fajr"]) % 1440 for k in P.PRAYERS}
    return dict(out, sunset=out["maghrib"])


def _own_values(t, r, day, lat, lon, tz, ramadan):
    """Put the prayers whose value the user changed into the times of a whole-day formula."""
    if r.get("own"):
        plain = dict(r, parameters=dict(r["parameters"], formula=None), high_latitude=None)
        mine = start_times(plain, day, lat, lon, tz, ramadan) or {}
        t.update({k: mine.get(k) for k in r["own"]})


def start_times(r, day, lat, lon, tz, ramadan):
    """The source's printed prayer times: {prayer: minutes after midnight, unrounded}, plus "sunset"."""
    p, hl = r["parameters"], r["high_latitude"] or {}
    while abs(lat) < (hl.get("below_lat") or {}).get("lat", 0):
        hl = hl["below_lat"]
    whole = p.get("formula") or (hl.get("fajr") or {}).get("rule")
    if whole in WHOLE_DAY:
        out = dict(WHOLE_DAY[whole].times(day, lat, lon, tz))
        _own_values(out, r, day, lat, lon, tz, ramadan)
        out["sunset"] = P.compute(day, lat, lon, tz, {}, high_lat="none")["maghrib"]
        return out
    model = dict(p, seasonal=_ramadan(p) if ramadan else [])
    q = dict(F.params_for(model, day), elevation_m=p.get("elevation_m"))
    out = P.compute(day, lat, lon, tz, q)
    plain = P.compute(day, lat, lon, tz, {}, high_lat="none")
    if plain["sunrise"] is None or plain["maghrib"] is None:
        return None
    if None in (out["sunrise"], out["maghrib"]):        # the method's rougher sun misses a sunset next to the polar days (D-179)
        out = P.compute(day, lat, lon, tz, dict(q, sun_epoch=None, elevation_m=None))
    out["sunset"] = plain["maghrib"]
    for k in ("fajr", "isha"):
        rule = hl.get(k)
        if rule and rule["rule"] != "angle_based":
            g = H.gap(rule["rule"], rule.get("value"), (day, lat, lon, tz), rule["angle"], k)
            if g is not None:
                own = (p.get("offsets_min") or {}).get(k) or 0       # a user's rule keeps the city's minutes (D-181)
                g += rule["offset_min"] or 0 if "offset_min" in rule else -own if k == "fajr" else own
                out[k] = plain["sunrise"] - g if k == "fajr" else plain["maghrib"] + g
    return out


def events(city_id, day, ramadan=False, user=None):
    """{fajr, sunrise, dhuhr, asr, maghrib, isha} as HH:MM, with the basis and whether the day was estimated."""
    c, r = _data()[2][city_id], resolve(city_id)
    return {"city_id": city_id, "date": day, "basis": r["basis"], "source": r["source"], "name": r["name"],
            **compute(r, day, c["lat"], c["lon"], c["tz"], ramadan, user)}


def from_release(path, city_id, day, ramadan=False, user=None):
    """The same from a release file alone."""
    c = next(c for c in M.read_json(path)["cities"] if c["city_id"] == city_id)
    r = c["event_method"]
    return {"city_id": city_id, "date": day, "basis": r["basis"], "source": r["source"], "name": r["source_name"],
            **compute(r, day, c["lat"], c["lon"], c["tz"], ramadan, user)}


def compute(r, day, lat, lon, tz, ramadan=False, user=None):
    """The six times of a method: resolve(), or a release record's `event_method`. `user`: see customise. `estimated`
    says that the day does not follow the local sun alone."""
    r = customise(r, user)
    name = r.get("polar") or polar_rules()["default"]
    rule = name if isinstance(name, dict) else polar_rules()["rules"].get(name)
    if rule is None and name != "source":
        raise ValueError(f"unknown polar rule: {name}")
    own = _norway(r)            # the only source whose formula has polar days of its own
    if rule is None and not own:
        rule = polar_rules()["rules"][polar_rules()["default"]]
    args = (day, lat, lon, tz)
    estimated = bool(rule) and polar_applies(rule, *args)
    if estimated:
        t = polar_times(rule, dict(r, high_latitude=None) if own else r, *args, ramadan)
    elif rule and own:
        t = dict(norway.times(*args, polar=False), sunset=P.compute(*args, {}, high_lat="none")["maghrib"])
        _own_values(t, r, *args, ramadan)
    else:
        t = start_times(r, *args, ramadan)
    if any(t.get(k) is None for k in P.PRAYERS):        # an angle the sun does not reach: every prayer gets a time
        estimated = True
        ref = start_times(dict(r, high_latitude=None) if own else r, day, REFERENCE_LAT if lat >= 0 else -REFERENCE_LAT, lon, tz, ramadan)
        t = {k: ref[k] if v is None else v for k, v in t.items()}
    t = A.adjust(r["adhan"], t, day, ramadan)
    for k, v in ((user or {}).get("minutes") or {}).items():
        t[k] += v
    for a, b in (("dhuhr", "asr"), ("asr", "maghrib"), ("maghrib", "isha")):
        if (t[b] - t[a] + 720) % 1440 < 720:        # near the polar day or night a printed margin can outlast the gap (D-172)
            t[b] = t[a]
    mode = r["parameters"].get("rounding") or "nearest"
    return {"estimated": estimated, **{k: P.hhmm(F.round_minutes(t[k], mode) % 1440) for k in P.PRAYERS}}


def main(argv):
    p = argparse.ArgumentParser(description="The six mosque adhan times of a city on a date.")
    p.add_argument("city")
    p.add_argument("day")
    p.add_argument("--ramadan", action="store_true")
    p.add_argument("--release", help="read the method from this release file")
    p.add_argument("--polar", help="a rule of data/polar_rules.json")
    p.add_argument("--set", type=json.loads, default={}, help="JSON with the user's changes, see customise()")
    a = p.parse_args(argv)
    user = dict(a.set, **({"polar": a.polar} if a.polar else {}))
    args = (a.city, a.day, a.ramadan, user)
    print(json.dumps(from_release(a.release, *args) if a.release else events(*args), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
