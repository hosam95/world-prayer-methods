# Roadmap

Goal: the most reliable worldwide dataset of prayer-time calculation methods: for every major city, which
authority sets the times, its parameters, and how strong the evidence is. Each step's decisions go in
`DECISIONS.md`.

## Status (2026-11-29)

1,537 cities in 237 countries judged. Tiers: T1 22 (Turkey, Karachi), T3 189, T4 1,326. All 237 countries reviewed
(`methods/data/review/summary.md`).

## Next

1. ~~Pipeline fixes found by the review~~: done 2026-11-29 (DECISIONS.md D-007 to D-011).
2. ~~T1 runs for cached official timetables~~: done 2026-11-29 (D-012 to D-014). Egypt's Dar al-Ifta passes T1;
   26 fits in `methods/data/review/timetable_fits.md`. Left: Sri Lanka, Sweden, Russia (DUM RF) and Ukraine need a
   copy of the table with its dates or a row-ordered text; Western Sahara needs an excerpt with its own cities.
3. ~~Re-research the 20 problem countries~~: done 2026-11-29 (D-016 to D-022). Most unsupported values were
   removed rather than replaced; open choices are logged for the owner. City answers in PK, TM, YE, US and FR
   still refer to the old picture and should get a fresh grouped check.
4. ~~City-list data errors~~: done 2026-11-29 (`city_corrections.json`, D-023).
5. ~~First release~~: v0.1.0 published 2026-11-29 (D-024).

## After 0.1.0

6. Fresh grouped city checks for countries whose authority picture changed (PK, TM, YE, US, FR, ZA, UA, IN).
7. Archive every cited page on the Internet Archive and verify quotes against the snapshot (waiting for the
   owner's choice: check existing snapshots only, or also request new ones).
8. Timetables still without rows: Sri Lanka, Sweden, Russia (DUM RF), Ukraine (column-ordered PDF), Western Sahara.
