#!/usr/bin/env python3
"""Schema check for research answers written by Claude subagents (same schemas as the Qwen jobs).

    python agent_check.py data/runs/claude/authority/CN.json
    python agent_check.py data/runs/claude/params/CN.a1.json

Prints OK or the schema errors. Quotes are checked later by `methods.py fetch` + `validate`, like Qwen's.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import checks as K  # noqa: E402
import methods as M  # noqa: E402


def main(path):
    d = json.load(open(path, encoding="utf-8"))
    name = os.path.basename(path)[:-5]
    cities = M.by_country(M.load_cities())
    kind = os.path.basename(os.path.dirname(path))
    K.normalize_answer(d)
    if kind == "authority":
        iso2 = name
        errors = K.validate_country_answer(d, iso2, [cid for cid, _ in cities.get(iso2, [])], require_params=False)
    elif kind == "timetable":
        iso2 = name.split(".")[0]
        errors = K.validate_timetable_answer(d, [cid for cid, _ in cities.get(iso2, [])])
    elif kind == "city":
        cid = name.replace("__", "/")
        iso2 = cid.split("/")[0]
        cdoc = M.read_json(M.country_file(iso2)) or {}
        errors = K.validate_city_answer(d, cid, [x["id"] for x in (cdoc.get("qwen") or {}).get("authorities", [])])
    elif kind == "citygroup":
        iso2 = name.split(".")[0]
        rec = next((r for r in M.read_jsonl(os.path.join(M.WORK, "citygroups.jsonl")) if r["id"] == name), None)
        if rec is None:
            print(f"{name} is not in data/work/citygroups.jsonl")
            return 1
        cdoc = M.read_json(M.country_file(iso2)) or {}
        auth_ids = [x["id"] for x in (cdoc.get("qwen") or {}).get("authorities", [])]
        answers = {x.get("city_id"): x for x in d.get("cities") or [] if isinstance(x, dict)}
        errors = [f"missing city {cid}" for cid in rec["city_ids"] if cid not in answers]
        errors += [f"unexpected city {cid}" for cid in answers if cid not in rec["city_ids"]]
        for cid, x in answers.items():
            errors += [f"{cid}: {e}" for e in K.validate_city_answer(x, cid, auth_ids)]
        d = {"claims": [c for x in answers.values() for c in x.get("claims") or []], "findings": d.get("findings")}
    else:
        iso2, aid = name.split(".", 1)
        errors = K.validate_params_answer(d, aid)
        auth = M.read_json(os.path.join(M.RUNS, "claude", "authority", f"{iso2}.json"))
        if auth and aid not in [a["id"] for a in auth.get("authorities", [])]:
            errors.append(f"{aid} is not an authority in claude/authority/{iso2}.json")
    errors += K.check_findings(d.get("findings"))[1]
    for c in d.get("claims") or []:
        for k, v in (c.get("supports") or {}).items():
            if k in K.PARAM_NUMBERS and v is not None and not any(K.same_number(v, n) for n in K.numbers_in(c.get("quote") or "")):
                errors.append(f"claim {c.get('source_url')}: supports {k}={v} but that number is not in the quote")
    print("OK" if not errors else "\n".join(errors))
    return 0 if not errors else 1


if __name__ == "__main__":
    # Error messages quote non-ASCII names; the Windows console codepage would crash on them.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1]))
