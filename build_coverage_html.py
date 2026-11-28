#!/usr/bin/env python3
"""Render major_cities.json into coverage.html (self-contained, offline)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, os.path.join(HERE, "sampling"))
from sampler import city_id
rows = json.load(open(os.path.join(HERE, "major_cities.json"), encoding="utf-8"))
mf = os.path.join(HERE, "sampling", "data", "manifest.json")
manifest = json.load(open(mf, encoding="utf-8")) if os.path.exists(mf) else {}
for r in rows:
    if city_id(r) in manifest:
        r["sampled"] = True
        r["sample_sets"] = ";".join(filter(None, [r["sample_sets"], "full-year-2026"]))
data = [[r["city"], r["country"], r["lat"], r["lon"], r["pop_thousands"], r["rules"],
         1 if r["sampled"] else 0, r["sample_sets"], r["tz"]] for r in rows]
tpl = open(os.path.join(HERE, "coverage_template.html"), encoding="utf-8").read()
html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False))
open(os.path.join(HERE, "coverage.html"), "w", encoding="utf-8").write(html)
print("wrote coverage.html", len(html) // 1024, "KB")
