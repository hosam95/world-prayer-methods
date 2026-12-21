#!/usr/bin/env python3
"""
Layer-1 validation of each country's (and then each city's) prayer-time calculation method.

Qwen gathers sourced evidence in three small jobs (who the authorities are, then each authority's parameters,
then each city); these scripts check it and judge it. Nothing here decides a religious question: the output
sorts cities into "evidence is solid" and "the owner must look".

Stages (run in this order; each one is resumable):
    worklist --stage authority   data/work/authorities.jsonl, one record per country (wave 1 first)
    <batch run>                  node batch-run.mjs ... --out data/runs/authority     (see README)
    split --stage authority      -> data/countries/<ISO2>.json  parts.authority (schema-checked)
    worklist --stage params      data/work/params.jsonl, one record per authority found
    <batch run>                  ... --out data/runs/params
    split --stage params         -> parts.params.<id>; the merged `qwen` view appears when every authority has one
    worklist --stage city        data/work/cities.jsonl, one record per city of every complete country
    <batch run>                  ... --out data/runs/city
    split --stage city           -> data/cities/<ISO2>/<slug>.json
    fetch --go                 downloads every cited source page once (~1 request/s) into data/sources/
    validate                   quote checks, tiers, script_judgment and overall_judgment written into the files
    grade                      standing (S1-S4), reproduction (R1-R4), grade (A-D) and the fitted model, next to
                               each tier (0.3.0, D-038/D-039); creates data/sources_timing/<ISO2>.json when missing
    report                     data/city_certainty.csv and data/summary.json
    status                     progress of every stage

Qwen paused (2026-11-22): Claude subagents answer the jobs instead (prompts/agent_brief*.md), one round at a time:
    run --wave 2 --no-qwen     import subagent answers, fetch, rebuild worklists, judge, report, show what is pending
    batches --stage S --wave 2 data/work/batches/<S>.txt: the pending records split into one line per subagent

Usage examples:
    python methods.py worklist --stage authority
    python methods.py split --stage authority
    python methods.py fetch --go --max-calls 50
    python methods.py validate && python methods.py report
"""
import argparse, csv, glob, gzip, hashlib, html, json, os, re, sys, time
from datetime import datetime, timezone
from html.parser import HTMLParser

import checks as K
import fit as F

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "sampling"))
from sampler import city_id  # noqa: E402  (same ids as the sampled shards: "<ISO2>/<slug>")

CITY_FILE = os.path.join(ROOT, "major_cities.json")
ALADHAN_METHODS = os.path.join(ROOT, "sampling", "data", "city_methods.json")
SECONDARY = os.path.join(HERE, "secondary", "global_tables.json")
DATA = os.path.join(HERE, "data")
WORK = os.path.join(DATA, "work")
RUNS = os.path.join(DATA, "runs")
COUNTRIES = os.path.join(DATA, "countries")
CITIES = os.path.join(DATA, "cities")
SOURCES = os.path.join(DATA, "sources")
TIMETABLES = os.path.join(DATA, "timetables")
CITYGROUPS = os.path.join(DATA, "citygroups")
SOURCES_TIMING = os.path.join(DATA, "sources_timing")   # timing sources per country (0.3.0)
TABLES = os.path.join(TIMETABLES, "tables")              # multi-city tables, local only (D-038.4, .gitignore)
FORMULAS = os.path.join(DATA, "formulas.json")                  # published formulas that sources declare (D-134)
FETCH_LOG = os.path.join(SOURCES, "fetch_log.jsonl")

# Wave 1: Muslim-majority countries (rule D of the city list) plus the home countries of methods AlAdhan has
# and the module lacks (issue #6) that are not already in that set.
WAVE1_EXTRA = {"PT", "SG"}
USER_AGENT = "GamePause-SalahEvents-MethodValidation/1.0 (prayer-time method research; contact via github.com/hosam95/Game-Pause)"
# Sites that refuse USER_AGENT but serve curl's default agent (owner decision, issue #9). Fetched with curl and
# no -A, so they get curl's own agent; TLS verification is unchanged.
DEFAULT_UA_DOMAINS = {"wifaqululama.co.uk", "centralmosque.co.uk", "musthafadarimikaripur.com", "dawateislami.net"}
# Single files that refuse both agents above and that the owner allowed, once each, to fetch with a browser's
# agent string (D-160). Exact URLs, not domains; TLS verification is unchanged and no bot check is passed.
BROWSER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
BROWSER_UA_URLS = {"https://www.islam.gov.bh/wp-content/uploads/2021/01/taqweemdaftri.pdf"}
MIN_INTERVAL = 1.0           # seconds between any two fetches
MAX_BYTES = 15 * 1024 * 1024


def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic_write(path, data, binary=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb" if binary else "w", **({} if binary else {"encoding": "utf-8", "newline": "\n"})) as f:
        f.write(data)
    os.replace(tmp, path)


def write_json(path, obj):
    atomic_write(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def read_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


# ---------------------------------------------------------------- inputs

def load_cities():
    """All cities keyed by city id, in list order (duplicate ids keep the first, as the sampler does)."""
    out = {}
    for c in read_json(CITY_FILE):
        out.setdefault(city_id(c), c)
    return out


def load_aladhan():
    m = read_json(ALADHAN_METHODS)
    if m is None:
        raise SystemExit(f"{ALADHAN_METHODS} missing: run `python CityData/sampling/sampler.py resolve --go` first")
    return m


def aladhan_label(m):
    if not m:
        return "unknown"
    p = m.get("params") or {}
    return f"{m['method_name']} (Fajr {p.get('Fajr')}, Isha {p.get('Isha')})"


def by_country(cities):
    out = {}
    for cid, c in cities.items():
        out.setdefault(c["iso2"], []).append((cid, c))
    return out


def country_file(iso2):
    return os.path.join(COUNTRIES, f"{iso2}.json")


def city_file(cid):
    iso2, slug = cid.split("/", 1)
    return os.path.join(CITIES, iso2, f"{slug}.json")


def secondary_hints(country_name):
    """Region claims of the global method tables that name this country (secondary, unverified)."""
    reg = read_json(SECONDARY, {"tables": []})
    hints = []
    for t in reg["tables"]:
        for m in t["methods"]:
            if any(country_name.lower() == r.lower() for r in m.get("regions", [])):
                hints.append(f"{t['name']} ({t['url']}) lists \"{m['name']}\" for {country_name}: {m['params']}")
    return hints


# ---------------------------------------------------------------- worklist

STAGES = ("authority", "params", "timetable", "citygroup", "city")
WORK_FILES = {"authority": "authorities.jsonl", "params": "params.jsonl", "timetable": "timetables.jsonl",
              "citygroup": "citygroups.jsonl", "city": "cities.jsonl"}
GROUP_SIZE = 8            # cities per grouped check (same country, sorted by time zone and latitude)
EXCERPT_CHARS = 7000      # page text shown to Qwen for timetable extraction


def authority_line(x):
    where = x.get("regions") or x.get("cities") or []
    comm = f", community {x['community']}" if x.get("community") else ""
    return f"{x['id']}: {x['name']} [{x['type']}, scope {x['scope']}{': ' + ', '.join(where) if where else ''}{comm}]"


def timetable_url(doc, authority):
    """The authority's official timetable page: its own field, else the first timetable claim for it."""
    if authority.get("official_timetable_url"):
        return authority["official_timetable_url"]
    for c in doc["qwen"].get("claims") or []:
        if c.get("authority_id") == authority["id"] and c.get("about") == "timetable":
            return c["source_url"]
    return None


def timetable_candidates(doc, authority, judged):
    """Pages that may hold the authority's official timetable: its official timetable URL, then the pages of
    its verified primary "timetable" claims in the country and city answers (DECISIONS.md D-012)."""
    urls = [timetable_url(doc, authority)] + [
        c["source_url"] for c, v in judged
        if c.get("authority_id") == authority["id"] and c.get("about") == "timetable"
        and v["status"] == "verified" and K.effective_source_type(c, v) == "primary"]
    return list(dict.fromkeys(u for u in urls if u))


def timetable_excerpt(text, min_times=24):
    """The EXCERPT_CHARS window of the page text with the most HH:MM times, or None if it has too few."""
    digits = text.translate(K._DIGITS)          # one-for-one, so positions stay valid in `text`
    hits = [m.start() for m in re.finditer(r"(?<!\d)(?:[01]?\d|2[0-3])[:.][0-5]\d(?!\d)", digits)]
    if len(hits) < min_times:
        return None
    best, j = (0, 0), 0
    for i, h in enumerate(hits):
        while hits[j] < h - EXCERPT_CHARS:
            j += 1
        if i - j + 1 > best[0]:
            best = (i - j + 1, j)
    start = max(0, hits[best[1]] - 300)
    return re.sub(r"[ \t]*\n\s*", "\n", text[start:start + EXCERPT_CHARS])


def lat_note(c):
    return ("polar latitude" if abs(c["lat"]) >= K.POLAR else
            "high latitude: Fajr/Isha angles may not be reached in summer"
            if abs(c["lat"]) >= K.HIGH_LATITUDE else "none")


def country_summary(q):
    return "\n".join(f"- {authority_line(x)} parameters {json.dumps(x.get('parameters'), ensure_ascii=False)}"
                     for x in q["authorities"]) or "- none found"


def deep_reasons(cd, city, exception_note, country_confidence="high"):
    """Why a city needs its own single-city check after the grouped one ([] = it does not)."""
    why = []
    if cd is None:
        return ["no valid answer in its grouped check"]
    if cd.get("schema_errors"):
        return ["grouped answer had schema errors"]
    q = cd["qwen"]
    if q.get("differs_from_country"):
        why.append("grouped check: differs from the country")
    if q.get("edge_cases"):
        why.append(f"grouped check: edge cases {q['edge_cases']}")
    if q.get("applies") in ("unknown", "community_split", "city_specific"):
        why.append(f"grouped check: applies = {q['applies']}")
    if q["qwen_judgment"].get("contested"):
        why.append("grouped check: contested")
    # Low confidence alone only counts when the country itself is well evidenced: where the whole country lacks
    # evidence, the city inherits that gap and the country goes to the owner as a whole; a per-city search
    # cannot fill it. Real city edge cases (above and below) always trigger a deep check.
    if q["qwen_judgment"].get("confidence") == "low" and country_confidence in ("high", "medium"):
        why.append("grouped check: low confidence in a well-evidenced country")
    if abs(city["lat"]) >= K.HIGH_LATITUDE:
        why.append("high latitude")
    if exception_note:
        why.append("named as an exception by the country research")
    return why


def cmd_worklist(a):
    cities, aladhan = load_cities(), load_aladhan()
    groups = by_country(cities)
    if a.stage == "authority":
        wave1 = {c["iso2"] for c in cities.values() if "D:" in c["rules"]} | WAVE1_EXTRA
        recs = []
        for iso2, members in groups.items():
            name = members[0][1]["country"]
            defaults = {}
            for cid, _ in members:
                defaults.setdefault(aladhan_label(aladhan.get(cid)), []).append(cid)
            lines = [f"{cid} | {c['city']} | lat {c['lat']:.2f} | {c['tz']}" for cid, c in members]
            recs.append({
                "id": iso2, "iso2": iso2, "country": name, "wave": 1 if iso2 in wave1 else 2,
                "n_cities": len(members),
                "max_abs_lat": round(max(abs(c["lat"]) for _, c in members), 1),
                "city_lines": "\n".join(lines),
                "aladhan_defaults": "\n".join(f"- {k}: {len(v)} cities" for k, v in
                                              sorted(defaults.items(), key=lambda kv: -len(kv[1]))),
                "secondary_hints": "\n".join(f"- {h}" for h in secondary_hints(name)) or "- none",
            })
        recs.sort(key=lambda r: (r["wave"], -r["n_cities"], r["iso2"]))
        note = f"waves {({w: sum(1 for r in recs if r['wave'] == w) for w in (1, 2)})}"
    elif a.stage == "params":
        recs, skipped = [], 0
        order = {r["iso2"]: i for i, r in enumerate(read_jsonl(os.path.join(WORK, WORK_FILES["authority"])))}
        for iso2, members in groups.items():
            part = ((read_json(country_file(iso2)) or {}).get("parts") or {}).get("authority")
            if not part or part["schema_errors"]:
                skipped += 1
                continue
            auths = part["qwen"]["authorities"]
            name = members[0][1]["country"]
            for x in auths:
                recs.append({
                    "id": f"{iso2}.{x['id']}", "iso2": iso2, "country": name, "authority_id": x["id"],
                    "authority": authority_line(x), "authority_name_original": x.get("name_original") or "none",
                    "other_authorities": "\n".join(f"- {authority_line(y)}" for y in auths if y is not x) or "- none",
                    "official_timetable_url": x.get("official_timetable_url") or "none known",
                    "max_abs_lat": round(max(abs(c["lat"]) for _, c in members), 1),
                    "secondary_hints": "\n".join(f"- {h}" for h in secondary_hints(name)) or "- none",
                    "_order": order.get(iso2, 999),
                })
        recs.sort(key=lambda r: (r.pop("_order"), r["id"]))
        note = f"(countries without a valid authority answer: {skipped})"
    elif a.stage == "timetable":
        recs, notes = [], {"no url": 0, "no cached page with times": 0}
        order = {r["iso2"]: i for i, r in enumerate(read_jsonl(os.path.join(WORK, WORK_FILES["authority"])))}
        for iso2, members in groups.items():
            doc = read_json(country_file(iso2))
            if not doc or not doc.get("qwen") or doc.get("schema_errors"):
                continue
            judged = judge_claims((doc["qwen"].get("claims") or []) + city_evidence(doc))
            for x in doc["qwen"]["authorities"]:
                urls = timetable_candidates(doc, x, judged)
                url = excerpt = None
                for u in urls:
                    page = load_page(u)
                    if page and page["ok"] and timetable_excerpt(page["text"]) is not None:
                        url, excerpt = u, timetable_excerpt(page["text"])
                        break
                if excerpt is None:
                    notes["no url" if not urls else "no cached page with times"] += 1
                    continue
                recs.append({"id": f"{iso2}.{x['id']}", "iso2": iso2, "country": members[0][1]["country"],
                             "authority_id": x["id"], "authority": x["name"], "source_url": url,
                             "city_list": "\n".join(f"{cid} | {c['city']}" for cid, c in members),
                             "excerpt": excerpt, "_order": order.get(iso2, 999)})
        recs.sort(key=lambda r: (r.pop("_order"), r["id"]))
        note = f"(skipped: {notes})"
    elif a.stage == "citygroup":
        recs, skipped = [], 0
        for iso2, members in groups.items():
            doc = read_json(country_file(iso2))
            if not doc or not doc.get("qwen") or doc.get("schema_errors"):
                skipped += 1
                continue
            q = doc["qwen"]
            summary = country_summary(q)
            exc = {x["city_id"]: x.get("reason", "") for x in q.get("city_exceptions") or []}
            # --redo XX,YY: re-check every city of these countries after their authorities changed (D-026);
            # deep single-city checks are kept (split never overwrites them)
            redo = set(filter(None, (getattr(a, "redo", None) or "").split(",")))
            todo = sorted([(cid, c) for cid, c in members if not os.path.exists(city_file(cid))
                           or (iso2 in redo and (read_json(city_file(cid)) or {}).get("via") != "single")],
                          key=lambda m: (m[1]["tz"], -m[1]["lat"], m[0]))
            # number new groups after every group id already used for this country (stored groups and subagent
            # files), so a rebuilt worklist never reuses an id and overwrites an earlier group's answer
            used = [int(m.group(1)) for p in glob.glob(os.path.join(CITYGROUPS, f"{iso2}.g*.json"))
                    + glob.glob(os.path.join(RUNS, "claude", "citygroup", f"{iso2}.g*.json"))
                    if (m := re.search(r"\.g(\d+)\.json$", p))]
            first = max(used, default=0) + 1
            for g in range(0, len(todo), GROUP_SIZE):
                chunk = todo[g:g + GROUP_SIZE]
                recs.append({
                    "id": f"{iso2}.g{first + g // GROUP_SIZE:02d}", "iso2": iso2, "country": members[0][1]["country"],
                    "country_authorities": summary, "city_ids": [cid for cid, _ in chunk],
                    "city_lines": "\n".join(
                        f"{cid} | {c['city']} | {c['lat']:.2f}, {c['lon']:.2f} | {c['tz']} | {lat_note(c)} | "
                        f"{aladhan_label(aladhan.get(cid))} | {exc.get(cid) or 'none'}" for cid, c in chunk),
                })
        recs.sort(key=lambda r: r["id"])
        note = f"(countries not complete yet: {skipped})"
    else:
        # deep single-city checks: cities whose grouped answer needs a closer look, and grouped cities that got
        # no valid answer
        recs, skipped = [], 0
        group_done = {cid for gp in glob.glob(os.path.join(CITYGROUPS, "*.json")) for cid in read_json(gp)["city_ids"]}
        for iso2, members in groups.items():
            doc = read_json(country_file(iso2))
            if not doc or not doc.get("qwen") or doc.get("schema_errors"):
                skipped += 1
                continue
            q = doc["qwen"]
            summary = country_summary(q)
            exc = {x["city_id"]: x.get("reason", "") for x in q.get("city_exceptions") or []}
            for cid, c in members:
                cd = read_json(city_file(cid))
                if cd and cd.get("via") == "single":
                    continue
                if cd is None and cid not in group_done:
                    continue                      # waits for its grouped check
                why = deep_reasons(cd, c, exc.get(cid), q["qwen_judgment"]["confidence"])
                if not why:
                    continue
                recs.append({
                    "id": cid, "city_id": cid, "city": c["city"], "country": c["country"], "iso2": iso2,
                    "lat": c["lat"], "lon": c["lon"], "tz": c["tz"],
                    "aladhan_default": aladhan_label(aladhan.get(cid)),
                    "country_authorities": summary,
                    "country_exception_note": "; ".join([exc.get(cid) or "none"] + why),
                    "lat_note": lat_note(c),
                })
        recs.sort(key=lambda r: (r["iso2"], r["city_id"]))
        note = f"(countries not complete yet: {skipped})"
    path = os.path.join(WORK, WORK_FILES[a.stage])
    atomic_write(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
    print(f"{path}: {len(recs)} records {note}")


# ---------------------------------------------------------------- split

def merge_into(doc, city_ids):
    """Rebuild the merged `qwen` view of a country file from its parts; judgments reset when it changes."""
    part = doc["parts"].get("authority")
    merged, errors = None, []
    if part and not part["schema_errors"]:
        ok = {k: p["qwen"] for k, p in doc["parts"]["params"].items() if not p["schema_errors"]}
        merged = K.merge_country(part["qwen"], ok)
        if merged is not None:
            ids = {x["id"] for x in merged["authorities"]}
            seen = {K.claim_key(c) for c in merged["claims"]}
            for p in [part] + [doc["parts"]["params"][k] for k in ok]:
                for c in p.get("earlier_claims") or []:
                    if c.get("authority_id") in ids and K.claim_key(c) not in seen:
                        seen.add(K.claim_key(c))
                        merged["claims"].append(dict(c, from_earlier_run=True))
            errors = K.validate_country_answer(merged, doc["iso2"], city_ids)
    if merged != doc.get("qwen"):
        doc.update({"qwen": merged, "script_judgment": None, "overall_judgment": None})
    doc["schema_errors"] = errors
    doc["complete"] = merged is not None
    if not part or part["schema_errors"]:
        doc["waiting_for"] = ["authority"]
    else:
        doc["waiting_for"] = [f"params:{x['id']}" for x in part["qwen"]["authorities"]
                              if not doc["parts"]["params"].get(x["id"])
                              or doc["parts"]["params"][x["id"]]["schema_errors"]]


def cmd_split(a):
    run_dir = a.run or os.path.join(RUNS, a.stage)
    results = {}
    for r in read_jsonl(os.path.join(run_dir, "results.jsonl")):
        results[r["id"]] = r          # last result per id wins (re-runs append)
    cities = load_cities()
    groups = by_country(cities)
    work_records = {w["id"]: w for w in read_jsonl(os.path.join(WORK, WORK_FILES[a.stage]))}
    written, invalid_ids, failed = 0, [], 0
    for rid, r in sorted(results.items()):
        if not r.get("ok"):
            failed += 1
            continue
        K.normalize_answer(r["data"])
        meta = {"run": {"dir": os.path.relpath(run_dir, HERE), "attempts": r.get("attempts"),
                        "secs": r.get("secs"), "split_at_utc": now_utc()}}
        if a.stage == "citygroup":
            w = work_records.get(rid)
            if w is None:
                # the worklist was rebuilt since this group ran (its cities now have files); keep what was split
                if not os.path.exists(os.path.join(CITYGROUPS, f"{rid}.json")):
                    print(f"  {rid}: not in the current worklist and never split; skipped")
                continue
            gdoc = {"group_id": rid, "stage": "citygroup", **meta, "city_ids": w.get("city_ids", []),
                    "qwen": r["data"]}
            cdoc = read_json(country_file(rid.split(".")[0])) or {}
            auth_ids = [x["id"] for x in (cdoc.get("qwen") or {}).get("authorities", [])]
            answers = {x.get("city_id"): x for x in (r["data"].get("cities") or []) if isinstance(x, dict)}
            gdoc["missing"] = [cid for cid in gdoc["city_ids"] if cid not in answers]
            gdoc["unexpected"] = [cid for cid in answers if cid not in gdoc["city_ids"]]
            write_json(os.path.join(CITYGROUPS, f"{rid}.json"), gdoc)
            for cid in gdoc["city_ids"]:
                if cid not in answers:
                    continue
                old = read_json(city_file(cid))
                if old and (old.get("via") == "single" or old.get("qwen") == answers[cid]):
                    continue
                errors = K.validate_city_answer(answers[cid], cid, auth_ids, gdoc["city_ids"] + [c for c, _ in groups.get(cid[:2], [])])
                write_json(city_file(cid), {
                    "city_id": cid, "city": cities[cid]["city"] if cid in cities else None, "stage": "city",
                    "via": "citygroup", **meta, "group": rid, "schema_errors": errors, "qwen": answers[cid],
                    "earlier_claims": K.carry_claims(old, answers[cid]),
                    "script_judgment": None, "overall_judgment": None})
                written += 1
                if errors:
                    invalid_ids.append(cid)
            continue
        if a.stage == "city":
            cdoc = read_json(country_file(rid.split("/")[0])) or {}
            auth_ids = [x["id"] for x in (cdoc.get("qwen") or {}).get("authorities", [])]
            errors = K.validate_city_answer(r["data"], rid, auth_ids, [c for c, _ in groups.get(rid[:2], [])])
            path, old = city_file(rid), read_json(city_file(rid))
            if old and old.get("qwen") == r["data"]:
                continue
            doc = {"city_id": rid, "city": cities[rid]["city"] if rid in cities else None, "stage": "city",
                   "via": "single", **meta, "schema_errors": errors, "qwen": r["data"],
                   "earlier_claims": K.carry_claims(old, r["data"]),
                   "script_judgment": None, "overall_judgment": None}
        else:
            iso2 = rid.split(".")[0]
            city_ids = [cid for cid, _ in groups.get(iso2, [])]
            path = country_file(iso2)
            doc = read_json(path) or {"iso2": iso2, "country": groups[iso2][0][1]["country"] if iso2 in groups else None,
                                      "parts": {"authority": None, "params": {}}}
            if a.stage == "timetable":
                aid = rid.split(".", 1)[1]
                errors = K.validate_timetable_answer(r["data"], city_ids)
                tt = doc["parts"].setdefault("timetable", {})
                if tt.get(aid) and tt[aid]["qwen"] == r["data"]:
                    continue
                tt[aid] = {**meta, "schema_errors": errors, "qwen": r["data"]}
                write_json(path, doc)
                written += 1
                if errors:
                    invalid_ids.append(rid)
                continue
            if a.stage == "authority":
                errors = K.validate_country_answer(r["data"], iso2, city_ids, require_params=False)
                if doc["parts"]["authority"] and doc["parts"]["authority"]["qwen"] == r["data"]:
                    continue
                doc["parts"]["authority"] = {**meta, "schema_errors": errors, "qwen": r["data"],
                                             "earlier_claims": K.carry_claims(doc["parts"]["authority"], r["data"])}
            else:
                aid = rid.split(".", 1)[1]
                errors = K.validate_params_answer(r["data"], aid)
                old = doc["parts"]["params"].get(aid)
                if old and old["qwen"] == r["data"]:
                    continue
                doc["parts"]["params"][aid] = {**meta, "schema_errors": errors, "qwen": r["data"],
                                               "earlier_claims": K.carry_claims(old, r["data"])}
            merge_into(doc, city_ids)
            errors = errors or doc["schema_errors"]
        write_json(path, doc)
        written += 1
        if errors:
            invalid_ids.append(rid)
    print(f"{a.stage}: {len(results)} results, {written} files written, {len(invalid_ids)} with schema errors, "
          f"{failed} failed runs")
    if invalid_ids:
        print("re-run the invalid ones with:  --only " + ",".join(invalid_ids))


# ---------------------------------------------------------------- fetch

class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template"}
    BLOCK = {"p", "div", "br", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article",
             "table", "ul", "ol", "header", "footer", "dd", "dt"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag == "meta":                  # search snippets (and Qwen's quotes) often come from these
            d = dict(attrs)
            if (d.get("name") or d.get("property") or "").lower() in ("description", "og:description", "og:title"):
                self.out.append("\n" + (d.get("content") or "") + "\n")
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(s):
    p = _Text()
    p.feed(s)
    return html.unescape(re.sub(r"[ \t]+", " ", "".join(p.out)))


def pdf_to_text(body):
    try:
        import pypdf
    except ImportError:
        return None, "PDF text extraction unavailable (pypdf not installed)"
    import io
    try:
        r = pypdf.PdfReader(io.BytesIO(body))
        return "\n".join((pg.extract_text() or "") for pg in r.pages[:200]), None
    except Exception as e:  # malformed PDFs are common; the claim becomes "unreadable"
        return None, f"PDF parse error: {e}"


_XLSX_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _xlsx_time_fmt(fmt):
    """True if a custom number format code prints a time or date."""
    code = re.sub(r'"[^"]*"', "", fmt)          # quoted literals and [h]:-style options are not letters here
    code = re.sub(r"\[[^\]]*\]", "", code)
    return "h" in code or "s" in code or "d" in code or "y" in code or ("m" in code and "h" in code)


def _xlsx_format_cell(serial_text, fmt):
    """Excel serial (1900 date system) -> "YYYY-MM-DD" and/or "H:MM" for a date/time format, else None."""
    serial = float(serial_text)
    from datetime import timedelta
    date_part = time_part = None
    has_date = "d" in fmt or "y" in fmt
    has_time = "h" in fmt or ("s" in fmt and not has_date)
    whole = int(serial)
    frac = serial - whole
    if has_date and whole > 0:
        date_part = (datetime(1899, 12, 30) + timedelta(days=whole)).strftime("%Y-%m-%d")
    if has_time:
        minutes = round(frac * 1440)
        time_part = f"{minutes // 60}:{minutes % 60:02d}"
    if date_part and time_part:
        return f"{date_part} {time_part}"
    return date_part or time_part or None


def xlsx_to_text(body):
    """Text of an .xlsx workbook: one line per row, cell values in column order separated by a single space."""
    import io
    import zipfile
    import xml.etree.ElementTree as ET
    try:
        z = zipfile.ZipFile(io.BytesIO(body))
    except Exception as e:  # corrupt or not really an xlsx; the claim becomes "unreadable"
        return None, f"xlsx parse error: {e}"
    try:
        names = set(z.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(f"{_XLSX_NS}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{_XLSX_NS}t")))
        # cellXfs entries in order: cell style index -> number format code
        fmt_codes = []
        if "xl/styles.xml" in names:
            sroot = ET.fromstring(z.read("xl/styles.xml"))
            custom = {nf.get("numFmtId"): nf.get("formatCode") or "" for nf in sroot.iter(f"{_XLSX_NS}numFmt")}
            builtin = {"14": "m/d/yyyy", "15": "d-mmm-yy", "16": "d-mmm", "17": "mmm-yy", "18": "h:mm AM/PM",
                       "19": "h:mm:ss AM/PM", "20": "h:mm", "21": "h:mm:ss", "22": "m/d/yyyy h:mm",
                       "45": "mm:ss", "46": "h:mm:ss", "47": "mm:ss.0"}
            cellxfs = sroot.find(f"{_XLSX_NS}cellXfs")
            for xf in (cellxfs if cellxfs is not None else []):
                nid = xf.get("numFmtId") or "0"
                fmt_codes.append(custom.get(nid) or builtin.get(nid) or "")

        # sheets in workbook order
        sheets = []
        if "xl/workbook.xml" in names:
            rels = {}
            if "xl/_rels/workbook.xml.rels" in names:
                for rel in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")):
                    rels[rel.get("Id")] = rel.get("Target") or ""
            wroot = ET.fromstring(z.read("xl/workbook.xml"))
            for sh in wroot.iter(f"{_XLSX_NS}sheet"):
                rid = "".join(v for k, v in sh.attrib.items() if k.endswith("}id"))
                target = rels.get(rid, "")
                if target:
                    target = target.lstrip("/")
                    if not target.startswith("xl/"):
                        target = "xl/" + target
                sheets.append(target if target in names else "")
        sheets = [s for s in sheets if s] or sorted(n for n in names
                                                    if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))

        lines = []
        for sheet in sheets:
            root = ET.fromstring(z.read(sheet))
            for row in root.iter(f"{_XLSX_NS}row"):
                cells = []
                for c in row.findall(f"{_XLSX_NS}c"):
                    ref = c.get("r") or ""
                    col = re.match(r"([A-Z]+)", ref)
                    t = c.get("t") or ""
                    v = c.find(f"{_XLSX_NS}v")
                    val = None
                    if t == "s" and v is not None:
                        idx = int(v.text or "0")
                        val = shared[idx] if 0 <= idx < len(shared) else ""
                    elif t == "inlineStr":
                        is_el = c.find(f"{_XLSX_NS}is")
                        val = "".join(x.text or "" for x in (is_el.iter(f"{_XLSX_NS}t") if is_el is not None else []))
                    elif t in ("b", "e"):
                        val = (v.text or "") if v is not None else ""
                    elif v is not None:
                        raw = v.text or ""
                        s_attr = c.get("s")
                        fmt = fmt_codes[int(s_attr)] if s_attr and s_attr.isdigit() and int(s_attr) < len(fmt_codes) else ""
                        if fmt and _xlsx_time_fmt(fmt):
                            conv = _xlsx_format_cell(raw, fmt)
                            val = conv if conv is not None else (raw[:-2] if raw.endswith(".0") else raw)
                        else:
                            val = raw[:-2] if raw.endswith(".0") else raw
                    if val:
                        cells.append((len(col.group(1)) if col else 0, ref, val))
                if cells:
                    def _order(item):
                        letters, ref, _ = item
                        idx = 0
                        for ch in re.sub(r"\d", "", ref):
                            idx = idx * 26 + (ord(ch) - 64)
                        return (idx, item[1])
                    lines.append(" ".join(v for _, _, v in sorted(cells, key=_order)))
        return "\n".join(lines), None
    except Exception as e:
        return None, f"xlsx parse error: {e}"


def source_key(url):
    return hashlib.sha1(url.strip().encode("utf-8")).hexdigest()[:16]


def source_meta_path(url):
    return os.path.join(SOURCES, "meta", source_key(url) + ".json")


def load_page(url):
    """Cached page for checks.verify_claim: None if never fetched."""
    meta = read_json(source_meta_path(url))
    if meta is None:
        return None
    text = ""
    if meta.get("text_file") and os.path.exists(os.path.join(DATA, meta["text_file"])):
        with open(os.path.join(DATA, meta["text_file"]), encoding="utf-8") as f:
            text = f.read()
    raw = None
    if meta.get("ok") and str(meta.get("raw_file", "")).endswith(".html.gz"):
        try:   # the authority's own page source: settings in inline scripts, attributes (checked as a fallback)
            body = gzip.decompress(open(os.path.join(DATA, meta["raw_file"]), "rb").read())
            raw = html.unescape(body.decode("utf-8", errors="replace"))
        except OSError:
            raw = None
    return {"ok": meta.get("ok", False), "text": text, "error": meta.get("error"), "raw": raw}


def doc_answers(doc):
    """(record id, Qwen answer, earlier claims) for every schema-valid answer stored in a country or city file
    (a grouped city check contributes only its findings; its per-city answers live in the city files)."""
    if doc.get("stage") == "citygroup":
        return [(doc["group_id"], {"claims": [], "findings": doc["qwen"].get("findings")}, [])]
    if doc.get("stage") == "city":
        return [] if doc.get("schema_errors") else [(doc["city_id"], doc["qwen"], doc.get("earlier_claims") or [])]
    parts = doc.get("parts") or {}
    out = []
    a = parts.get("authority")
    if a and not a["schema_errors"]:
        out.append((doc["iso2"], a["qwen"], a.get("earlier_claims") or []))
    for k, p in sorted((parts.get("params") or {}).items()):
        if not p["schema_errors"]:
            out.append((f"{doc['iso2']}.{k}", p["qwen"], p.get("earlier_claims") or []))
    return out


def all_docs():
    for path in sorted(glob.glob(os.path.join(COUNTRIES, "*.json")) + glob.glob(os.path.join(CITIES, "*", "*.json"))
                       + glob.glob(os.path.join(CITYGROUPS, "*.json"))):
        yield path, read_json(path)


def all_claims():
    """(file path, claim, finding or timetable page) for everything with a source_url in every valid answer."""
    for path, doc in all_docs():
        for _, q, earlier in doc_answers(doc):
            for c in (q.get("claims") or []) + earlier + K.check_findings(q.get("findings"))[0]:
                yield path, c
            for x in q.get("authorities") or []:
                if x.get("official_timetable_url"):
                    yield path, {"source_url": x["official_timetable_url"]}
    for path in sorted(glob.glob(os.path.join(SOURCES_TIMING, "*.json"))):   # claims under timing-source roles
        for src in (read_json(path) or {}).get("sources") or []:
            for c in role_claims(src):
                yield path, c


def _get_requests(session, url):
    r = session.get(url, timeout=(20, 120), stream=True, allow_redirects=True)
    body = r.raw.read(MAX_BYTES + 1, decode_content=True)
    enc = r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else None
    if enc is None and not body[:5] == b"%PDF-":
        import charset_normalizer  # ships with requests
        enc = (charset_normalizer.from_bytes(body[:200_000]).best() or type("x", (), {"encoding": "utf-8"})).encoding
    return {"final_url": r.url, "http_status": r.status_code, "content_type": r.headers.get("Content-Type", ""),
            "body": body, "encoding": enc, "via": "requests"}


def _get_curl(url, own_agent=True, agent_string=None):
    """Fallback for TLS failures: Windows curl uses Schannel, which validates against the Windows store and
    fetches missing intermediate certificates (many government sites omit them). Verification stays on."""
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "body")
        agent = ["-A", agent_string] if agent_string else ["-A", USER_AGENT] if own_agent else []
        p = subprocess.run(["curl.exe", "-sS", "-L", "--max-time", "180", "--max-filesize", str(MAX_BYTES + 1),
                            *agent, "-H", "Accept-Language: en,ar;q=0.8,*;q=0.5", "-o", out,
                            "-w", "%{http_code}\t%{content_type}\t%{url_effective}", url],
                           capture_output=True, text=True, timeout=200)
        if p.returncode != 0:
            raise RuntimeError(f"curl exit {p.returncode}: {p.stderr.strip()[:200]}")
        status, ctype, final = (p.stdout.split("	") + ["", "", ""])[:3]
        with open(out, "rb") as f:
            body = f.read()
    m = re.search(r"charset=([\w-]+)", ctype, re.I)
    return {"final_url": final, "http_status": int(status or 0), "content_type": ctype, "body": body,
            "encoding": m.group(1) if m else "utf-8", "via": "curl-schannel"}


def fetch_one(session, url):
    meta = {"url": url, "key": source_key(url), "retrieved_at_utc": now_utc(), "ok": False, "error": None}
    try:
        try:
            if url in BROWSER_UA_URLS:
                got = _get_curl(url, agent_string=BROWSER_AGENT)
            elif K.registrable_domain(url) in DEFAULT_UA_DOMAINS:
                got = _get_curl(url, own_agent=False)
            else:
                got = _get_requests(session, url)
        except Exception as e:
            if "SSL" not in type(e).__name__ and "CERTIFICATE" not in str(e):
                raise
            got = _get_curl(url)
        body = got.pop("body")
        enc = got.pop("encoding")
        meta.update(got)
        meta.update({"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()})
        if len(body) > MAX_BYTES:
            meta["error"] = "larger than 15 MB; not stored"
            return meta
        ctype = meta["content_type"].lower()
        if "pdf" in ctype or body[:5] == b"%PDF-":
            ext = "pdf"
        elif ("spreadsheetml" in ctype or "officedocument.spreadsheet" in ctype
              or (body[:2] == b"PK" and url.split("?")[0].split("#")[0].lower().endswith(".xlsx"))):
            ext = "xlsx"
        else:
            ext = "html"
        raw_rel = f"sources/raw/{meta['key']}.{ext}.gz"
        atomic_write(os.path.join(DATA, raw_rel), gzip.compress(body), binary=True)
        meta["raw_file"] = raw_rel
        if meta["http_status"] >= 400:
            meta["error"] = f"HTTP {meta['http_status']}"
            return meta
        if ext == "pdf":
            text, err = pdf_to_text(body)
        elif ext == "xlsx":
            text, err = xlsx_to_text(body)
        else:
            text, err = html_to_text(body.decode(enc or "utf-8", errors="replace")), None
        if text is None:
            meta["error"] = err
            return meta
        text_rel = f"sources/text/{meta['key']}.txt"
        atomic_write(os.path.join(DATA, text_rel), text)
        meta.update({"text_file": text_rel, "text_chars": len(text), "ok": True})
    except Exception as e:  # network errors: recorded, the claim stays unreadable until a later fetch
        meta["error"] = f"{type(e).__name__}: {e}"[:300]
    return meta


def table_page_urls():
    """Pages of the text tables in data/timetables/tables/: their rows are checked against these pages (D-041)."""
    out = []
    for path in sorted(glob.glob(os.path.join(TABLES, "*.json"))):
        t = read_json(path) or {}
        for e in (t.get("elevations") or {}).values():   # cited elevations (D-043)
            if e.get("source_url") and e["source_url"] not in out:
                out.append(e["source_url"])
        if (t.get("transcription") or "text") != "text":
            continue
        for r in t.get("rows") or []:
            u = r.get("source_url") or t.get("source_url")
            if u and u not in out:
                out.append(u)
    return out


def transient_failure(meta):
    """A failed fetch worth repeating: the server was overloaded or the connection broke (429, 5xx, timeout, reset).
    A refusal (401, 403) or a missing page is an answer, so it is not asked again (D-131)."""
    if meta.get("ok"):
        return False
    status = meta.get("http_status")
    if status:
        return status == 429 or status >= 500
    return bool(re.search(r"Connection|Timeout|timed out", str(meta.get("error") or "")))


def cmd_fetch(a):
    urls = []
    for u in [c.get("source_url") for _, c in all_claims()] + table_page_urls():
        u = (u or "").strip()
        if not u or u in urls:
            continue
        m = read_json(source_meta_path(u))
        if (m is None or (a.refetch_failed and not m.get("ok"))
                or (a.refetch_transient and transient_failure(m))):
            urls.append(u)
    domains = sorted({K.registrable_domain(u) for u in urls})
    print(f"{len(urls)} source pages to fetch from {len(domains)} domains (cap {a.max_calls or 'none'})")
    if not a.go:
        print("dry run; add --go to fetch")
        return
    import requests
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en,ar;q=0.8,*;q=0.5"})
    last = 0.0
    for i, u in enumerate(urls[: a.max_calls or None]):
        wait = MIN_INTERVAL - (time.time() - last)
        if wait > 0:
            time.sleep(wait)
        last = time.time()
        meta = fetch_one(s, u)
        write_json(source_meta_path(u), meta)
        with open(FETCH_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": meta["retrieved_at_utc"], "domain": K.registrable_domain(u), "url": u,
                                "status": meta.get("http_status"), "ok": meta["ok"], "error": meta["error"]},
                               ensure_ascii=False) + "\n")
        print(f"[{i + 1}/{len(urls)}] {'ok ' if meta['ok'] else 'ERR'} {meta.get('via', '')} {u[:100]} {meta['error'] or ''}")


# ---------------------------------------------------------------- validate

def judge_claims(claims):
    out = []
    for c in claims:
        v = K.verify_claim(c, load_page(c["source_url"]))
        out.append((c, v))
    return out


def claim_summary(c, v):
    return {"source_url": c["source_url"], "domain": K.registrable_domain(c["source_url"]),
            "source_type": K.effective_source_type(c, v), "about": c.get("about"),
            "authority_id": c.get("authority_id"), "status": v["status"], "reasons": v["reasons"],
            "supports": sorted(k for k, x in (c.get("supports") or {}).items() if x is not None),
            **({"from_city": c["from_city"]} if c.get("from_city") else {})}


def fit_timetable(rows, city):
    """Which parameters reproduce an official timetable: for each prayer, the angle or minute offset that best
    fits the verified rows, with the worst remaining difference in minutes. Evidence for the owner ("the official
    timetable fits Fajr 18.2 deg"), never a parameter and never a tier: no source states these values."""
    import praycalc as P
    if not rows:
        return None
    def worst(diffs):
        return max(abs(d) for d in diffs) if diffs else None

    def angle_fit(key, prayer):
        best = None
        for tenth in range(100, 221):
            a = tenth / 10
            diffs = []
            for r in rows:
                c = P.compute(r["date"], city["lat"], city["lon"], city["tz"],
                              {key: a, "fajr_angle": a if key == "fajr_angle" else 18,
                               "isha_angle": a if key == "isha_angle" else 17})
                if c[prayer] is not None:
                    diffs.append(P.diff_minutes(r[prayer], c[prayer]))
            if diffs and (best is None or worst(diffs) < best[1]):
                best = (a, worst(diffs))
        return {"angle": best[0], "worst_min": best[1]} if best else None

    def offset_fit(prayer, school="standard"):
        diffs = []
        for r in rows:
            c = P.compute(r["date"], city["lat"], city["lon"], city["tz"],
                          {"fajr_angle": 18, "isha_angle": 17, "asr_school": school})
            if c[prayer] is not None:
                diffs.append(P.diff_minutes(r[prayer], c[prayer]))
        if not diffs:
            return None
        med = sorted(diffs)[len(diffs) // 2]
        return {"offset_min": med, "worst_min": worst([d - med for d in diffs])}

    asr = {sch: offset_fit("asr", sch) for sch in ("standard", "hanafi")}
    asr_best = min((s for s in asr if asr[s]), key=lambda s: (asr[s]["worst_min"], abs(asr[s]["offset_min"])), default=None)
    gaps = [P.to_minutes(r["isha"]) - P.to_minutes(r["maghrib"]) for r in rows]
    gaps = [(g + 1440) % 1440 for g in gaps]
    med = sorted(gaps)[len(gaps) // 2]
    return {
        "note": "best fit to the official rows; evidence only, not a stated parameter",
        "rows": len(rows),
        "fajr": angle_fit("fajr_angle", "fajr"),
        "isha_angle": angle_fit("isha_angle", "isha"),
        "isha_after_maghrib": {"minutes": med, "worst_min": max(abs(g - med) for g in gaps)},
        "sunrise": offset_fit("sunrise"), "dhuhr": offset_fit("dhuhr"), "maghrib": offset_fit("maghrib"),
        "asr": dict(asr[asr_best], school=asr_best) if asr_best else None,
    }


def run_t1(doc, cities, effective=None, judged=None):
    """Compare each extracted official timetable with times computed from the authority's parameters and
    write data/timetables/<ISO2>.<authority>.json (read back by timetable_check)."""
    import praycalc as P
    for aid, part in (doc["parts"].get("timetable") or {}).items():
        out = os.path.join(TIMETABLES, f"{doc['iso2']}.{aid}.json")
        auth = next((x for x in doc["qwen"]["authorities"] if x["id"] == aid), None)
        q = part["qwen"]
        q0 = part["qwen"]
        src = None
        if auth:
            for u in timetable_candidates(doc, auth, judged or []):
                pg = load_page(u)
                if pg and pg["ok"] and any(K.row_in_text(r, pg["text"]) for r in q0.get("rows") or []):
                    src = u
                    break
            src = src or timetable_url(doc, auth)
        # D-037: the table counts as the authority's own only when it sits on a domain where the authority has a
        # verified primary claim (an app or aggregator copy is evidence of a fit, never an official timetable)
        own = {K.registrable_domain(c["source_url"]) for c, v in (judged or [])
               if c.get("authority_id") == aid and v["status"] == "verified" and K.effective_source_type(c, v) == "primary"}
        src_own = bool(src) and K.registrable_domain(src) in own and K.independent_domain(src)
        base = {"computed_at_utc": now_utc(), "source_url": src, "source_is_authority_own": src_own,
                "city_id": q.get("city_id"), "place_name": q.get("place_name")}
        reasons = []
        if src and not src_own:
            reasons.append("timetable source is not on the authority's own site (a copy: fit is evidence only)")
        if part["schema_errors"]:
            reasons.append("timetable extraction has schema errors")
        if auth is None:
            reasons.append("authority no longer in the country answer")
        if not q.get("city_id") or q["city_id"] not in cities:
            reasons.append("timetable place is not one of the major cities (no coordinates)")
        page = load_page(base["source_url"]) if base["source_url"] else None
        if not page or not page["ok"]:
            reasons.append("timetable page not readable")
        params = (effective or {}).get(aid, {}).get("parameters") or (auth or {}).get("parameters") or {}
        if params.get("fajr_angle") is None or (params.get("isha_angle") is None and params.get("isha_interval_min") is None):
            reasons.append("no Fajr/Isha parameters to compute with")
        city = cities.get(q.get("city_id"))
        rows = [r for r in q.get("rows") or [] if page and page["ok"] and K.row_in_text(r, page["text"])]
        if city and len(rows) >= 3 and not part["schema_errors"]:
            base["fit"] = fit_timetable(rows, city)
        if reasons:
            write_json(out, dict(base, passed=False, reasons=reasons, rows_verified=len(rows)))
            continue
        fits = {}
        for school in ("standard", "hanafi"):
            p = dict(params, asr_school=school)
            diffs = {k: [] for k in K.T1_PRAYERS}
            for r in rows:
                c = P.compute(r["date"], city["lat"], city["lon"], city["tz"], p)
                for k in K.T1_PRAYERS:
                    if c[k] is not None:
                        diffs[k].append(P.diff_minutes(r[k], c[k]))
            fits[school] = diffs
        best = min(fits, key=lambda s: max((abs(v) for v in fits[s]["asr"]), default=999))
        stated = params.get("asr_school")
        summary = K.t1_summary(fits[stated or best], len(rows), stated, best)
        write_json(out, dict(base, **summary, rows_total=len(q["rows"]),
                             parameters={k: v for k, v in params.items() if k != "notes"},
                             diffs=fits[stated or best]))


def timetable_check(iso2, authority_id):
    return read_json(os.path.join(TIMETABLES, f"{iso2}.{authority_id}.json"))


TIER_ORDER = ["T1", "T2", "T3", "T4"]


def city_evidence(doc):
    """Claims about a country authority made in its cities' answers (deep checks often find what the country
    job missed). Claims of a city's own new authority are not included. Each is tagged `from_city`."""
    ids = {x["id"] for x in doc["qwen"]["authorities"]}
    seen, out = {K.claim_key(c) for c in doc["qwen"].get("claims") or []}, []
    for path in sorted(glob.glob(os.path.join(CITIES, doc["iso2"], "*.json"))):
        cd = read_json(path)
        q = cd.get("qwen")
        if not q or cd.get("schema_errors"):
            continue
        own = (q.get("new_authority") or {}).get("id")
        for c in (q.get("claims") or []) + (cd.get("earlier_claims") or []):
            aid = c.get("authority_id")
            if aid in ids and aid != own and K.claim_key(c) not in seen:
                seen.add(K.claim_key(c))
                out.append(dict(c, from_city=cd["city_id"]))
    return out


def country_evidence(doc):
    """Judged claims (country answer plus city_evidence) and, per authority, the parameters with null values
    filled from verified primary claims (K.fill_parameters). Used by T1, the country tier and the cities."""
    judged = judge_claims((doc["qwen"].get("claims") or []) + city_evidence(doc))
    effective = {}
    for x in doc["qwen"]["authorities"]:
        mine = [(c, v) for c, v in judged if c.get("authority_id") == x["id"]]
        params, filled = K.fill_parameters(x.get("parameters"), mine)
        effective[x["id"]] = {"parameters": params, "filled": filled, "claims": mine}
    return judged, effective


def country_judgment(doc, evidence=None):
    q = doc["qwen"]
    judged, effective = evidence or country_evidence(doc)
    auths = {}
    for x in q["authorities"]:
        e = effective[x["id"]]
        tier, reasons = K.authority_tier(dict(x, parameters=e["parameters"]), e["claims"],
                                         timetable_check(doc["iso2"], x["id"]))
        if e["filled"]:
            reasons = reasons + [f"filled from verified primary claims: {sorted(e['filled'])}"]
        auths[x["id"]] = {"tier": tier, "reasons": reasons, "scope": x["scope"],
                          "parameters": e["parameters"], "parameters_filled": e["filled"],
                          "parameters_unsupported": K.unsupported_parameters(e["parameters"], e["claims"]),
                          "aladhan_equivalent": None}
    # An authority whose own city list holds every major city of the country counts as national here
    # (Kazakhstan's QMDb was typed city_list with all ten cities).
    country_cities = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(CITIES, doc["iso2"], "*.json"))}
    country_cities = {f"{doc['iso2']}/{s}" for s in country_cities}
    national = [x["id"] for x in q["authorities"] if x["scope"] == "national"
                or (country_cities and country_cities <= set(x.get("cities") or []))]
    if not q["authorities"]:
        country_tier, why = "T4", "no authority found"
    elif not national:
        country_tier, why = "T4", "no authority typed national; found: " + ", ".join(
            f"{x['id']} {x['scope']} ({auths[x['id']]['tier']})" for x in q["authorities"])
    else:
        order = ["T1", "T2", "T3", "T4"]
        country_tier = max((auths[k]["tier"] for k in national), key=order.index)
        why = f"weakest national authority ({', '.join(national)})"
    counts = {}
    for _, v in judged:
        counts[v["status"]] = counts.get(v["status"], 0) + 1
    return {"computed_at_utc": now_utc(), "country_tier": country_tier, "country_tier_reason": why,
            "authorities": auths, "claim_status_counts": counts,
            "claims": [claim_summary(c, v) for c, v in judged]}


def city_judgment(doc, city, cdoc, aladhan):
    q = doc["qwen"]
    ids = {x["id"] for x in cdoc["qwen"]["authorities"]} | ({q["new_authority"]["id"]} if q.get("new_authority") else set())
    earlier = [c for c in doc.get("earlier_claims") or [] if c.get("authority_id") in ids]
    judged = judge_claims((q.get("claims") or []) + earlier)
    cq, cj = cdoc["qwen"], cdoc.get("script_judgment") or {}
    authority, tier, reasons = None, "T4", []
    if q.get("new_authority"):
        authority = q["new_authority"]
        mine = [(c, v) for c, v in judged if c.get("authority_id") == authority["id"]]
        tier, reasons = K.authority_tier(authority, mine, None)
        reasons = ["city-specific authority"] + reasons
    elif q.get("authority_id"):
        authority = next(x for x in cq["authorities"] if x["id"] == q["authority_id"])
        inherited = (cj.get("authorities") or {}).get(authority["id"], {})
        if inherited.get("parameters"):
            authority = dict(authority, parameters=inherited["parameters"])
        tier = inherited.get("tier", "T3")
        reasons = [f"inherits {authority['id']} from the country ({tier})"]
        # The tier measures the evidence for the authority's method, not that it applies here. When the
        # authority's own record does not cover this city (a community body), the city cannot be better
        # evidenced than its country.
        country_tier = cj.get("country_tier", "T4")
        if not K.covers_city(authority, doc["city_id"]) \
                and TIER_ORDER.index(country_tier) > TIER_ORDER.index(tier):
            reasons.append(f"{authority['id']} is {authority.get('scope')} scope and does not list this city: "
                           f"capped at the country tier ({country_tier})")
            tier = country_tier
        conflicts = K.param_conflicts(authority.get("parameters") or {},
                                      [(c, v) for c, v in judged if c.get("authority_id") == authority["id"]])
        if conflicts:
            tier, reasons = "T4", reasons + [f"city claims contradict the country on {conflicts}"]
    else:
        reasons = [f"applies = {q.get('applies')}"]
    if q.get("applies") in ("unknown", "community_split"):
        tier = "T4"
    flags, notes = K.city_flags(city, authority.get("parameters") if authority else None,
                                (aladhan or {}).get("params"), q.get("edge_cases"))
    if any(v["status"] == "rejected" for _, v in judged):
        flags.append("a city claim was rejected (quote not in source)")
    return {"computed_at_utc": now_utc(), "authority_id": authority["id"] if authority else None,
            "authority_name": authority["name"] if authority else None,
            "parameters": authority.get("parameters") if authority else None,
            "tier": tier, "reasons": reasons, "flags": flags, "notes": notes,
            "claims": [claim_summary(c, v) for c, v in judged]}


def cmd_validate(a):
    cities, aladhan = load_cities(), load_aladhan()
    groups = by_country(cities)
    nc = ncity = 0
    for path in sorted(glob.glob(os.path.join(COUNTRIES, "*.json"))):
        doc = read_json(path)
        merge_into(doc, [cid for cid, _ in groups.get(doc["iso2"], [])])   # picks up rule changes in merging
        if not doc.get("qwen") or doc.get("schema_errors"):
            write_json(path, doc)
            continue
        evidence = country_evidence(doc)
        run_t1(doc, cities, evidence[1], evidence[0])
        doc["script_judgment"] = sj = country_judgment(doc, evidence)
        doc["overall_judgment"] = K.overall_judgment(doc["qwen"]["qwen_judgment"]["confidence"], sj["country_tier"],
                                                     K.qwen_flags(doc["qwen"]["qwen_judgment"]))
        write_json(path, doc)
        nc += 1
    for path in sorted(glob.glob(os.path.join(CITIES, "*", "*.json"))):
        doc = read_json(path)
        cdoc = read_json(country_file(doc["city_id"].split("/")[0]))
        if doc.get("schema_errors") or not cdoc or not cdoc.get("qwen") or cdoc.get("schema_errors"):
            continue
        cid = doc["city_id"]
        doc["script_judgment"] = sj = city_judgment(doc, cities[cid], cdoc, aladhan.get(cid))
        doc["overall_judgment"] = K.overall_judgment(doc["qwen"]["qwen_judgment"]["confidence"], sj["tier"],
                                                     sj["flags"] + K.qwen_flags(doc["qwen"]["qwen_judgment"])
                                                     + K.qwen_flags(cdoc["qwen"]["qwen_judgment"]))
        write_json(path, doc)
        ncity += 1
    rows = []
    for path, doc in all_docs():
        for rid, q, _ in doc_answers(doc):
            valid, errors = K.check_findings(q.get("findings"))
            for f in valid:
                v = K.verify_claim(f, load_page(f["source_url"]))
                rows.append({"record": rid, "category": f["category"], "country": f.get("country"),
                             "source_url": f["source_url"], "domain": K.registrable_domain(f["source_url"]),
                             "quote": f["quote"], "quote_language": f.get("quote_language"), "why": f["why"],
                             "status": v["status"]})
            rows += [{"record": rid, "status": "invalid", "error": e} for e in errors]
    atomic_write(os.path.join(DATA, "findings.jsonl"), "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"judged {nc} countries and {ncity} cities; {sum(r['status'] == 'verified' for r in rows)} verified "
          f"findings of {len(rows)} (data/findings.jsonl)")


# ---------------------------------------------------------------- grade (0.3.0: standing x reproduction, D-038, D-039)

def timing_source_from_authority(x):
    """A country authority imported as a timing source (plan step 1). Its id is kept so city answers stay valid.
    Nothing is inferred: type and roles stay empty until research fills them (D-040)."""
    level = {"national": "country", "region": "region", "city_list": "city"}.get(
        x.get("scope"), "city" if x.get("cities") else "country")
    return {"id": x["id"], "name": x["name"], "name_original": x.get("name_original"), "type": None,
            "authority_type": x.get("type"), "authority_scope": x.get("scope"),
            "scope": {"level": level, "regions": x.get("regions") or [], "cities": x.get("cities") or [],
                      "community": x.get("community")},
            "roles": {r: [] for r in K.TIMING_ROLES},
            "valid_from": None, "valid_to": None, "superseded_by": None, "seasonal": [],
            "imported_from": "authority"}


def timing_sources(doc):
    """data/sources_timing/<ISO2>.json, created from the country's authorities when missing. Authorities added
    later are appended; an existing source is never changed (research edits these files)."""
    path = os.path.join(SOURCES_TIMING, f"{doc['iso2']}.json")
    rec = read_json(path) or {"iso2": doc["iso2"], "sources": [],
                              "note": "Timing sources (plan 0.3.0 step 1). Roles hold claims with evidence_kind; "
                                      "see prompts/params.md. Imported sources carry no type or roles yet."}
    for e in K.validate_timing_sources(rec):
        print(f"{doc['iso2']} sources_timing: {e}")
    have = {s["id"] for s in rec["sources"]}
    new = [timing_source_from_authority(x) for x in doc["qwen"]["authorities"] if x["id"] not in have]
    if new or not os.path.exists(path):
        rec["sources"] += new
        write_json(path, rec)
    return {s["id"]: s for s in rec["sources"]}


def role_claims(source):
    """Claims stored under the source's roles, tagged with the source id and their role."""
    return [dict(c, authority_id=source["id"], role=r) for r in K.TIMING_ROLES
            for c in (source.get("roles") or {}).get(r) or []]


def own_domains(claims):
    """Domains where the source has a verified primary claim (D-037.3): its own site."""
    return {K.registrable_domain(c["source_url"]) for c, v in claims if v["status"] == "verified"
            and K.effective_source_type(c, v) == "primary" and K.independent_domain(c["source_url"])}


def table_elevations(t):
    """{place: metres} from a table's `elevations` ({city_id or "lat,lon": {"m", "source_url", "quote"}}, D-043).
    An elevation counts only when its quote is found in the cached page and states the number."""
    out = {}
    for place, e in (t.get("elevations") or {}).items():
        pg = load_page(e.get("source_url") or "")
        if (pg and pg["ok"] and e.get("quote") and K.quote_in_text(e["quote"], pg["text"])
                and str(e.get("m")) in e["quote"].replace(",", "").replace(".", "")):
            out[place] = float(e["m"])
    return out


def table_rows(doc, aid, cities, own):
    """Usable rows of every table of one source: the legacy single-city extraction (parts.timetable) and the
    multi-city tables in data/timetables/tables/ (local only, D-038.4). Text rows must be found in the cached
    page (as for T1); OCR rows need two agreeing transcriptions (K.usable_rows). Each row gets coordinates,
    `own` (the table is on the source's own domain) and `rounds`. Returns (rows, source urls)."""
    tables = []
    for path in sorted(glob.glob(os.path.join(TABLES, f"{doc['iso2']}.*.json"))):
        t = read_json(path)
        if t and t.get("source_id") == aid:
            tables.append(t)
    part = (doc["parts"].get("timetable") or {}).get(aid)
    check = timetable_check(doc["iso2"], aid)
    # the legacy single-city extraction counts only until a researched table exists for the source (D-041)
    if not tables and part and not part["schema_errors"] and check and check.get("source_url"):
        q = part["qwen"]
        tables.append({"source_url": check["source_url"], "transcription": "text", "rounds": False,
                       "rows": [dict(r, city_id=q.get("city_id")) for r in q.get("rows") or []]})
    rows, urls = [], set()
    for t in tables:
        pages = {}
        elev = table_elevations(t)
        for r in K.usable_rows(t):
            url = r.get("source_url") or t.get("source_url")
            if not url:
                continue
            if (t.get("transcription") or "text") == "text":
                if url not in pages:
                    pages[url] = load_page(url)
                pg = pages[url]
                if not pg or not pg["ok"] or not K.row_in_text(r, pg["text"], printed_order=t.get("printed_order"), joined=bool(t.get("joined_times"))):
                    continue
            c = cities.get(r.get("city_id")) or {}
            where = {k: r.get(k, c.get(k)) for k in ("lat", "lon", "tz")}
            if None in where.values():
                continue
            key = r.get("city_id") or f"{where['lat']},{where['lon']}"
            if key in elev and "elevation_m" not in r:
                where["elevation_m"] = elev[key]
            rows.append(dict(r, **where, own=K.registrable_domain(url) in own and K.independent_domain(url),
                             rounds=bool(t.get("rounds")), source_url=url))
            urls.add(url)
    return rows, sorted(urls)


def stated_values(params, claims):
    """Values of the authority's parameters that verified claims state, and who states each (plan step 5):
    a primary sanction claim -> stated_by_sanctioner, another primary claim -> stated_by_computer (the existing
    authority records name the producing body, D-040), a secondary claim -> stated_secondary."""
    rank = ("stated_by_computer", "stated_by_sanctioner", "stated_secondary")
    values, by = {}, {}
    for k in F.STATED_KEYS:
        v = (params or {}).get(k)
        if v is None:
            continue
        for c, ver in claims:
            sv = (c.get("supports") or {}).get(k)
            if ver["status"] != "verified" or sv is None:
                continue
            if k in K.PARAM_NUMBERS and not K.same_number(sv, v):
                continue
            if k == "asr_school" and sv != v:
                continue
            if K.effective_source_type(c, ver) != "primary":
                who = "stated_secondary"
            else:
                who = "stated_by_sanctioner" if c.get("evidence_kind") == "sanction" or c.get("role") == "sanctions" \
                    else "stated_by_computer"
            if k not in by or rank.index(who) < rank.index(by[k]):
                values[k], by[k] = v, who
    return values, by


def stated_by_source(stated_by):
    """A complete method (a Fajr and an Isha value) stated by the source itself, not only by apps or blogs (R3)."""
    own = {k for k, v in stated_by.items() if v != "stated_secondary"}
    return "fajr_angle" in own and bool(own & {"isha_angle", "isha_interval_min"})


def model_block(fitres, rows, stated, stated_by, tol, source, urls):
    """The release's `model`: parameters with provenance, residuals, seasonal rules and validity."""
    validity = {k: source.get(k) for k in ("valid_from", "valid_to", "superseded_by")}
    common = {"validity": validity, "table_sources": urls,
              "column_map": "provisional: printed columns mapped to events as transcribed (owner question)",
              "precautions": "provisional: printed times taken as printed, precaution minutes included (owner question)"}
    if fitres:
        params, prov, flags = F.with_provenance(fitres, rows, stated, stated_by, tol)
        res = F.residuals(params, rows)
        if params.get("horizon") == "elevation":   # an app needs each place's height (D-043)
            common["elevations_m"] = {r.get("city_id") or f"{r['lat']},{r['lon']}": r.get("elevation_m")
                                      for r in rows}
        return dict(common, parameters=params, provenance=prov, flags=flags, tolerance_min=tol,
                    rows=fitres["rows"], cities=fitres["cities"], months=fitres["months"], seasons=fitres["seasons"],
                    own_table=all(r["own"] for r in rows), seasonal=params.get("seasonal") or [],
                    residuals={k: res[k] for k in ("worst", "per_prayer", "per_month", "per_city")},
                    out_of_sample=fitres["out_of_sample"])
    if stated.get("fajr_angle") is not None and (stated.get("isha_angle") is not None
                                                 or stated.get("isha_interval_min") is not None):
        return dict(common, parameters=dict(stated, seasonal=source.get("seasonal") or []),
                    provenance=dict(stated_by), flags=[], tolerance_min=None, rows=0, residuals=None,
                    seasonal=source.get("seasonal") or [], note="stated method only; not checked against a table")
    return None


GRADE_ORDER = list(K.GRADES)


def formula_of(iso2, aid):
    """The published formula a source's timetable follows, if one is declared in data/formulas.json (D-134)."""
    return ((read_json(FORMULAS) or {}).get("sources", {}).get(f"{iso2}.{aid}") or {}).get("formula")


def grade_country(doc, cities):
    """Standing, reproduction, grade and model per authority, written next to its tier; the country's own grade
    is its weakest national authority's (as country_tier). Returns the context the cities need."""
    sources = timing_sources(doc)
    judged, effective = country_evidence(doc)
    sj = doc["script_judgment"]
    ctx = {}
    auth_ids = [x["id"] for x in doc["qwen"]["authorities"]]
    extra = sorted(set(sources) - set(auth_ids))
    sj.pop("timing_sources", None)
    for aid in auth_ids + extra:
        src = sources[aid]
        params = effective[aid]["parameters"] if aid in effective else {}
        claims = (effective[aid]["claims"] if aid in effective else []) + judge_claims(role_claims(src))
        ids = [aid]
        # a source that publishes another body's schedule (schedule_of, D-042) shares its claims and tables
        so = src.get("schedule_of")
        if so in sources and so != aid:
            claims = claims + judge_claims(role_claims(sources[so]))
            ids.append(so)
        own = own_domains(claims)
        s, s_why = K.standing_grade(src, claims, own)
        rows, urls = [], set()
        for i in reversed(ids):   # the schedule's own tables first; they replace a legacy copy (D-041.7)
            rr, uu = table_rows(doc, i, cities, own)
            if rows and i == aid and not any(os.path.basename(p).startswith(f"{doc['iso2']}.{aid}.")
                                             for p in glob.glob(os.path.join(TABLES, "*.json"))):
                continue
            rows, urls = rows + rr, urls | set(uu)
        fitres = F.fit_model(rows, src.get("seasonal") or (sources[so].get("seasonal") if len(ids) > 1 else None),
                             formula_of(doc["iso2"], aid)) if rows else None
        stated, stated_by = stated_values(params, claims)
        complete = stated_by_source(stated_by) or bool(formula_of(doc["iso2"], aid))   # a published formula is a stated method
        r, r_why, tol = K.reproduction_grade(fitres, rows, complete)
        if len(ids) > 1:
            s_why, r_why = s_why + [f"publishes the schedule of {so}"], r_why + [f"tables of {so}"]
        model = model_block(fitres, rows, stated, stated_by, tol, src, sorted(urls))
        missed = not_reproduced(doc["iso2"], ids)
        if model is not None and missed:
            model["not_reproduced"] = missed
        g = K.combined_grade(s, r)
        out = dict(standing=s, standing_reasons=s_why, reproduction=r, reproduction_reasons=r_why, grade=g,
                   model=model)
        if aid in effective:
            sj["authorities"][aid].update(out)
        else:   # added by research, not by the city answers: graded for the record, not used by cities
            sj.setdefault("timing_sources", {})[aid] = dict(out, name=src.get("name"))
            continue
        ctx[aid] = {"source": src, "claims": claims, "own": own}
    auths = sj["authorities"]
    country_cities = {f"{doc['iso2']}/{os.path.basename(p)[:-5]}" for p in glob.glob(os.path.join(CITIES, doc["iso2"], "*.json"))}
    national = [x["id"] for x in doc["qwen"]["authorities"] if x["scope"] == "national"
                or (country_cities and country_cities <= set(x.get("cities") or []))]
    if national:
        k = max(national, key=lambda a: (GRADE_ORDER.index(auths[a]["grade"]), auths[a]["standing"], auths[a]["reproduction"]))
        sj.update(standing=auths[k]["standing"], reproduction=auths[k]["reproduction"], grade=auths[k]["grade"],
                  grade_reason=f"weakest national timing source ({', '.join(national)})")
    else:
        sj.update(standing="S4", reproduction="R4", grade="D", grade_reason="no national timing source")
    return ctx


def not_reproduced(iso2, ids):
    """Cities whose own rows in a source's table the source's model does not reproduce (table field
    `not_reproduced`: [{"city_id", "why"}], D-042). Such a city does not inherit the source's reproduction."""
    out = {}
    for path in sorted(glob.glob(os.path.join(TABLES, f"{iso2}.*.json"))):
        t = read_json(path) or {}
        if t.get("source_id") in ids:
            for x in t.get("not_reproduced") or []:
                out[x["city_id"]] = x.get("why", "")
    return out


def grade_city(doc, cdoc, ctx):
    """Standing, reproduction and grade of one city, next to its tier. A divided or unknown city is S4 (D) and
    lists every candidate source; a country source inherits its reproduction and is re-graded for standing with
    the city's own claims added, capped at the country's standing when its scope does not list the city."""
    q, sj, csj = doc["qwen"], doc["script_judgment"], cdoc["script_judgment"]
    aid = sj.get("authority_id")
    judged = judge_claims((q.get("claims") or []) + (doc.get("earlier_claims") or []))
    out = {}
    if q.get("applies") in ("unknown", "community_split") or not aid:
        cand = [a for a, c in ctx.items() if K.covers_city(cdoc_auth(cdoc, a), doc["city_id"])
                or cdoc_auth(cdoc, a).get("scope") == "community"]
        a_r = (csj["authorities"].get(aid) or {}).get("reproduction", "R4") if aid in ctx else "R4"
        out = {"standing": "S4", "standing_reasons": [f"applies = {q.get('applies')}: several sources may be followed "
                                                      "and their shares are not measured" if aid else "no source identified"],
               "reproduction": a_r, "reproduction_reasons": ["of the source the city answer names"] if aid in ctx else [],
               "timing_source_ids": sorted(set(cand) | ({aid} if aid in ctx else set()))}
    elif q.get("new_authority"):
        na = q["new_authority"]
        mine = [(c, v) for c, v in judged if c.get("authority_id") == na["id"]]
        s, s_why = K.standing_grade({"id": na["id"]}, mine, own_domains(mine))
        complete = stated_by_source(stated_values(na.get("parameters"), mine)[1])
        r, r_why, _ = K.reproduction_grade(None, [], complete)
        out = {"standing": s, "standing_reasons": ["city-specific source"] + s_why, "reproduction": r,
               "reproduction_reasons": r_why, "timing_source_ids": [f"city:{na['id']}"]}
    else:
        c = ctx[aid]
        mine = [(cl, v) for cl, v in judged if cl.get("authority_id") == aid]
        s, s_why = K.standing_grade(c["source"], c["claims"] + mine, c["own"])
        country_s = csj.get("standing", "S4")
        if not K.covers_city(cdoc_auth(cdoc, aid), doc["city_id"]) and country_s > s:
            s_why = s_why + [f"{aid} is {cdoc_auth(cdoc, aid).get('scope')} scope and does not list this city: "
                             f"capped at the country standing ({country_s})"]
            s = country_s
        a = csj["authorities"][aid]
        out = {"standing": s, "standing_reasons": s_why, "reproduction": a["reproduction"],
               "reproduction_reasons": [f"inherits {aid}"] + a["reproduction_reasons"], "timing_source_ids": [aid]}
        why = ((a.get("model") or {}).get("not_reproduced") or {}).get(doc["city_id"])
        if why is not None and out["reproduction"] < "R3":
            out.update(reproduction="R3", reproduction_reasons=[f"{aid}'s model does not reproduce this city's own "
                                                                f"rows: {why}"])
    out["grade"] = K.combined_grade(out["standing"], out["reproduction"])
    sj.update(out)


def cdoc_auth(cdoc, aid):
    return next((x for x in cdoc["qwen"]["authorities"] if x["id"] == aid), {})


def _grade_country_file(path):
    """Grade one country file in place: (iso2, context), or None when it has no judgment to grade."""
    doc = read_json(path)
    if not doc.get("script_judgment") or not doc.get("qwen") or doc.get("schema_errors"):
        return None
    ctx = grade_country(doc, load_cities())
    write_json(path, doc)
    return doc["iso2"], ctx


def grade_countries(paths, jobs=None):
    """{iso2: context}. Countries do not depend on each other, so they are fitted in parallel, on half the
    processors by default; the biggest tables go first. The result is the same for any number of jobs."""
    jobs = jobs or max(1, (os.cpu_count() or 2) // 2)
    if jobs == 1:
        done = [_grade_country_file(p) for p in paths]
    else:
        from concurrent.futures import ProcessPoolExecutor
        size = {}
        for t in glob.glob(os.path.join(TABLES, "*.json")):
            iso = os.path.basename(t)[:2]
            size[iso] = size.get(iso, 0) + os.path.getsize(t)
        order = sorted(paths, key=lambda p: -size.get(os.path.basename(p)[:2], 0))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            done = list(pool.map(_grade_country_file, order))
    return dict(sorted((x for x in done if x), key=lambda x: x[0]))


def cmd_grade(a):
    """Standing x reproduction for every judged country and city (run after validate). Tiers are not touched."""
    before = {}
    ctxs = grade_countries(sorted(glob.glob(os.path.join(COUNTRIES, "*.json"))), getattr(a, "jobs", None))
    counts = {}
    for path in sorted(glob.glob(os.path.join(CITIES, "*", "*.json"))):
        doc = read_json(path)
        cdoc = read_json(country_file(doc["city_id"].split("/")[0]))
        if not doc.get("script_judgment") or doc.get("schema_errors") or cdoc["iso2"] not in ctxs:
            continue
        grade_city(doc, cdoc, ctxs[cdoc["iso2"]])
        write_json(path, doc)
        sj = doc["script_judgment"]
        for k in ("grade", "standing", "reproduction"):
            counts.setdefault(k, {}).setdefault(sj[k], 0)
            counts[k][sj[k]] += 1
        before.setdefault(sj["tier"], {}).setdefault(sj["grade"], 0)
        before[sj["tier"]][sj["grade"]] += 1
    print(json.dumps({k: dict(sorted(v.items())) for k, v in counts.items()}))
    print("tier -> grade: " + json.dumps({t: dict(sorted(v.items())) for t, v in sorted(before.items())}))


# ---------------------------------------------------------------- report

def best_source(sj, cdoc):
    """(id, grade) of the best-evidenced source a city may follow, shown next to a divided city's own grade (D-130).
    It never replaces that grade: how many mosques follow the source is not measured."""
    auth = ((cdoc or {}).get("script_judgment") or {}).get("authorities") or {}
    cand = [(auth[i]["grade"], auth[i]["reproduction"], i) for i in (sj or {}).get("timing_source_ids") or []
            if (auth.get(i) or {}).get("grade")]
    return (min(cand)[2], min(cand)[0]) if cand else ("", "")


def cmd_report(a):
    cities, aladhan = load_cities(), load_aladhan()
    rows, counts = [], {}
    for cid, c in cities.items():
        doc, cdoc = read_json(city_file(cid)), read_json(country_file(c["iso2"]))
        sj, oj = (doc or {}).get("script_judgment"), (doc or {}).get("overall_judgment")
        if sj and oj:
            status = "judged"
        elif doc:
            status = "schema_error" if doc.get("schema_errors") else "not_validated"
        elif cdoc:
            status = "country_only"
        else:
            status = "pending"
        p = (sj or {}).get("parameters") or {}
        row = {"city_id": cid, "city": c["city"], "country": c["country"], "iso2": c["iso2"],
               "lat": c["lat"], "status": status, "aladhan_default": aladhan_label(aladhan.get(cid)),
               "country_tier": ((cdoc or {}).get("script_judgment") or {}).get("country_tier", ""),
               "authority": (sj or {}).get("authority_name") or "",
               "fajr": p.get("fajr_angle", ""), "isha": p.get("isha_angle") or (
                   f"{p['isha_interval_min']} min" if p.get("isha_interval_min") else ""),
               "tier": (sj or {}).get("tier", ""), "grade": (sj or {}).get("grade", ""),
               "standing": (sj or {}).get("standing", ""), "reproduction": (sj or {}).get("reproduction", ""),
               "best_source": best_source(sj, cdoc)[0], "best_source_grade": best_source(sj, cdoc)[1],
               "agreement": (oj or {}).get("agreement", ""),
               "certainty": (oj or {}).get("certainty", ""),
               "needs_human": "" if not oj else ("yes" if oj["needs_human"] else "no"),
               "flags": "; ".join((oj or {}).get("flags") or []), "notes": "; ".join((sj or {}).get("notes") or [])}
        rows.append(row)
        key = (status, row["tier"], row["agreement"])
        counts[key] = counts.get(key, 0) + 1
    out = os.path.join(DATA, "city_certainty.csv")
    os.makedirs(DATA, exist_ok=True)
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    judged = [r for r in rows if r["status"] == "judged"]
    uncertain = [r for r in judged if r["needs_human"] == "yes"]
    summary = {"generated_at_utc": now_utc(), "cities": len(rows), "judged": len(judged),
               "uncertain": len(uncertain),
               "by_tier": {t: sum(1 for r in judged if r["tier"] == t) for t in ("T1", "T2", "T3", "T4")},
               "by_grade": {g: sum(1 for r in judged if r["grade"] == g) for g in K.GRADES},
               "by_agreement": {g: sum(1 for r in judged if r["agreement"] == g)
                                for g in ("agree_strong", "agree_weak", "disagree", "contested")},
               "by_status": {s: sum(1 for r in rows if r["status"] == s)
                             for s in ("judged", "not_validated", "schema_error", "country_only", "pending")}}
    write_json(os.path.join(DATA, "summary.json"), summary)
    print(json.dumps(summary, indent=1))
    print(f"wrote {out}")


def cmd_status(a):
    for st in STAGES:
        work = len(read_jsonl(os.path.join(WORK, WORK_FILES[st])))
        res = {r["id"]: r for r in read_jsonl(os.path.join(RUNS, st, "results.jsonl"))}
        agents = read_jsonl(os.path.join(RUNS, f"claude-{st}", "results.jsonl"))
        print(f"{st:9}  worklist {work:5}  qwen ok {sum(r['ok'] for r in res.values()):5}  "
              f"failed {sum(not r['ok'] for r in res.values()):4}  subagents ok {sum(r['ok'] for r in agents):5}")
    cf = [read_json(p) for p in glob.glob(os.path.join(COUNTRIES, "*.json"))]
    tf = [read_json(p) for p in glob.glob(os.path.join(CITIES, "*", "*.json"))]
    print(f"countries: {len(cf)} files, {sum(1 for d in cf if d.get('complete') and not d['schema_errors'])} complete, "
          f"{sum(1 for d in cf if d.get('script_judgment'))} judged")
    print(f"cities:    {len(tf)} files, {sum(1 for d in tf if d['schema_errors'])} schema errors, "
          f"{sum(1 for d in tf if d.get('script_judgment'))} judged")
    fnd = read_jsonl(os.path.join(DATA, "findings.jsonl"))
    by = {}
    for r in fnd:
        k = f"{r.get('category', '-')}/{r['status']}"
        by[k] = by.get(k, 0) + 1
    print(f"findings:  {len(fnd)} (as of the last validate) {dict(sorted(by.items()))}")
    pages = [read_json(p) for p in glob.glob(os.path.join(SOURCES, "meta", "*.json"))]
    print(f"sources:   {len(pages)} pages cached ({sum(1 for m in pages if m.get('ok'))} readable)")


# ---------------------------------------------------------------- run (all stages for a wave)

BATCH_RUNNER = r"C:\dev\agent-setup\batch\batch-run.mjs"
STAGE_THINKING = {"authority": "medium", "params": "medium", "timetable": "low", "citygroup": "medium",
                  "city": "medium"}


def wave_countries(wave):
    return {r["iso2"] for r in read_jsonl(os.path.join(WORK, WORK_FILES["authority"])) if r["wave"] in wave}


def answered(stage, rid):
    """True when a valid answer for this record is already stored, from any run (Qwen or a Claude subagent)."""
    if stage in ("citygroup", "city"):
        return False                     # their worklists only contain records still to do
    doc = read_json(country_file(rid.split(".")[0])) or {}
    parts = doc.get("parts") or {}
    if stage == "authority":
        part = parts.get("authority")
    else:
        part = (parts.get(stage if stage != "params" else "params") or {}).get(rid.split(".", 1)[1])
    return bool(part) and not part.get("schema_errors")


AGENT_DIR = os.path.join(RUNS, "claude")
BATCH_DIR = os.path.join(WORK, "batches")
# records per subagent: authority = whole countries (jobs 1 and 2 together, agent_brief.md), citygroup = groups
BATCH_SIZE = {"authority": 7, "params": 6, "timetable": 12, "citygroup": 8, "city": 6}


def agent_file(stage, rid):
    return os.path.join(AGENT_DIR, stage, rid.replace("/", "__") + ".json")


def make_batches(ids, size):
    """Consecutive chunks of at most `size` ids, named b01, b02, ...; ids stay in worklist order, so a country's
    records (sorted together by the worklist) mostly share a batch."""
    size = max(1, int(size))
    return [(f"b{i // size + 1:02d}", ids[i:i + size]) for i in range(0, len(ids), size)]


def agent_answer_waiting(stage, rec):
    """A subagent file for this record exists. Group ids (XX.g01) are reused when the worklist is rebuilt, so a
    citygroup file only counts if it answers every city of this record."""
    path = agent_file(stage, rec["id"])
    if not os.path.exists(path):
        return False
    if stage != "citygroup":
        return True
    try:
        done = {c.get("city_id") for c in (read_json(path) or {}).get("cities") or []}
    except ValueError:
        return False
    return set(rec["city_ids"]) <= done


def pending_ids(stage, countries):
    """Worklist records of these countries without a valid stored answer and without a subagent answer file
    waiting to be imported."""
    return [r["id"] for r in read_jsonl(os.path.join(WORK, WORK_FILES[stage]))
            if r["iso2"] in countries and not answered(stage, r["id"])
            and not agent_answer_waiting(stage, r)]


def cmd_batches(a):
    """Split one stage's pending records of the given waves into subagent batches:
    data/work/batches/<stage>.txt, one line `bNN: id,id,...` per subagent."""
    waves = {int(w) for w in str(a.wave).split(",")}
    ids = pending_ids(a.stage, wave_countries(waves))
    batches = make_batches(ids, a.size or BATCH_SIZE[a.stage])
    path = os.path.join(BATCH_DIR, f"{a.stage}.txt")
    atomic_write(path, "".join(f"{name}: {','.join(b)}\n" for name, b in batches))
    print(f"{path}: {len(ids)} records in {len(batches)} batches (wave(s) {sorted(waves)})")


def cmd_run_no_qwen(a, waves):
    """Qwen paused: import the subagents' answers, fetch, rebuild every worklist, judge and report, then say which
    stage has pending records for the next subagent round. Nothing is sent to the batch runner."""
    countries = wave_countries(waves)
    cmd_import_agents(a)
    cmd_fetch(argparse.Namespace(go=True, max_calls=0, refetch_failed=False, refetch_transient=False))
    pending = {}
    for st in STAGES:
        cmd_worklist(argparse.Namespace(stage=st))
        pending[st] = len(pending_ids(st, countries))
    cmd_fetch(argparse.Namespace(go=True, max_calls=0, refetch_failed=False, refetch_transient=False))   # pages cited by new answers
    cmd_validate(a)
    cmd_grade(a)
    cmd_report(a)
    cmd_status(a)
    print(f"pending in wave(s) {sorted(waves)}: " + ", ".join(f"{st} {n}" for st, n in pending.items()))
    nxt = [st for st in STAGES if pending[st]]
    for st in nxt:      # pending records of different stages belong to different countries, so they can run together
        print(f"next round: python methods.py batches --stage {st} --wave {a.wave}")
    if not nxt:
        print("nothing pending (later stages appear once earlier ones are answered and imported)")


def cmd_run(a):
    """authority -> params -> timetable -> citygroup -> city for the countries of the given waves, then fetch,
    validate, report. Every step is resumable, so re-running the same command continues where it stopped.
    With --no-qwen the batch runner is skipped (see cmd_run_no_qwen)."""
    import subprocess
    waves = {int(w) for w in str(a.wave).split(",")}
    if not os.path.exists(os.path.join(WORK, WORK_FILES["authority"])):
        cmd_worklist(argparse.Namespace(stage="authority"))
    if a.no_qwen:
        return cmd_run_no_qwen(a, waves)
    if not os.path.exists(os.path.join(WORK, WORK_FILES["authority"])):
        cmd_worklist(argparse.Namespace(stage="authority"))
    countries = wave_countries(waves)
    stages = [s for s in STAGES if s in a.stages.split(",")]
    env = dict(os.environ, WEB_SEARCH_MIN_MS=os.environ.get("WEB_SEARCH_MIN_MS", "3000"))
    for st in stages:
        if st == "timetable":           # the extraction reads cached official pages, so fetch them first
            cmd_fetch(argparse.Namespace(go=True, max_calls=0, refetch_failed=False, refetch_transient=False))
        cmd_worklist(argparse.Namespace(stage=st))
        ids = [r["id"] for r in read_jsonl(os.path.join(WORK, WORK_FILES[st]))
               if r["iso2"] in countries and not answered(st, r["id"])]
        print(f"== {st}: {len(ids)} records in wave(s) {sorted(waves)}", flush=True)
        if ids:
            only = os.path.join(WORK, f"only.{st}.txt")
            atomic_write(only, ",".join(ids))
            cmd = ["node", BATCH_RUNNER, "--input", os.path.join(WORK, WORK_FILES[st]),
                   "--prompt", os.path.join(HERE, "prompts", f"{st}.md"), "--out", os.path.join(RUNS, st),
                   "--id-field", "id", "--only", ",".join(ids), "--thinking", STAGE_THINKING[st],
                   "--timeout-min", "20", "--retries", "1"]
            if a.retry_failed:
                cmd.append("--retry-failed")
            subprocess.run(cmd, cwd=HERE, env=env)      # non-zero when some records failed; carry on
        cmd_split(argparse.Namespace(stage=st, run=None))
    cmd_fetch(argparse.Namespace(go=True, max_calls=0, refetch_failed=False, refetch_transient=False))
    cmd_validate(a)
    cmd_grade(a)
    cmd_report(a)
    cmd_status(a)


def cmd_import_agents(a):
    """Answers written by Claude subagents (data/runs/claude/<stage>/<id>.json, same schemas as the Qwen jobs)
    -> data/runs/claude-<stage>/results.jsonl, then split like any batch run. Provenance stays visible in each
    part's run.dir; quotes and tiers are checked exactly like Qwen's."""
    for st in ("authority", "params", "timetable", "citygroup", "city"):
        src = os.path.join(RUNS, "claude", st)
        lines = []
        for path in sorted(glob.glob(os.path.join(src, "*.json"))):
            rid = os.path.basename(path)[:-5].replace("__", "/")     # city files: XX__slug -> XX/slug
            try:
                data = read_json(path)
                lines.append({"id": rid, "ok": True, "attempts": 1, "secs": None, "by": "claude-subagent", "data": data})
            except ValueError as e:
                lines.append({"id": rid, "ok": False, "error": f"invalid JSON: {e}", "by": "claude-subagent"})
        out = os.path.join(RUNS, f"claude-{st}")
        atomic_write(os.path.join(out, "results.jsonl"), "".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lines))
        print(f"{st}: {len(lines)} subagent answers")
        cmd_split(argparse.Namespace(stage=st, run=out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("worklist"); p.add_argument("--stage", choices=STAGES, required=True)
    p.add_argument("--redo", default="", help="citygroup: ISO2 list whose cities are all checked again")
    p.set_defaults(fn=cmd_worklist)
    p = sub.add_parser("split"); p.add_argument("--stage", choices=STAGES, required=True)
    p.add_argument("--run", help="batch run directory (default data/runs/<stage>)"); p.set_defaults(fn=cmd_split)
    p = sub.add_parser("fetch"); p.add_argument("--go", action="store_true")
    p.add_argument("--max-calls", type=int, default=0); p.add_argument("--refetch-failed", action="store_true")
    p.add_argument("--refetch-transient", action="store_true", help="retry only 429, 5xx and broken connections")
    p.set_defaults(fn=cmd_fetch)
    sub.add_parser("validate").set_defaults(fn=cmd_validate)
    p = sub.add_parser("grade"); p.add_argument("--jobs", type=int, help="countries fitted at once (default: half the processors)")
    p.set_defaults(fn=cmd_grade)
    sub.add_parser("report").set_defaults(fn=cmd_report)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("import-agents").set_defaults(fn=cmd_import_agents)
    p = sub.add_parser("run"); p.add_argument("--wave", default="1", help="wave(s), e.g. 1 or 1,2")
    p.add_argument("--stages", default=",".join(STAGES)); p.add_argument("--retry-failed", action="store_true")
    p.add_argument("--no-qwen", action="store_true",
                   help="skip the batch runner: import subagent answers, fetch, judge, report, show what is pending")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("batches"); p.add_argument("--stage", choices=STAGES, required=True)
    p.add_argument("--wave", default="2", help="wave(s), e.g. 2 or 1,2")
    p.add_argument("--size", type=int, default=0, help="records per subagent (default per stage)")
    p.set_defaults(fn=cmd_batches)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
