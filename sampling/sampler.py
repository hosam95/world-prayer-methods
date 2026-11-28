#!/usr/bin/env python3
"""
Scripted, resumable, integrity-checked sampling of AlAdhan prayer times for the major-city list.

Subcommands (all print the number of API calls they will make; nothing is sent without --go):
    plan      count calls and show what would be done
    resolve   1 call per city WITHOUT a method parameter: AlAdhan picks the method for the location and
              reports it in meta.method; stored in data/city_methods.json (the method is found, not chosen)
    sample    per city and Asr school (Standard, Hanafi): 1 annual calendar call with the resolved method
              -> data/shards/<ISO2>/<slug>.json (365 days x 2 schools, validated)
    verify    re-validate every shard on disk and compare to data/manifest.json (sha256, counts)
    report    per-method counts, unsupported methods, degenerate-day counts

Integrity rules:
  * a response only becomes records after validators.build_records accepts it (date sequence, echoed
    method id / school / timezone, time format); anything else is logged to data/failures.jsonl and
    produces NO record
  * raw responses are kept (gzip) under raw/ and files are written atomically (tmp + rename)
  * a city counts as done only if both schools validated; reruns skip done cities and never overwrite
  * degenerate polar days are kept but flagged quality="degenerate" (not valid references)
  * --max-calls caps the number of network calls in one run

Usage examples:
    python sampler.py plan
    python sampler.py resolve --go --limit 5   # ~1 call per second
    python sampler.py sample --go --countries NO,IS --max-calls 40
"""
import argparse, gzip, hashlib, json, os, random, re, sys, threading, time, unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

import validators as V

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "data")
RAW = os.path.join(HERE, "raw")
SHARDS = os.path.join(DATA, "shards")
CITY_FILE = os.path.join(ROOT, "major_cities.json")
METHODS_FILE = os.path.join(DATA, "city_methods.json")
MANIFEST = os.path.join(DATA, "manifest.json")
FAILURES = os.path.join(DATA, "failures.jsonl")
YEAR = 2026
SCHOOLS = [("Standard", "0"), ("Hanafi", "1")]
BASE = "https://api.aladhan.com/v1"
SOURCE = "AlAdhan API v1 /calendar/{year} (Meezaan/PrayTimes engine), method chosen by AlAdhan for the location"
MIN_INTERVAL = 1.0      # seconds between calls, all workers combined (AlAdhan allows 12/s; we use ~1/s)
MAX_CONSECUTIVE_FAILURES = 5


def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    out = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return out or "unnamed-" + hashlib.sha1(name.encode("utf-8")).hexdigest()[:8]   # e.g. Cyrillic-only names


def city_id(c):
    return f"{c['iso2'] or 'XX'}/{slug(c['city'])}"   # slug of the original (un-normalised) name when ASCII is empty


def load_cities(countries=None, limit=None):
    cs = json.load(open(CITY_FILE, encoding="utf-8"))
    seen, out = set(), []
    for c in cs:
        cid = city_id(c)
        if cid in seen:
            continue
        seen.add(cid)
        if not (-90 <= c["lat"] <= 90 and -180 <= c["lon"] <= 180):
            raise SystemExit(f"invalid coordinates for {cid}: {c['lat']}, {c['lon']}")
        if countries and c["iso2"] not in countries:
            continue
        out.append(c)
    return out[:limit] if limit else out


def atomic_write(path, data, binary=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb" if binary else "w", **({} if binary else {"encoding": "utf-8"})) as f:
        f.write(data)
    os.replace(tmp, path)


def load_json(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


class Client:
    """Polite HTTP client: global minimum interval, honours 429/Retry-After and RateLimit headers,
    stops the whole run after repeated failures (so a block is never hammered)."""

    def __init__(self, max_calls, interval=MIN_INTERVAL):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = "GamePauseCitySampling/1.0 (research dataset; contact via GitHub hosam95/Game-Pause)"
        self.max_calls, self.calls, self.interval = max_calls, 0, interval
        self.lock, self.next_at, self.consecutive_failures = threading.Lock(), 0.0, 0

    def _wait_turn(self):
        with self.lock:
            now = time.monotonic()
            wait = max(0.0, self.next_at - now)
            self.next_at = max(now, self.next_at) + self.interval + random.uniform(0, 0.2)
            if self.calls >= self.max_calls:
                raise SystemExit(f"--max-calls {self.max_calls} reached")
            self.calls += 1
        time.sleep(wait)

    def get(self, url, params, raw_path, validate=None):
        """GET with retry/backoff. Returns (json, source_info). Saves the raw body (gzip) and a sidecar
        <raw>.meta.json (request URL, UTC time, status) on success; cached responses are reused."""
        meta_path = raw_path + ".meta.json"
        if os.path.exists(raw_path) and os.path.exists(meta_path):
            body = gzip.open(raw_path, "rb").read()
            info = json.load(open(meta_path, encoding="utf-8"))
            if hashlib.sha256(body).hexdigest() != info["raw_sha256"]:
                raise V.ValidationError(f"cached raw file hash mismatch: {raw_path}")
            j = json.loads(body)
            if validate:
                validate(j)
            return j, info
        for attempt in range(6):
            if self.consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                raise SystemExit("stopping: too many consecutive failures (possible block); rerun later")
            self._wait_turn()
            try:
                r = self.s.get(url, params=params, timeout=60)
                if r.status_code == 200 and r.json().get("code") == 200:
                    if validate:
                        validate(r.json())      # a bad 200 response must not be cached
                    self.consecutive_failures = 0
                    info = {"url": r.url, "http_status": 200, "retrieved_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "raw_file": os.path.relpath(raw_path, HERE).replace(os.sep, "/"),
                            "raw_sha256": hashlib.sha256(r.content).hexdigest()}
                    atomic_write(raw_path, gzip.compress(r.content), binary=True)
                    atomic_write(meta_path, json.dumps(info, indent=1))
                    if r.headers.get("RateLimit-Remaining") == "0":
                        time.sleep(float(r.headers.get("RateLimit-Reset", "1")) + 1)
                    return r.json(), info
                self.consecutive_failures += 1
                if r.status_code == 429:
                    try:
                        wait = float(r.headers.get("Retry-After", 60))
                    except ValueError:                      # HTTP-date form
                        wait = 60.0
                    time.sleep(wait + 5)
                    continue
                if r.status_code in (400, 404):
                    raise V.ValidationError(f"HTTP {r.status_code}: {r.text[:200]}")
            except requests.RequestException:
                self.consecutive_failures += 1
            time.sleep(min(120, 5 * 2 ** attempt))
        raise V.ValidationError("request failed after retries")


def log_failure(kind, cid, err):
    os.makedirs(DATA, exist_ok=True)
    with open(FAILURES, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "city": cid, "error": str(err)}) + "\n")


# ---------------------------------------------------------------- resolve ---
def resolve_one(cl, c):
    cid = city_id(c)
    raw = os.path.join(RAW, "method", cid.replace("/", "_") + ".json.gz")
    j, info = cl.get(f"{BASE}/timings/11-10-{YEAR}",
               {"latitude": c["lat"], "longitude": c["lon"], "timezonestring": c["tz"]}, raw)
    m = j["data"]["meta"]
    return cid, {"method_id": int(m["method"]["id"]), "method_name": m["method"]["name"],
                 "params": m["method"].get("params"), "latitudeAdjustmentMethod": m.get("latitudeAdjustmentMethod"),
                 "midnightMode": m.get("midnightMode"), "tz": c["tz"], "source": info,
                 "module_method": V.METHOD_ENUM.get(int(m["method"]["id"]))}


def cmd_resolve(a):
    cities = load_cities(a.countries, a.limit)
    methods = load_json(METHODS_FILE, {})
    todo = [c for c in cities if city_id(c) not in methods]
    print(f"cities={len(cities)} already resolved={len(cities)-len(todo)} calls needed={len(todo)}")
    if not a.go:
        return
    cl = Client(a.max_calls, a.interval)
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(resolve_one, cl, c): c for c in todo}
        for i, f in enumerate(as_completed(futs), 1):
            c = futs[f]
            try:
                cid, m = f.result()
                methods[cid] = m
            except Exception as e:
                log_failure("resolve", city_id(c), e)
            if i % 50 == 0:
                atomic_write(METHODS_FILE, json.dumps(methods, indent=1, ensure_ascii=False))
                print(f"  {i}/{len(todo)}", flush=True)
    atomic_write(METHODS_FILE, json.dumps(methods, indent=1, ensure_ascii=False))
    print(f"resolved {len(methods)} cities; calls used {cl.calls}")


# ----------------------------------------------------------------- sample ---
def sample_one(cl, c, m, retrieved):
    cid = city_id(c)
    mid = m["method_id"]
    recs, sources = [], {}
    for school, sid in SCHOOLS:
        raw = os.path.join(RAW, "year", f"{cid.replace('/', '_')}_{school}_{YEAR}.json.gz")
        params = {"latitude": c["lat"], "longitude": c["lon"], "method": mid, "school": sid,
                  "timezonestring": c["tz"], "annual": "true"}
        check = lambda jj: V.build_records(c, V.normalise_calendar(jj), YEAR, mid, school, c["tz"], c["lat"], c["lon"], "")
        j, info = cl.get(f"{BASE}/calendar/{YEAR}", params, raw, validate=check)
        entries = V.normalise_calendar(j)
        src = f"AlAdhan /calendar/{YEAR} {info['retrieved_at_utc']} raw:{info['raw_sha256'][:12]} (full request, raw file and hash in shard 'sources')"
        sources[school] = info
        for r in V.build_records(c, entries, YEAR, mid, school, c["tz"], c["lat"], c["lon"], src):
            r["source_id"] = f"{cid}#{school}"
            recs.append(r)
    V.flag_school_consistency(recs)
    out = {"schema": "city-year-v1", "city_id": cid, "city": c["city"], "country": c["country"], "iso2": c["iso2"],
           "lat": c["lat"], "lon": c["lon"], "tz": c["tz"], "population_thousands": c.get("pop_thousands"),
           "inclusion_rules": c.get("rules"), "method_id": mid, "method_name": m["method_name"],
           "method_params": m["params"], "method_resolution": m.get("source"), "year": YEAR,
           "sources": sources, "record_count": len(recs), "records": recs}
    body = json.dumps(out, ensure_ascii=False)
    path = os.path.join(SHARDS, cid.replace("/", os.sep) + ".json")
    atomic_write(path, body)
    return cid, {"file": os.path.relpath(path, DATA).replace(os.sep, "/"), "records": len(recs),
                 "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(), "method_id": mid,
                 "degenerate_days": sum(r["quality"] != "ok" for r in recs),
                 "raw_files": {k: v["raw_file"] for k, v in sources.items()}}


def cmd_sample(a):
    cities = load_cities(a.countries, a.limit)
    methods = load_json(METHODS_FILE, {})
    manifest = load_json(MANIFEST, {})
    missing = [city_id(c) for c in cities if city_id(c) not in methods]
    if missing:
        print(f"{len(missing)} cities have no resolved method yet; run `resolve` first (skipping them)")
    todo = [c for c in cities if city_id(c) in methods and city_id(c) not in manifest]
    print(f"cities={len(cities)} done={sum(city_id(c) in manifest for c in cities)} to sample={len(todo)} "
          f"calls needed<={len(todo)*len(SCHOOLS)}")
    if not a.go:
        return
    cl = Client(a.max_calls, a.interval)
    ret = time.strftime("%Y-%m-%d")
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(sample_one, cl, c, methods[city_id(c)], ret): c for c in todo}
        for i, f in enumerate(as_completed(futs), 1):
            c = futs[f]
            try:
                cid, entry = f.result()
                manifest[cid] = entry
            except Exception as e:
                log_failure("sample", city_id(c), e)
                print(f"  FAILED {city_id(c)}: {e}", flush=True)
            if i % 20 == 0:
                atomic_write(MANIFEST, json.dumps(manifest, indent=1))
                print(f"  {i}/{len(todo)}", flush=True)
    atomic_write(MANIFEST, json.dumps(manifest, indent=1))
    print(f"manifest has {len(manifest)} cities; calls used {cl.calls}")


# ------------------------------------------------------- verify / report ---
def cmd_verify(a):
    manifest = load_json(MANIFEST, {})
    bad = 0
    for cid, e in manifest.items():
        p = os.path.join(DATA, e["file"])
        body = open(p, encoding="utf-8").read() if os.path.exists(p) else None
        if body is None or hashlib.sha256(body.encode("utf-8")).hexdigest() != e["sha256"]:
            print("HASH MISMATCH/MISSING", cid)
            bad += 1
            continue
        d = json.loads(body)
        if d["record_count"] != len(d["records"]) or len(d["records"]) != e["records"] or e["records"] != 2 * len(V.expected_days(YEAR)):
            print("COUNT MISMATCH", cid)
            bad += 1
    print(f"verified {len(manifest)} shards, {bad} problems")
    sys.exit(1 if bad else 0)


def cmd_report(a):
    methods = load_json(METHODS_FILE, {})
    manifest = load_json(MANIFEST, {})
    by = {}
    for cid, m in methods.items():
        k = (m["method_id"], m["method_name"], m["module_method"])
        by.setdefault(k, []).append(cid)
    print(f"resolved {len(methods)} cities, sampled {len(manifest)}")
    for (mid, name, mod), cs in sorted(by.items(), key=lambda x: -len(x[1])):
        done = sum(c in manifest for c in cs)
        print(f"  id {mid:>3} {name[:48]:48s} cities {len(cs):4d} sampled {done:4d}  module: {mod or 'NOT SUPPORTED'}")
    deg = sum(e["degenerate_days"] for e in manifest.values())
    print(f"degenerate day-records (not valid references): {deg}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["plan", "resolve", "sample", "verify", "report"])
    p.add_argument("--go", action="store_true", help="actually call the API")
    p.add_argument("--countries", type=lambda s: set(s.split(",")))
    p.add_argument("--limit", type=int)
    p.add_argument("--max-calls", type=int, default=100)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--interval", type=float, default=MIN_INTERVAL, help="seconds between calls (all workers)")
    a = p.parse_args()
    if a.cmd == "plan":
        a.go = False
        cmd_resolve(a)
        cmd_sample(a)
    else:
        {"resolve": cmd_resolve, "sample": cmd_sample, "verify": cmd_verify, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
