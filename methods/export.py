"""Release export: one record per city with its grade (standing x reproduction, model), authority, parameters,
evidence and tier.

    python export.py 0.1.0        -> release/world-prayer-methods-<version>.json and .csv

Reads only the judged files (run `methods.py validate` first). Every parameter carries its provenance:
`stated` (a verified claim states it), `filled` (null in the answer, filled from verified primary claims, D-008),
`unsourced` (the agent's value with no verified claim, D-011). Fits of official timetables are evidence, never
parameters, and appear separately. See DECISIONS.md D-024.

From 0.3.0 the headline is `grade` (A-D) = `standing` (S1-S4) x `reproduction` (R1-R4), with the `model` that
regenerates the source's table and the city's `timing_sources` (D-038, D-039, D-040; run `methods.py grade`
after `validate`). Tables themselves are never exported (D-038.4).
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive as A  # noqa: E402
import checks as K  # noqa: E402
import events as E  # noqa: E402
import methods as M  # noqa: E402

OUT = os.path.join(M.ROOT, "release")
PARAMS = ("fajr_angle", "isha_angle", "isha_interval_min", "maghrib_angle", "maghrib_interval_min",
          "asr_school", "high_latitude_rule", "offsets_min")


def provenance(params, country_auth, claims, authority_id):
    """Provenance per parameter that has a value (D-037): `stated_primary` when a verified claim from the
    authority's own source supports it, `stated_secondary` when only verified secondary claims (apps, blogs,
    aggregators, other bodies) do, `filled` (D-008), else `unsourced`."""
    filled = (country_auth or {}).get("parameters_filled") or {}
    mine = [c for c in claims if c.get("authority_id") == authority_id and c["status"] == "verified"]
    by_primary = {k for c in mine if c.get("source_type") == "primary" for k in c.get("supports") or []}
    by_any = {k for c in mine for k in c.get("supports") or []}
    out = {}
    for k in PARAMS:
        if (params or {}).get(k) is None:
            continue
        if k in filled:
            out[k] = "filled"
        elif k in by_primary:
            out[k] = "stated_primary"
        elif k in by_any:
            out[k] = "stated_secondary"
        else:
            out[k] = "unsourced"
    return out


def evidence(sj_claims, authority_id):
    """Verified claim URLs for the authority, primary first, without duplicates."""
    rows = [c for c in sj_claims if c.get("authority_id") == authority_id and c["status"] == "verified"]
    rows.sort(key=lambda c: c["source_type"] != "primary")
    seen, out = set(), []
    for c in rows:
        if c["source_url"] not in seen:
            seen.add(c["source_url"])
            out.append({"url": c["source_url"], "type": c["source_type"], "about": c.get("about"),
                        **(A.lookup(c["source_url"]) or {"archive_url": None, "archive_quotes_found": None})})
    return out


def fit_summary(iso2, authority_id):
    t = M.timetable_check(iso2, authority_id)
    if not t or not t.get("fit"):
        return None
    f = t["fit"]
    return {"city_id": t.get("city_id"), "source_url": t.get("source_url"),
            "source_is_authority_own": bool(t.get("source_is_authority_own")),
            "reproduced_within_2_min": bool(t.get("passed")),
            "fajr_angle": (f.get("fajr") or {}).get("angle"), "isha_angle": (f.get("isha_angle") or {}).get("angle"),
            "isha_after_maghrib_min": (f.get("isha_after_maghrib") or {}).get("minutes"),
            "asr_school": (f.get("asr") or {}).get("school"),
            "offsets_min": {k: (f.get(k) or {}).get("offset_min") for k in ("sunrise", "dhuhr", "maghrib")}}


def timing_sources_of(sj, csj, sources):
    """The city's timing sources with their grades: the one it follows, or every candidate in a divided city."""
    out = []
    for sid in sj.get("timing_source_ids") or []:
        src, a = sources.get(sid) or {}, (csj.get("authorities") or {}).get(sid) or {}
        out.append({"id": sid, "name": src.get("name") or (sj.get("authority_name") if sid.startswith("city:") else None),
                    "type": src.get("type"), "scope": src.get("scope") or ({"level": "city"} if sid.startswith("city:") else None),
                    "standing": a.get("standing"), "reproduction": a.get("reproduction"), "grade": a.get("grade"),
                    **{k: src.get(k) for k in ("valid_from", "valid_to", "superseded_by")}})
    return out


def q_divided(sj):
    """A divided or unknown city (S4 with several candidate sources) gets no single model."""
    return sj.get("standing") == "S4" and len(sj.get("timing_source_ids") or []) != 1


# what each `high_latitude` rule means: the minutes between Fajr and sunrise, or sunset and Isha (highlat.gap)
RULES = {
    "how": "each entry gives the gap in minutes between Fajr and the computed sunrise, or between the computed sunset and Isha, plus offset_min if present; it replaces fajr_angle, isha_angle and isha_interval_min. night = computed sunset to sunrise; a and the angle gap = minutes the sun needs to reach `angle` below the horizon. null = the interval if there is one, else the plain angle, at most angle/60 of the night. parameters inside it are already merged into event_method.parameters; table names the timetable the rule was checked against. below_lat: if the city's absolute latitude is under below_lat.lat, use the rules inside below_lat instead (repeat while there is one)",
    "angle": "the angle gap; the night may never reach it",
    "angle_based": "the angle gap, at most angle/60 of the night",
    "night_share": "the angle gap, at most value x night",
    "interval": "the angle gap, at most value minutes",
    "ref_share": "the angle gap; where the sun does not reach the angle, the share of the night that the angle has at latitude value on that date",
    "ref_share_cap": "as ref_share, also used as an upper limit",
    "moonsighting": "the angle gap, at most the Moonsighting Committee's seasonal minutes (value: null general, ahmer red or abyad white twilight); 1/7 of the night above latitude 55",
    "seasonal_curve": "value = [a0, c1, s1, c2, s2, ...]: a0 + sum of ck cos(kx) + sk sin(kx), x = 2 pi (days since 2026-01-01) / 365.2422; one number is a constant gap",
    "window": "value = seasons from..to (MMDD, both included). gap = [a, b, c]: a + b h + c h^2 with h = night minutes / 100. angle: that angle's gap, at most cap minutes, and Isha not after or Fajr not before the clock time until. Outside every season the plain angle applies",
    "eurotakvim": "the common European timetable of Diyanet; all six times come from methods/eurotakvim.py",
    "norway": "Norway's joint timetable; all six times come from methods/norway.py"}


# what each field of event_method.parameters and event_method.adhan means (events.compute)
FIELDS = {
    "order": "1 solar times from parameters; 2 high_latitude replaces Fajr and Isha; 3 polar rule; 4 adhan; 5 no prayer before the one it follows: Asr, Maghrib and Isha are at least the time before them; 6 rounding",
    "fajr_angle": "degrees of the sun below the horizon at Fajr", "isha_angle": "the same at Isha",
    "isha_interval_min": "minutes from Maghrib, before its offset is added, to Isha; used when there is no isha_angle",
    "maghrib_angle": "Maghrib is when the sun is this many degrees below the horizon, instead of at sunset; at most angle/60 of the night after sunset",
    "asr_school": "standard: shadow = object + noon shadow; hanafi: twice the object + noon shadow",
    "offsets_min": "minutes added to the computed time of each prayer named",
    "rounding": "to whole minutes: nearest (also when absent), up or down; of the final time",
    "sun_epoch": "day_start: the sun's declination and equation of time are taken once per date; event or absent: at each time",
    "horizon": "elevation: the sunrise and sunset angle is 0.833 + 0.0347 x sqrt(elevation_m) degrees; otherwise 0.833",
    "elevation_m": "the height for that, in metres (methods/data/elevations.json)",
    "seasonal": "only an entry with Ramadan in its name counts, and it applies in Ramadan as announced in the country, not on the dates in windows",
    "formula": "all six times come from a whole formula: eurotakvim = methods/eurotakvim.py",
    "high_latitude": "a note of the fit; compute with event_method.high_latitude. If that is null: where the angle gives a gap over angle/60 of the night, or none, use angle/60 of the night",
    "polar": "event_method.polar names the rule in polar_rules for days on which the sun does not rise or set, or that the rule counts as too short or long. A single time that is still missing comes from latitude 45 (north or south) on the same longitude and date",
    "adhan": "per prayer a list; the first entry whose `when` applies wins, and without one the time stands. fixed: clock time (Dhuhr never before its computed start). anchor + offset_min: minutes from another time of the day, before any adhan rule; sunset is the plain sunset. when: ramadan, outside_ramadan, from/to as MM-DD (both included, may cross the new year), weekday 1 Monday to 7 Sunday",
    "time_zone": "use time-zone data of 2026.5 or later: British Columbia, Alberta and Manitoba stopped changing their clocks (D-166)"}


def event_method(city_id):
    """What an app needs to compute this city's adhan times, as events.py resolves it, with its basis (D-138)."""
    r = E.resolve(city_id)
    return {"basis": r["basis"], "source": r["source"], "source_name": r["name"],
            "parameters": {k: v for k, v in r["parameters"].items() if v is not None},
            "high_latitude": r["high_latitude"], "adhan": r["adhan"], "assumed": r["assumed"], "polar": r["polar"]}


def build():
    cities, aladhan = M.load_cities(), M.load_aladhan()
    corrections = M.read_json(os.path.join(M.ROOT, "city_corrections.json"), {})
    records = []
    for cid, c in cities.items():
        iso2 = cid.split("/")[0]
        cdoc = M.read_json(M.country_file(iso2)) or {}
        doc = M.read_json(M.city_file(cid)) or {}
        csj, sj, oj = cdoc.get("script_judgment") or {}, doc.get("script_judgment") or {}, doc.get("overall_judgment") or {}
        aid = sj.get("authority_id")
        cauth = (csj.get("authorities") or {}).get(aid)
        q_auths = {x["id"]: x for x in (cdoc.get("qwen") or {}).get("authorities") or []}
        params = {k: v for k, v in (sj.get("parameters") or {}).items() if k in PARAMS}
        corr = corrections.get(cid) or {}
        sources = {x["id"]: x for x in (M.read_json(os.path.join(M.SOURCES_TIMING, f"{iso2}.json")) or {}).get("sources") or []}
        records.append({
            "city_id": cid, "city": corr.get("name") or c["city"], "city_note": corr.get("note"),
            "country": c["country"], "iso2": iso2, "lat": c["lat"], "lon": c["lon"], "tz": c["tz"],
            "standing": sj.get("standing"), "standing_reasons": sj.get("standing_reasons") or [],
            "reproduction": sj.get("reproduction"), "reproduction_reasons": sj.get("reproduction_reasons") or [],
            "grade": sj.get("grade"),
            "best_source": M.best_source(sj, cdoc)[0], "best_source_grade": M.best_source(sj, cdoc)[1],
            "event_method": event_method(cid),
            "model": (cauth or {}).get("model") if aid and not q_divided(sj) else None,
            "timing_sources": timing_sources_of(sj, csj, sources),
            "tier": sj.get("tier"), "tier_reasons": sj.get("reasons") or [],
            "country_tier": csj.get("country_tier"), "country_tier_reason": csj.get("country_tier_reason"),
            "authority_id": aid, "authority": sj.get("authority_name"),
            "authority_scope": (q_auths.get(aid) or {}).get("scope") if aid in q_auths else ("city" if aid else None),
            "parameters": params,
            "parameter_provenance": provenance(params, cauth, (csj.get("claims") or []) + (sj.get("claims") or []), aid),
            "evidence": evidence((csj.get("claims") or []) + (sj.get("claims") or []), aid) if aid else [],
            "official_timetable_fit": fit_summary(iso2, aid) if aid else None,
            "other_authorities": [{"id": k, "name": x["name"], "scope": x["scope"],
                                   "tier": ((csj.get("authorities") or {}).get(k) or {}).get("tier")}
                                  for k, x in q_auths.items() if k != aid],
            "needs_review": bool(oj.get("needs_human")), "flags": oj.get("flags") or [],
            "aladhan_default_not_evidence": M.aladhan_label(aladhan.get(cid)) or None,
        })
    return records


def write(version):
    recs = build()
    os.makedirs(OUT, exist_ok=True)
    by_tier = {t: sum(r["tier"] == t for r in recs) for t in ("T1", "T2", "T3", "T4")}
    by_grade = {g: sum(r["grade"] == g for r in recs) for g in K.GRADES}
    meta = {"name": "World Prayer Methods", "version": version, "generated_at_utc": M.now_utc(),
            "cities": len(recs), "by_grade": by_grade, "by_tier": by_tier,
            "headline": "grade = standing x reproduction (D-038, D-039); tier and parameter provenance stay as columns",
            "standing": {"S1": "the schedule is sanctioned (decree, fatwa, resolution naming it) and operational evidence shows it is used (unified adhan, state-run mosques)",
                         "S2": "a sanction or operational evidence, plus a usage claim from an independent source",
                         "S3": "a plausible producer with only self-description or reputation",
                         "S4": "no identified source, or several followed with no measure of their shares (divided city)"},
            "reproduction": {"R1": "a model regenerates the source's own table within 1 min (2 where the table rounds) at 2+ cities x 3+ seasons, validated out of sample",
                             "R2": "the same at one city over 3+ months",
                             "R3": "a stated method not checked against the table, a fit of fewer months, or a fit of a copy",
                             "R4": "no usable model"},
            "grades": {"A": "S1-S2 and R1-R2", "B": "S1-S2 and R3, or S3 and R1-R2", "C": "S3 and R3, or R4", "D": "S4"},
            "model": "parameters that regenerate the table, each with provenance stated_by_computer, stated_by_sanctioner, stated_secondary or fitted; fitted values are descriptions of the table, never stated values (D-038.2). Residuals are printed minus model in minutes. Column-to-event mapping and printed precautions are provisional (owner questions). Tables themselves are not redistributed (D-038.4).",
            "event_method": {"what": "the method to compute the city's adhan times with; methods/events.py is the reference implementation (D-138)",
                             "by_basis": {b: sum(r["event_method"]["basis"] == b for r in recs) for b in ("model", "stated", "country", "convention")},
                             "model": "the model of the city's best-evidenced source", "stated": "stated values, not checked against a table",
                             "country": "another source or table of the same country (methods/data/defaults.json)",
                             "convention": "a regional convention: NO evidence of what local mosques do; show it to users as unverified",
                             "assumed": "values that no source states for this city and that were filled in (D-163); high_latitude means the angle-based rule is used only as a default",
                             "fields": FIELDS,
                             "high_latitude": RULES,
                             "polar_rules": E.polar_rules(),
                             "user_settings": "what an app should let its user change, as events.customise does it: polar (another rule, or its numbers), parameters (fajr_angle, isha_angle or isha_interval_min, asr_school, offsets_min ...), high_latitude, adhan, and minutes added to single prayers at the end. A changed Fajr, Isha or Asr value replaces the special rules of that prayer in high_latitude and adhan, and its time in a whole-day formula; the other prayers keep theirs",
                             "adhan": "where mosques call at another time than the printed one; dated windows are the 2026-2027 season's and need a yearly check",
                             "best_source": "in a divided city (grade D), the best-evidenced of the candidate sources; not a claim that most mosques follow it"},
            "timing_sources": "the source the city follows, or every candidate source in a divided city, with its own grade and validity",
            "licence": "Data CC BY 4.0; quotes and third-party data keep their own terms (LICENSE)",
            "tiers": {"T1": "the authority's own published timetable is reproduced within 2 min by Fajr/Isha values the authority itself states (D-037)",
                      "T2": "every Fajr/Isha value stated by the authority itself (verified primary claim) and on two independent domains; apps and calculators do not count",
                      "T3": "weaker evidence: values stated only by secondary sources, one domain, or an incomplete method; see official_timetable_fit for cities whose official table the values reproduce",
                      "T4": "claims disagree, no Fajr/Isha parameters, or no national authority"},
            "provenance": {"stated_primary": "a verified quote from the authority's own source states the value",
                           "stated_secondary": "only verified secondary quotes (apps, blogs, aggregators, other bodies) state the value",
                           "filled": "null in the answer, filled from verified primary claims (D-008)",
                           "unsourced": "no verified claim states the value (D-011, D-024); the agent's answer only, do not rely on it"},
            "correction": "Releases 0.2.0 and 0.2.1 labelled T1 cities whose values were stated only by secondary sources as 'stated parameters'; corrected in 0.2.2 (D-037).",
            "warning": "Records practice with sources; issues no religious ruling. T3/T4 cities are uncertain.",
            "archive": "evidence links carry an Internet Archive snapshot (archive_url) and how many of the verified quotes were found in it (D-025)",
            "decisions": "DECISIONS.md"}
    base = os.path.join(OUT, f"world-prayer-methods-{version}")
    with open(base + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"meta": meta, "cities": recs}, f, ensure_ascii=False, indent=1)
    cols = ["city_id", "city", "country", "iso2", "lat", "lon", "tz", "grade", "standing", "reproduction",
            "model_fajr", "model_isha", "model_asr_school", "model_worst_residual_min", "model_fitted_parameters",
            "timing_source_ids", "best_source", "best_source_grade", "event_basis", "event_source", "event_fajr", "event_isha",
            "event_asr_school", "event_high_latitude_rule", "event_adhan_rule", "tier", "country_tier", "authority",
            "authority_scope"] + [k for k in PARAMS] + ["unsourced_parameters", "secondary_parameters", "evidence_urls", "needs_review",
                                                         "official_timetable_reproduced", "fit_fajr", "fit_isha", "city_note"]
    with open(base + ".csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in recs:
            p, fit = r["parameters"], r["official_timetable_fit"] or {}
            mp, mprov = (r["model"] or {}).get("parameters") or {}, (r["model"] or {}).get("provenance") or {}
            isha = mp.get("isha_angle") if mp.get("isha_angle") is not None else (
                f"{mp['isha_interval_min']} min" if mp.get("isha_interval_min") is not None else None)
            em = r["event_method"]
            ep, hl = em["parameters"], em["high_latitude"]
            w.writerow({**{k: r[k] for k in cols if k in r},
                        "event_basis": em["basis"], "event_source": em["source"], "event_fajr": ep.get("fajr_angle"),
                        "event_isha": ep.get("isha_angle") if ep.get("isha_angle") is not None else f"{ep.get('isha_interval_min')} min",
                        "event_asr_school": ep.get("asr_school"),
                        "event_high_latitude_rule": f"{hl['fajr']['rule']}/{hl['isha']['rule']}" if hl else None,
                        "event_adhan_rule": "yes" if em["adhan"] else "no",
                        **{k: (json.dumps(p[k]) if k == "offsets_min" and p.get(k) else p.get(k)) for k in PARAMS},
                        "unsourced_parameters": " ".join(k for k, v in r["parameter_provenance"].items() if v == "unsourced"),
                        "evidence_urls": " ".join(e["url"] for e in r["evidence"]),
                        "needs_review": "yes" if r["needs_review"] else "no",
                        "fit_fajr": fit.get("fajr_angle"), "fit_isha": fit.get("isha_angle"),
                        "model_fajr": mp.get("fajr_angle"), "model_isha": isha, "model_asr_school": mp.get("asr_school"),
                        "model_worst_residual_min": ((r["model"] or {}).get("residuals") or {}).get("worst"),
                        "model_fitted_parameters": " ".join(k for k, v in mprov.items() if v == "fitted"),
                        "timing_source_ids": " ".join(t["id"] for t in r["timing_sources"]),
                        "secondary_parameters": " ".join(k for k, v in r["parameter_provenance"].items() if v == "stated_secondary"),
                        "official_timetable_reproduced": "yes" if fit.get("reproduced_within_2_min") and fit.get("source_is_authority_own") else "no"})
    print(f"wrote {base}.json and .csv: {len(recs)} cities, {by_grade}, {by_tier}")


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else "dev")
