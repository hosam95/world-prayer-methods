"""Release export: one record per city with its authority, parameters, evidence and tier.

    python export.py 0.1.0        -> release/world-prayer-methods-<version>.json and .csv

Reads only the judged files (run `methods.py validate` first). Every parameter carries its provenance:
`stated` (a verified claim states it), `filled` (null in the answer, filled from verified primary claims, D-008),
`unsourced` (the agent's value with no verified claim, D-011). Fits of official timetables are evidence, never
parameters, and appear separately. See DECISIONS.md D-024.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive as A  # noqa: E402
import checks as K  # noqa: E402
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
        records.append({
            "city_id": cid, "city": corr.get("name") or c["city"], "city_note": corr.get("note"),
            "country": c["country"], "iso2": iso2, "lat": c["lat"], "lon": c["lon"], "tz": c["tz"],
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
    meta = {"name": "World Prayer Methods", "version": version, "generated_at_utc": M.now_utc(),
            "cities": len(recs), "by_tier": by_tier,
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
    cols = ["city_id", "city", "country", "iso2", "lat", "lon", "tz", "tier", "country_tier", "authority",
            "authority_scope"] + [k for k in PARAMS] + ["unsourced_parameters", "secondary_parameters", "evidence_urls", "needs_review",
                                                         "official_timetable_reproduced", "fit_fajr", "fit_isha", "city_note"]
    with open(base + ".csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in recs:
            p, fit = r["parameters"], r["official_timetable_fit"] or {}
            w.writerow({**{k: r[k] for k in cols if k in r},
                        **{k: (json.dumps(p[k]) if k == "offsets_min" and p.get(k) else p.get(k)) for k in PARAMS},
                        "unsourced_parameters": " ".join(k for k, v in r["parameter_provenance"].items() if v == "unsourced"),
                        "evidence_urls": " ".join(e["url"] for e in r["evidence"]),
                        "needs_review": "yes" if r["needs_review"] else "no",
                        "fit_fajr": fit.get("fajr_angle"), "fit_isha": fit.get("isha_angle"),
                        "secondary_parameters": " ".join(k for k, v in r["parameter_provenance"].items() if v == "stated_secondary"),
                        "official_timetable_reproduced": "yes" if fit.get("reproduced_within_2_min") and fit.get("source_is_authority_own") else "no"})
    print(f"wrote {base}.json and .csv: {len(recs)} cities, {by_tier}")


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else "dev")
