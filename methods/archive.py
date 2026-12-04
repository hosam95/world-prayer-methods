"""Internet Archive copies of every cited page, so the evidence survives when a source goes offline (D-025).

    python archive.py check              looks up the newest Wayback snapshot (HTTP 200) of every cited page
    python archive.py save --go [--max N]  asks Save Page Now for a fresh snapshot where none is close to our fetch
    python archive.py verify             re-checks every verified quote against the snapshot copy
    python archive.py status

Only pages we fetched successfully are archived (an error page is no evidence). One record per page in
data/sources/archive/<key>.json, kept apart from the fetch meta so a re-fetch never loses it. The export adds
`archive_url` to each evidence link. Save Page Now makes the snapshot public; the URLs are public pages already.
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checks as K  # noqa: E402
import methods as M  # noqa: E402

ARCHIVE = os.path.join(M.SOURCES, "archive")
CDX = "https://web.archive.org/cdx/search/cdx"
SAVE = "https://web.archive.org/save/"
FRESH_DAYS = 90          # a snapshot within this many days of our fetch counts as the same page
CHECK_INTERVAL = 1.5     # seconds between CDX lookups
SAVE_INTERVAL = 12.0     # seconds between Save Page Now requests (anonymous limits)
BACKOFF = 300            # seconds to wait after HTTP 429


def record_path(url):
    return os.path.join(ARCHIVE, M.source_key(url) + ".json")


def cited_pages():
    """{url: fetch meta} for every cited page that was fetched successfully."""
    out = {}
    for _, c in M.all_claims():
        u = (c.get("source_url") or "").strip()
        if u and u not in out:
            m = M.read_json(M.source_meta_path(u))
            if m and m.get("ok"):
                out[u] = m
    return out


def ts_date(ts):
    return datetime.strptime(ts[:8], "%Y%m%d").replace(tzinfo=timezone.utc)


def is_fresh(rec, meta):
    if not rec or not rec.get("snapshot_timestamp"):
        return False
    got = datetime.strptime(meta["retrieved_at_utc"][:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return abs((ts_date(rec["snapshot_timestamp"]) - got).days) <= FRESH_DAYS


def session():
    import requests
    s = requests.Session()
    s.headers.update({"User-Agent": M.USER_AGENT})
    return s


def newest_snapshot(s, url):
    r = s.get(CDX, params={"url": url, "output": "json", "filter": "statuscode:200",
                           "fl": "timestamp,original", "limit": "-1"}, timeout=(20, 90))
    if r.status_code == 429:
        raise RuntimeError("429")
    r.raise_for_status()
    rows = r.json() if r.text.strip() else []
    if len(rows) < 2:
        return None
    ts, original = rows[-1]
    return ts, original


def snapshot_url(ts, original):
    return f"https://web.archive.org/web/{ts}/{original}"


def cmd_check(a):
    pages, s = cited_pages(), session()
    todo = [u for u in pages if a.recheck or M.read_json(record_path(u)) is None]
    print(f"{len(todo)} of {len(pages)} cited pages to look up")
    for i, u in enumerate(todo):
        rec = M.read_json(record_path(u)) or {"url": u, "key": M.source_key(u)}
        try:
            snap = newest_snapshot(s, u)
        except Exception as e:
            if "429" in str(e):
                print("rate limited; waiting"); time.sleep(BACKOFF); continue
            rec["check_error"] = f"{type(e).__name__}: {e}"[:300]
            snap = None
        rec["checked_at_utc"] = M.now_utc()
        if snap:
            rec.update({"snapshot_timestamp": snap[0], "snapshot_url": snapshot_url(*snap),
                        "snapshot_source": rec.get("snapshot_source") or "existing"})
            rec.pop("check_error", None)
        M.write_json(record_path(u), rec)
        if i % 50 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
        time.sleep(CHECK_INTERVAL)
    cmd_status(a)


def cmd_save(a):
    pages = cited_pages()
    todo = [u for u, m in pages.items() if not is_fresh(M.read_json(record_path(u)), m)
            and (a.retry_final or not (M.read_json(record_path(u)) or {}).get("save_error_final"))]
    print(f"{len(todo)} cited pages without a snapshot within {FRESH_DAYS} days of our fetch (cap {a.max or 'none'})")
    if not a.go:
        print("dry run; add --go to submit them to Save Page Now")
        return
    s = session()
    for i, u in enumerate(todo[: a.max or None]):
        rec = M.read_json(record_path(u)) or {"url": u, "key": M.source_key(u)}
        try:
            r = s.get(SAVE + u, timeout=(30, 300), allow_redirects=True)
            if r.status_code == 429:
                print("rate limited; waiting", flush=True); time.sleep(BACKOFF); continue
            loc = r.headers.get("Content-Location") or ""
            final = r.url if "/web/" in r.url else (urllib.parse.urljoin("https://web.archive.org", loc) if loc else "")
            parts = final.split("/web/", 1)[1].split("/", 1) if "/web/" in final else []
            if r.status_code < 400 and len(parts) == 2 and parts[0][:14].isdigit():
                rec.update({"snapshot_timestamp": parts[0][:14], "snapshot_url": snapshot_url(parts[0][:14], parts[1]),
                            "snapshot_source": "saved", "saved_at_utc": M.now_utc()})
                rec.pop("save_error", None)
            else:
                rec["save_error"] = f"HTTP {r.status_code}"
                rec["save_attempts"] = rec.get("save_attempts", 0) + 1
                rec["save_error_final"] = rec["save_attempts"] >= 2
        except Exception as e:
            rec["save_error"] = f"{type(e).__name__}: {e}"[:300]
            rec["save_attempts"] = rec.get("save_attempts", 0) + 1
            rec["save_error_final"] = rec["save_attempts"] >= 2
        M.write_json(record_path(u), rec)
        print(f"  {i + 1}/{len(todo)} {'ok' if 'save_error' not in rec else rec['save_error']} {u[:90]}", flush=True)
        time.sleep(SAVE_INTERVAL)
    cmd_status(a)


def claims_by_url():
    out = {}
    for _, c in M.all_claims():
        if c.get("quote"):
            out.setdefault(c["source_url"].strip(), []).append(c)
    return out


def cmd_verify(a):
    """Fetch the raw snapshot (id_ form) and re-run the quote check on every claim verified against the live page."""
    import requests  # noqa: F401
    s, by_url = session(), claims_by_url()
    recs = [M.read_json(p) for p in sorted(os.listdir(ARCHIVE)) if p.endswith(".json")
            for p in [os.path.join(ARCHIVE, p)]]
    todo = [r for r in recs if r.get("snapshot_url") and (a.recheck or (r.get("verify") or {}).get("snapshot_timestamp")
                                                          != r["snapshot_timestamp"])]
    print(f"{len(todo)} snapshots to verify")
    for i, rec in enumerate(todo):
        u = rec["url"]
        live = M.load_page(u)
        claims = [c for c in by_url.get(u, []) if K.verify_claim(c, live)["status"] == "verified"]
        ver = {"snapshot_timestamp": rec["snapshot_timestamp"], "at_utc": M.now_utc(), "quotes": len(claims), "found": 0}
        try:
            raw_url = f"https://web.archive.org/web/{rec['snapshot_timestamp']}id_/{rec['snapshot_url'].split('/', 5)[5]}"
            r = s.get(raw_url, timeout=(30, 180))
            r.raise_for_status()
            body = r.content[: M.MAX_BYTES]
            if body[:5] == b"%PDF-":
                text, err = M.pdf_to_text(body)
            else:
                text, err = M.html_to_text(body.decode(r.encoding or "utf-8", errors="replace")), None
            if text is None:
                ver["error"] = err
            else:
                page = {"ok": True, "text": text, "raw": body.decode("utf-8", errors="replace")}
                ver["found"] = sum(K.verify_claim(c, page)["status"] == "verified" for c in claims)
        except Exception as e:
            ver["error"] = f"{type(e).__name__}: {e}"[:300]
        rec["verify"] = ver
        M.write_json(record_path(u), rec)
        if i % 50 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
        time.sleep(CHECK_INTERVAL)
    cmd_status(a)


def lookup(url):
    """Archive record for the export: {archive_url, quotes_in_snapshot} or None."""
    rec = M.read_json(record_path(url))
    if not rec or not rec.get("snapshot_url"):
        return None
    v = rec.get("verify") or {}
    same = v.get("snapshot_timestamp") == rec["snapshot_timestamp"] and "error" not in v
    return {"archive_url": rec["snapshot_url"],
            "archive_quotes_found": f"{v['found']}/{v['quotes']}" if same else None}


def cmd_status(a):
    pages = cited_pages()
    recs = {u: M.read_json(record_path(u)) for u in pages}
    snap = [u for u, r in recs.items() if r and r.get("snapshot_url")]
    fresh = [u for u in snap if is_fresh(recs[u], pages[u])]
    saved = [u for u in snap if recs[u].get("snapshot_source") == "saved"]
    failed = [u for u, r in recs.items() if r and r.get("save_error")]
    ver = [r["verify"] for u, r in recs.items() if r and r.get("verify") and "error" not in r["verify"]]
    print(json.dumps({"cited_pages_ok": len(pages), "with_snapshot": len(snap), f"snapshot_within_{FRESH_DAYS}d": len(fresh),
                      "saved_by_us": len(saved), "save_failed": len(failed),
                      "verified_snapshots": len(ver), "all_quotes_found": sum(v["found"] == v["quotes"] for v in ver),
                      "quotes": sum(v["quotes"] for v in ver), "quotes_found": sum(v["found"] for v in ver)}, indent=1))


def main():
    os.makedirs(ARCHIVE, exist_ok=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check"); p.add_argument("--recheck", action="store_true"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("save"); p.add_argument("--go", action="store_true"); p.add_argument("--max", type=int, default=0)
    p.add_argument("--retry-final", action="store_true", help="also retry pages that failed twice (e.g. on a daily cap)")
    p.set_defaults(fn=cmd_save)
    p = sub.add_parser("verify"); p.add_argument("--recheck", action="store_true"); p.set_defaults(fn=cmd_verify)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
