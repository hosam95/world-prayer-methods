"""One timetable model fitted across many printed rows (plan 0.3.0 phase A step 3, D-038.2). Stdlib only.

A model describes a printed table: it regenerates the table's times, nothing more. It never decides a method,
and its values are labelled `fitted` unless a stated value reproduces the table equally well (`with_provenance`).

Rows: {"date": "YYYY-MM-DD", "lat", "lon", "tz", "city_id", and any of fajr, sunrise, dhuhr, asr, maghrib, isha as
"HH:MM"}. Rows may come from several cities; a prayer missing from a row is not compared.

The model:
    fajr_angle                      degrees (Fajr offset stays 0: the angle absorbs it)
    isha_angle or isha_interval_min an angle, or minutes after Maghrib (before Maghrib's offset)
    asr_school                      standard or hanafi
    offsets_min                     whole minutes on sunrise, dhuhr, asr and maghrib, |offset| <= MAX_OFFSET
    rounding                        nearest, up or down (how the table turns seconds into minutes)
    sun_epoch                       event (the sun's position at each time) or day_start (once per date,
                                    Diyanet's convention); a calculation convention, not a religious choice
    horizon                         sea_level, or elevation: sunrise and Maghrib use each row's cited
                                    `elevation_m` (D-043); tried only when rows carry one, sea_level on ties
    seasonal                        rules with date windows, applied on top (e.g. Ramadan Isha 120 min after
                                    Maghrib); given by the caller, never discovered, so the fit cannot invent one
    formula                         "eurotakvim": a published formula the source declares (data/formulas.json, D-134);
                                    nothing is fitted but the rounding
The high-latitude adjustment is praycalc's angle_based default, except under a formula.
"""
import math

import eurotakvim
import praycalc as P

PRAYERS = P.PRAYERS
ANGLES = [t / 10 for t in range(100, 221)]          # 10.0 .. 22.0 degrees
ISHA_INTERVALS = range(60, 151)                      # minutes after Maghrib
MAGHRIB_ANGLES = [t / 10 for t in range(10, 81)]    # 1.0 .. 8.0 deg below the horizon (D-044); offset preferred on ties
MAX_OFFSET = 10                                      # minutes; offsets are kept small (overfitting, plan risks)
OFFSET_PRAYERS = ("sunrise", "dhuhr", "asr", "maghrib")
ROUNDINGS = ("nearest", "up", "down")
HORIZONS = ("sea_level", "elevation")               # D-043; sea_level preferred on ties
SUN_EPOCHS = ("event", "day_start")                 # when the sun's position is taken (D-041); event preferred on ties
FORMULAS = {"eurotakvim": eurotakvim}
_BIAS = {"nearest": 0.0, "up": 0.5, "down": -0.5}   # mean shift of each rounding, for the least-squares tie-break


def round_minutes(m, mode):
    if mode == "up":
        return math.ceil(m - 1e-9)
    if mode == "down":
        return math.floor(m + 1e-9)
    return math.floor(m + 0.5)


def _wrap(d):
    return (d + 720) % 1440 - 720


def _official(row, prayer):
    v = row.get(prayer)
    return P.to_minutes(v) if v else None


def _in_window(day, rule):
    return any(w["from"] <= day <= w["to"] for w in rule.get("windows") or [])


def params_for(model, day):
    """praycalc parameters of the model on one date (seasonal rules applied)."""
    p = {"fajr_angle": model.get("fajr_angle"), "isha_angle": model.get("isha_angle"),
         "isha_interval_min": model.get("isha_interval_min"), "asr_school": model.get("asr_school"),
         "sun_epoch": model.get("sun_epoch"), "maghrib_angle": model.get("maghrib_angle"),
         "offsets_min": dict(model.get("offsets_min") or {})}
    for rule in model.get("seasonal") or []:
        if not _in_window(day, rule):
            continue
        if rule.get("isha_interval_min") is not None:
            p["isha_angle"], p["isha_interval_min"] = None, rule["isha_interval_min"]
        for k, v in (rule.get("offset_min") or {}).items():
            p["offsets_min"][k] = (p["offsets_min"].get(k) or 0) + v
    return p


def predict(model, row):
    """{prayer: minutes after midnight, rounded as the table rounds, or None}."""
    if model.get("formula"):
        c = FORMULAS[model["formula"]].times(row["date"], row["lat"], row["lon"], row["tz"])
        return {k: None if c[k] is None else round_minutes(c[k], model["rounding"]) % 1440 for k in PRAYERS}
    p = params_for(model, row["date"])
    if model.get("horizon") == "elevation":
        p["elevation_m"] = row.get("elevation_m")
    c = P.compute(row["date"], row["lat"], row["lon"], row["tz"], p)
    mode = model.get("rounding", "nearest")
    return {k: None if c[k] is None else round_minutes(c[k], mode) % 1440 for k in PRAYERS}


def residuals(model, rows):
    """Printed minus model, in minutes, per prayer: per row, worst and mean, per month and per city.
    worst is signed (the largest difference by size)."""
    per_row, cells = [], {}
    for r in rows:
        pr = predict(model, r)
        d = {}
        for k in PRAYERS:
            o = _official(r, k)
            if o is not None and pr[k] is not None:
                d[k] = _wrap(o - pr[k])
                for key in (("prayer", k), ("month", k, r["date"][:7]), ("city", k, r.get("city_id"))):
                    cells.setdefault(key, []).append(d[k])
        per_row.append({"date": r["date"], "city_id": r.get("city_id"), "diff": d})

    def summ(v):
        return {"n": len(v), "worst": max(v, key=abs), "mean_abs": round(sum(abs(x) for x in v) / len(v), 2)}
    out = {"per_prayer": {}, "per_month": {}, "per_city": {}, "rows": per_row}
    for key, v in sorted(cells.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        if key[0] == "prayer":
            out["per_prayer"][key[1]] = summ(v)
        elif key[0] == "month":
            out["per_month"].setdefault(key[1], {})[key[2]] = summ(v)
        else:
            out["per_city"].setdefault(key[1], {})[key[2]] = summ(v)
    allv = [x for k, v in cells.items() if k[0] == "prayer" for x in v]
    out["worst"] = max(allv, key=abs) if allv else None
    return out


def _score(pairs, mode, shift=0.0):
    """pairs: [(official minutes, model minutes unrounded)]. (worst |rounded diff|, mean squared continuous diff)."""
    worst, sq = 0, 0.0
    for o, m in pairs:
        worst = max(worst, abs(_wrap(o - round_minutes(m + shift, mode))))
        sq += (_wrap(o - m - shift) - _BIAS[mode]) ** 2
    return worst, sq / len(pairs)


def _best(candidates):
    """candidates: [(value, (worst, mse))] -> (value, worst) with the smallest worst, then the smallest mse."""
    v, s = min(candidates, key=lambda c: c[1])
    return v, s[0]


def _fit_base(rows, horizon=None):
    """Fit fajr, isha, asr, offsets, rounding and the sun epoch on rows outside seasonal windows. `horizon`
    fixes the height convention (out-of-sample tests use the full fit's, D-043)."""
    horizons = (horizon,) if horizon else HORIZONS if any(r.get("elevation_m") for r in rows) else HORIZONS[:1]
    fits = [_fit_epoch(rows, e, h) for e in SUN_EPOCHS for h in horizons]
    return min(fits, key=lambda f: f[0])[1]


def _fit_epoch(rows, epoch, horizon="sea_level"):
    """(score, model) with the sun's position taken at each event ("event") or once per date ("day_start"), and
    sunrise/Maghrib at sea level or at each row's cited elevation."""
    ep = {} if epoch == "event" else {"sun_epoch": epoch}

    def el(r):
        return {"elevation_m": r.get("elevation_m")} if horizon == "elevation" else {}
    base = {s: [P.compute(r["date"], r["lat"], r["lon"], r["tz"], dict(ep, asr_school=s, **el(r))) for r in rows]
            for s in ("standard", "hanafi")}
    by_angle = {a: [P.compute(r["date"], r["lat"], r["lon"], r["tz"], dict(ep, fajr_angle=a, isha_angle=a))
                    for r in rows] for a in ANGLES}

    class _Lazy(dict):
        def __missing__(self, a):
            self[a] = [P.compute(r["date"], r["lat"], r["lon"], r["tz"], dict(ep, maghrib_angle=a)) for r in rows]
            return self[a]
    by_mag = _Lazy()

    def pairs(prayer, comp):
        return [(_official(r, prayer), c[prayer]) for r, c in zip(rows, comp)
                if _official(r, prayer) is not None and c[prayer] is not None]

    best = None
    for mode in ROUNDINGS:
        m = {"rounding": mode, "offsets_min": {}, "fajr_angle": None, "isha_angle": None,
             "isha_interval_min": None, "asr_school": None, "sun_epoch": epoch, "horizon": horizon,
             "maghrib_angle": None}
        worst = {}
        cand = [(a, _score(pairs("fajr", by_angle[a]), mode)) for a in ANGLES if pairs("fajr", by_angle[a])]
        if cand:
            m["fajr_angle"], worst["fajr"] = _best(cand)
        for k in ("sunrise", "dhuhr", "maghrib"):
            pp = pairs(k, base["standard"])
            if pp:
                m["offsets_min"][k], worst[k] = _best([(o, _score(pp, mode, o)) for o in range(-MAX_OFFSET, MAX_OFFSET + 1)])
        if worst.get("maghrib", 0) > 1:   # Maghrib as a sun depression (Shia convention), tried only when needed
            cand = [(a, _score(pairs("maghrib", by_mag[a]), mode)) for a in MAGHRIB_ANGLES if pairs("maghrib", by_mag[a])]
            if cand:
                a, w = _best(cand)
                if w < worst["maghrib"]:
                    m["maghrib_angle"], m["offsets_min"]["maghrib"], worst["maghrib"] = a, 0, w
        asr = []
        for s in ("standard", "hanafi"):
            pp = pairs("asr", base[s])
            if pp:
                o, w = _best([(o, _score(pp, mode, o)) for o in range(-MAX_OFFSET, MAX_OFFSET + 1)])
                asr.append(((s, o), (w, _score(pp, mode, o)[1])))
        if asr:
            (m["asr_school"], m["offsets_min"]["asr"]), worst["asr"] = _best(asr)
        cand = [(("angle", a), _score(pairs("isha", by_angle[a]), mode)) for a in ANGLES if pairs("isha", by_angle[a])]
        ip = [(_official(r, "isha"), c["maghrib"]) for r, c in zip(rows, base["standard"])
              if _official(r, "isha") is not None and c["maghrib"] is not None]   # Maghrib before its offset
        if ip:
            cand += [(("interval", n), _score(ip, mode, n)) for n in ISHA_INTERVALS]
        if cand:
            (kind, val), worst["isha"] = _best(cand)
            m["isha_angle" if kind == "angle" else "isha_interval_min"] = val
        total = (max(worst.values()) if worst else 0, sum(worst.values()), epoch != "event", horizon != "sea_level")
        if best is None or total < best[0]:
            best = (total, m)
    return best


def _formula_model(rows, formula):
    """A published formula as a model: its own constants, with the rounding that fits best."""
    f = FORMULAS[formula]
    m = {"formula": formula, "fajr_angle": f.FAJR, "isha_angle": f.ISHA, "isha_interval_min": None,
         "asr_school": "standard", "offsets_min": dict(f.TEMKIN), "sun_epoch": "day_start", "horizon": "sea_level",
         "maghrib_angle": None}
    def key(mode):
        d = [abs(v) for x in residuals(dict(m, rounding=mode), rows)["rows"] for v in x["diff"].values()]
        return max(d), sum(d)
    return dict(m, rounding=min(ROUNDINGS, key=key))


def _place_key(r):
    return r.get("city_id") or f"{r['lat']:.3f},{r['lon']:.3f}"


def fit_model(rows, seasonal=None, formula=None):
    """Fit one model to rows from one or several cities. Seasonal rules (list of {"name", "windows":
    [{"from", "to"}], "isha_interval_min" or "offset_min": {prayer: n}}) are applied on top; a rule whose
    isha_interval_min is null gets the value fitted from the rows inside its windows.
    Returns {"model", "residuals", "rows", "cities", "months", "seasons", "out_of_sample"} or None."""
    rows = [r for r in rows if any(_official(r, k) is not None for k in PRAYERS)]
    if not rows:
        return None
    seasonal = [dict(s) for s in seasonal or []]
    plain = [r for r in rows if not any(_in_window(r["date"], s) for s in seasonal)] or rows
    model = _formula_model(plain, formula) if formula else _fit_base(plain)
    for rule in seasonal:
        inside = [r for r in rows if _in_window(r["date"], rule)]
        if "isha_interval_min" in rule and rule["isha_interval_min"] is None and inside:
            cand = []
            for n in ISHA_INTERVALS:
                trial = dict(model, seasonal=[dict(rule, isha_interval_min=n)])
                d = [abs(v) for x in residuals(trial, inside)["rows"] for k, v in x["diff"].items() if k == "isha"]
                if d:
                    cand.append((n, (max(d), sum(d) / len(d))))
            if cand:
                rule["isha_interval_min"] = min(cand, key=lambda c: c[1])[0]
                rule["fitted"] = True
    model["seasonal"] = seasonal
    model["high_latitude"] = formula or "angle_based (praycalc default)"
    places = sorted({_place_key(r) for r in rows})
    out = {"model": model, "residuals": residuals(model, rows), "rows": len(rows), "cities": places,
           "months": sorted({r["date"][:7] for r in rows}), "seasons": sorted({season(r["date"]) for r in rows}),
           "out_of_sample": []}
    if len(places) >= 2:
        out["out_of_sample"] = out_of_sample(rows, seasonal, model.get("horizon"), formula)
    return out


def out_of_sample(rows, seasonal=None, horizon=None, formula=None):
    """Fit on one city's rows, test on every other city's rows; one entry per training city. The horizon
    convention is the full fit's: one city at one height cannot tell the conventions apart (D-043)."""
    out = []
    for place in sorted({_place_key(r) for r in rows}):
        train = [r for r in rows if _place_key(r) == place]
        test = [r for r in rows if _place_key(r) != place]
        plain = [r for r in train if not any(_in_window(r["date"], s) for s in seasonal or [])] or train
        m = dict(_formula_model(plain, formula) if formula else _fit_base(plain, horizon), seasonal=seasonal or [])
        res = residuals(m, test)
        out.append({"train": place, "test_rows": len(test), "test_worst": res["worst"],
                    "per_prayer": {k: v["worst"] for k, v in res["per_prayer"].items()}})
    return out


def season(day):
    """Meteorological quarter of a date: DJF, MAM, JJA or SON (a spread measure for D-039, not a religious term)."""
    m = int(day[5:7])
    return ("DJF", "DJF", "MAM", "MAM", "MAM", "JJA", "JJA", "JJA", "SON", "SON", "SON", "DJF")[m - 1]


STATED_KEYS = ("fajr_angle", "isha_angle", "isha_interval_min", "asr_school", "offsets_min")


AFFECTS = {"fajr_angle": ("fajr",), "isha_angle": ("isha",), "isha_interval_min": ("isha",), "asr_school": ("asr",),
           "offsets_min": PRAYERS}


def with_provenance(fit, rows, stated, stated_by, tolerance):
    """Model values with provenance (plan step 5). A stated value replaces the fitted one when, with it, every
    prayer it affects stays within `tolerance` minutes of the table (or no worse than the fit itself); it then
    carries its stated provenance. Otherwise the fitted value stays, labelled `fitted`, and a flag records the
    disagreement (flagged, not downgraded).
    stated: {param: value}; stated_by: {param: stated_by_computer | stated_by_sanctioner | stated_secondary}.
    Returns (parameters, provenance, flags)."""
    model = dict(fit["model"])
    if model.get("formula"):                        # every value is the published formula's own
        return model, dict({k: "stated_by_formula" for k in STATED_KEYS if model.get(k) is not None}, rounding="fitted"), []
    prov = {k: "fitted" for k in STATED_KEYS if model.get(k) is not None}
    prov["rounding"] = "fitted"
    flags = []
    for k in STATED_KEYS:
        v = (stated or {}).get(k)
        if v is None or k not in (stated_by or {}):
            continue
        if k == "offsets_min":
            if not isinstance(v, dict):
                continue
            v = {p: v.get(p) or 0 for p in PRAYERS}
        trial = dict(model, **{k: v})
        if k == "isha_angle":
            trial["isha_interval_min"] = None
        if k == "isha_interval_min":
            trial["isha_angle"] = None
        now, then = residuals(model, rows)["per_prayer"], residuals(trial, rows)["per_prayer"]
        bad = {p: then[p]["worst"] for p in AFFECTS[k] if p in then
               and abs(then[p]["worst"]) > max(tolerance, abs((now.get(p) or {}).get("worst") or 0))}
        if bad:
            flags.append(f"stated {k} {v} disagrees with the table beyond {tolerance} min ({bad}); "
                         f"the fitted {model.get(k)} is used")
            continue
        if k in ("isha_angle", "isha_interval_min"):
            prov.pop("isha_interval_min" if k == "isha_angle" else "isha_angle", None)
        model, prov[k] = trial, stated_by[k]
    return model, prov, flags
