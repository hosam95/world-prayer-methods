#!/usr/bin/env python3
"""
Build the list of "major cities" and mark which ones already have accuracy-test samples.

Definition (agreed with the project owner, see memory project-major-city-definition):
  A. urban agglomeration population >= 500,000 (UN WUP 2025, mid-2025, "Degree of Urbanisation" cities)
  B. every national capital (UN WUP 2025 file F20)
  C. holy centres: Mecca, Medina, Jerusalem
  D. top 10 cities by population of each Muslim-majority country (only adds cities that fail A-C)
  E. latitude extremes: UN cities (>= 50,000) above 60 N or below 45 S
  F. odd time zones: the 5 largest UN cities in every IANA zone whose offset is not a whole hour
     or is >= +13 h / <= -11 h
  G. every city already present in the accuracy datasets (Resources/*.json)

Inputs (raw/, kept): UN WUP2025 F20 + F21 xlsx, GeoNames cities15000.txt (time zone lookup).
Output: major_cities.csv, major_cities.json (with 'sampled' flags), summary printed.

Run:  python build_city_list.py
Requires: openpyxl, tzdata
"""
import csv, json, math, os, sys
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
RES = os.path.normpath(os.path.join(HERE, "..", "Assets", "GamePause", "SalahEvents", "PrayerTimes",
                                    "AccuracyTest", "Resources"))
POP_MIN = 500.0           # thousands
TOP_N_MUSLIM = 10
ODD_ZONE_TOP_N = 5
LAT_NORTH, LAT_SOUTH = 60.0, -45.0
MATCH_KM = 40.0           # a sampled city matches a list city within this distance

# Muslim-majority (or near-majority, per the "pick the option that adds more cities" rule) countries.
# Compiled from Pew Research Center country estimates (about 45% or more Muslim); to be verified by the owner.
MUSLIM_COUNTRIES = {
    "AF", "AL", "DZ", "AZ", "BH", "BD", "BN", "BF", "TD", "KM", "DJ", "EG", "GM", "GN", "ID", "IR", "IQ",
    "JO", "KZ", "XK", "KW", "KG", "LB", "LY", "MY", "MV", "ML", "MR", "MA", "NE", "NG", "OM", "PK", "PS",
    "QA", "SA", "SN", "SL", "SO", "SD", "SY", "TJ", "TN", "TR", "TM", "AE", "UZ", "EH", "YE", "YT", "BA",
    "ER", "GW",
}
HOLY = [("Mecca", "SA", 21.4225, 39.8262), ("Medina", "SA", 24.4686, 39.6142), ("Jerusalem", "PS", 31.7683, 35.2137)]


# UN WUP 2025 file F20 has swapped latitude/longitude (and one copied Aruba's) for these capitals.
# Found by checking every city against the nearest GeoNames city of the same country (see sanity_check).
COORD_OVERRIDES = {
    ("BQ", "Oranjestad (Sint Eustatius)"): (17.4756, -62.9847, "UN row repeated Aruba's coordinates; Sint Eustatius position set manually"),
    ("BQ", "The Bottom (Saba)"): (17.6265, -63.2497, "UN latitude/longitude swapped"),
    ("BL", "Gustavia"): (17.8962, -62.8498, "UN latitude/longitude swapped"),
    ("MF", "Marigot"): (18.0682, -63.083, "UN latitude/longitude swapped"),
    ("ME", "Cetinje"): (42.3906, 18.9142, "UN latitude/longitude swapped"),
    ("KR", "Sejong"): (36.5924, 127.2922, "UN latitude/longitude swapped"),
}


def hav(a_lat, a_lon, b_lat, b_lon):
    p = math.pi / 180
    d = math.sin((b_lat - a_lat) * p / 2) ** 2 + math.cos(a_lat * p) * math.cos(b_lat * p) * math.sin((b_lon - a_lon) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(d))


def load_un():
    wb = openpyxl.load_workbook(os.path.join(RAW, "WUP2025-F21-DEGURBA-Cities_Pop.xlsx"), read_only=True)
    rows = wb["Data"].iter_rows(values_only=True)
    head = next(rows)
    ix = {h: i for i, h in enumerate(head)}
    out = []
    for r in rows:
        pop = r[ix["2025"]]
        out.append({"name": r[ix["City_Name"]], "country": r[ix["Location"]], "iso2": r[ix["ISO2_Code"]],
                    "lat": r[ix["PWCent_Latitude"]], "lon": r[ix["PWCent_Longitude"]],
                    "pop_k": float(pop) if pop not in (None, "") else 0.0, "capital": bool(r[ix["Capital"]]),
                    "un_code": r[ix["City_Code"]]})
    wb = openpyxl.load_workbook(os.path.join(RAW, "WUP2025-F20-DEGURBA-Capital_Cities.xlsx"), read_only=True)
    rows = wb["Data"].iter_rows(values_only=True)
    head = next(rows)
    ix = {h: i for i, h in enumerate(head)}
    caps = []
    for r in rows:
        if r[ix["City_Name"]] is None:
            continue
        pop = r[ix["Pop2025"]]
        caps.append({"name": r[ix["City_Name"]], "country": r[ix["Location"]], "iso2": r[ix["ISO2_Code"]],
                     "lat": r[ix["PWCent_Latitude"]], "lon": r[ix["PWCent_Longitude"]],
                     "pop_k": float(pop) if pop not in (None, "") else 0.0, "capital": True,
                     "un_code": r[ix["City_Code"]]})
    for c in out + caps:
        o = COORD_OVERRIDES.get((c["iso2"], c["name"]))
        if o:
            c["lat"], c["lon"] = o[0], o[1]
    return [c for c in out if c["lat"] is not None], [c for c in caps if c["lat"] is not None]


def load_geonames():
    """(lat, lon, iso2, tz) from GeoNames cities15000.txt for the nearest-city time zone lookup."""
    pts = []
    with open(os.path.join(RAW, "cities15000.txt"), encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            pts.append((float(p[4]), float(p[5]), p[8], p[17]))
    by_cc = defaultdict(list)
    for t in pts:
        by_cc[t[2]].append(t)
    return pts, by_cc


def tz_for(c, pts, by_cc):
    best = None
    for lat, lon, cc, tz in by_cc.get(c["iso2"], []):
        d = hav(c["lat"], c["lon"], lat, lon)
        if best is None or d < best[0]:
            best = (d, tz)
    if best is None or best[0] > 800:           # no same-country city nearby (microstates, islands)
        for lat, lon, cc, tz in pts:
            d = hav(c["lat"], c["lon"], lat, lon)
            if best is None or d < best[0]:
                best = (d, tz)
    return best[1]


def offsets(tz):
    z = ZoneInfo(tz)
    return [datetime(2026, m, 1, 12, tzinfo=z).utcoffset().total_seconds() / 3600 for m in (1, 7)]


def sampled_cities():
    out = {}
    for fn, label in (("prayer_times_dataset.json", "baseline"), ("prayer_times_dataset_extended.json", "extended"),
                      ("prayer_times_dataset_jpl.json", "jpl")):
        d = json.load(open(os.path.join(RES, fn), encoding="utf-8"))
        for r in d["records"]:
            e = out.setdefault((r["city"], r["lat"], r["lon"]), {"country": r["country"], "tz": r["tz"],
                                                                 "sets": set(), "records": 0, "methods": set()})
            e["sets"].add(label)
            e["records"] += 1
            e["methods"].add(r["method"])
    return out


def sanity_check(rows, by_cc):
    """Flag cities more than 150 km from every GeoNames city (15k+) of their country: likely bad coordinates."""
    for r in rows:
        pts = by_cc.get(r["iso2"])
        if not pts:
            continue
        if not (-90 <= r["lat"] <= 90 and -180 <= r["lon"] <= 180):
            print("COORDINATE PROBLEM:", r["city"], r["country"], r["lat"], r["lon"])
            continue
        d = min(hav(r["lat"], r["lon"], p[0], p[1]) for p in pts)
        if d > 150:
            print(f"far from any GeoNames city ({d:.0f} km), check: {r['city']}, {r['country']} {r['lat']},{r['lon']}")


def main():
    un, caps = load_un()
    pts, by_cc = load_geonames()
    cities = {}   # key -> city dict

    def add(c, rule):
        key = (c["iso2"], c["name"])
        e = cities.setdefault(key, dict(c, rules=set()))
        e["rules"].add(rule)
        if c["pop_k"] > e["pop_k"]:
            e["pop_k"] = c["pop_k"]
        return e

    for c in un:
        if c["pop_k"] >= POP_MIN:
            add(c, "A:population>=500k")
    for c in caps:
        add(c, "B:capital")
    for n, cc, la, lo in HOLY:
        add({"name": n, "country": {"SA": "Saudi Arabia", "PS": "State of Palestine"}[cc], "iso2": cc,
             "lat": la, "lon": lo, "pop_k": 0.0, "capital": False}, "C:holy")
    # D: top 10 per Muslim-majority country (counted over all UN cities, incl. those already accepted)
    by_country = defaultdict(list)
    for c in un:
        by_country[c["iso2"]].append(c)
    for cc in MUSLIM_COUNTRIES:
        for c in sorted(by_country.get(cc, []), key=lambda x: -x["pop_k"])[:TOP_N_MUSLIM]:
            add(c, "D:muslim-top10")
    for c in un:
        if c["lat"] > LAT_NORTH or c["lat"] < LAT_SOUTH:
            add(c, "E:latitude")

    # time zones for everything accepted so far + candidates for rule F
    for e in cities.values():
        e["tz"] = tz_for(e, pts, by_cc)
    zone_cities = defaultdict(list)
    for c in un:
        if c["pop_k"] < 50:
            continue
        key = (c["iso2"], c["name"])
        tz = cities[key]["tz"] if key in cities else tz_for(c, pts, by_cc)
        c["tz"] = tz
        zone_cities[tz].append(c)
    odd_zones = []
    for tz in zone_cities:
        offs = offsets(tz)
        if any(o != int(o) or o >= 13 or o <= -11 for o in offs):
            odd_zones.append(tz)
    for tz in odd_zones:
        for c in sorted(zone_cities[tz], key=lambda x: -x["pop_k"])[:ODD_ZONE_TOP_N]:
            e = add(c, "F:odd-timezone")
            e.setdefault("tz", tz)

    # G: already sampled cities -> match to list by proximity, else add
    samp = sampled_cities()
    for (name, lat, lon), s in samp.items():
        hit, best = None, MATCH_KM
        for e in cities.values():            # nearest list city within MATCH_KM
            d = hav(lat, lon, e["lat"], e["lon"])
            if d <= best:
                hit, best = e, d
        if hit is None:
            hit = add({"name": name, "country": s["country"], "iso2": "", "lat": lat, "lon": lon, "pop_k": 0.0,
                       "capital": False}, "G:already-sampled")
            hit["tz"] = s["tz"]
        else:
            hit["rules"].add("G:already-sampled")
        hit.setdefault("sampled", {"sets": set(), "records": 0, "methods": set()})
        hit["sampled"]["sets"] |= s["sets"]
        hit["sampled"]["records"] += s["records"]
        hit["sampled"]["methods"] |= s["methods"]

    # Merge duplicates: same country code and centroids within 5 km (e.g. Macao / Macau-Zhuhai in the UN files).
    merged = {}
    for key, e in sorted(cities.items(), key=lambda kv: -kv[1]["pop_k"]):
        dup = next((m for m in merged.values()
                    if m["iso2"] and m["iso2"] == e["iso2"] and hav(m["lat"], m["lon"], e["lat"], e["lon"]) < 5), None)
        if dup:
            dup["rules"] |= e["rules"]
            dup["capital"] = dup["capital"] or e["capital"]
            if e.get("sampled"):
                dup.setdefault("sampled", {"sets": set(), "records": 0, "methods": set()})
                dup["sampled"]["sets"] |= e["sampled"]["sets"]
                dup["sampled"]["records"] += e["sampled"]["records"]
            print(f"merged duplicate: {e['name']} into {dup['name']}")
        else:
            merged[key] = e
    cities = merged
    rows = []
    for e in cities.values():
        if "tz" not in e:
            e["tz"] = tz_for(e, pts, by_cc)
        s = e.get("sampled")
        rows.append({"city": e["name"], "country": e["country"], "iso2": e["iso2"], "lat": round(e["lat"], 4),
                     "lon": round(e["lon"], 4), "pop_thousands": round(e["pop_k"], 1), "tz": e["tz"],
                     "rules": ";".join(sorted(e["rules"])), "capital": e["capital"],
                     "sampled": bool(s), "sample_sets": ";".join(sorted(s["sets"])) if s else "",
                     "sample_records": s["records"] if s else 0})
    rows.sort(key=lambda r: (r["country"], -r["pop_thousands"], r["city"]))
    with open(os.path.join(HERE, "major_cities.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    json.dump(rows, open(os.path.join(HERE, "major_cities.json"), "w", encoding="utf-8"), ensure_ascii=False)

    n = len(rows)
    ns = sum(r["sampled"] for r in rows)
    print(f"major cities: {n}; sampled: {ns} ({100*ns/n:.1f}%)")
    cnt = defaultdict(int)
    only = defaultdict(int)
    for r in rows:
        for rule in r["rules"].split(";"):
            cnt[rule] += 1
        if ";" not in r["rules"]:
            only[r["rules"]] += 1
    for k in sorted(cnt):
        print(f"  {k:24s} total {cnt[k]:5d}   only this rule {only[k]:5d}")
    print("odd zones:", sorted(odd_zones))
    sanity_check(rows, by_cc)


if __name__ == "__main__":
    main()
