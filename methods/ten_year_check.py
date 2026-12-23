"""Does every listed city get six prayer times, in order, for ten years? (D-152, D-172)

    python ten_year_check.py [step_days] [first_day] [last_day]        e.g. 61 2027-01-01 2036-12-31

Prints every failure, every day whose times are out of order and the shortest gaps. Exit code 1 if anything is missing.
"""
import collections
import multiprocessing as mp
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import events as E
import praycalc as P


def minutes(s):
    return int(s[:2]) * 60 + int(s[3:])


def check(job):
    city, days = job
    bad, order, short = [], [], {}
    for i, d in enumerate(days):
        try:
            t = E.events(city, d, i % 4 == 0)       # every fourth day as if it were in Ramadan
            v = [minutes(t[k]) for k in P.PRAYERS]
        except Exception as x:      # any failure at all is what this script looks for
            bad.append((city, d, repr(x)[:120]))
            continue
        noon = v[2]                 # night prayers may fall on the other side of midnight
        v = [(x - noon + 960) % 1440 - 960 if i < 3 else (x - noon) % 1440 for i, x in enumerate(v)]
        gaps = [b - a for a, b in zip(v, v[1:])]
        if min(gaps) < 0:
            order.append((city, d, " ".join(t[k] for k in P.PRAYERS)))
        for name, g in zip(("fajr-sunrise", "sunrise-dhuhr", "dhuhr-asr", "asr-maghrib", "maghrib-isha"), gaps):
            if g < short.get(name, (999,))[0]:
                short[name] = (g, city, d)
    return len(days), bad, order, short


if __name__ == "__main__":
    step = int(sys.argv[1]) if len(sys.argv) > 1 else 61
    d, end = (date.fromisoformat(sys.argv[i]) if len(sys.argv) > i else x
              for i, x in ((2, date(2027, 1, 1)), (3, date(2036, 12, 31))))
    days = []
    while d <= end:
        days.append(d.isoformat())
        d += timedelta(step)
    total, bad, order, short = 0, [], [], collections.defaultdict(list)
    with mp.Pool(max(1, (os.cpu_count() or 2) - 4)) as pool:
        for n, b, o, s in pool.imap_unordered(check, [(c, days) for c in E._data()[2]], chunksize=8):
            total += n
            bad += b
            order += o
            for k, v in s.items():
                short[k].append(v)
    print(f"{total} city-days, {len(bad)} failures, {len(order)} out of order")
    for x in bad[:20]:
        print("  FAIL", *x)
    for c, n in collections.Counter(x[0] for x in order).most_common(20):
        print("  ORDER", c, n, next(x[1:] for x in order if x[0] == c))
    for k, v in short.items():
        print(f"  shortest {k}:", "; ".join(f"{g} min {c} {d}" for g, c, d in sorted(v)[:4]))
    sys.exit(bool(bad))
