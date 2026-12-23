# Roadmap

Goal: the most reliable worldwide dataset of prayer-time calculation methods: for every major city, which
authority sets the times, its parameters, and how strong the evidence is. Each step's decisions go in
`DECISIONS.md`.

## Status (2026-12-23): 1.0.1 (1.0.0 was the final version of the planned work)

1,537 cities, each with a complete method. Own best source 570, same country 635, convention 332. Grades: A 168, B 74, C 550, D 745. The planned work is closed (D-173).

**Yearly upkeep**
- Turkey's winter dawn windows, every November (`adhan_rules.json`, TR.a1).
- Time-zone rule changes; the tables of the grade A and B sources for the new year; `python methods/ten_year_check.py`.

**Where better evidence would help most**
- The 332 cities without local evidence: a printed table from a local mosque or body, Somalia, Eritrea and Djibouti first.
- India's Dhuhr and azaan habits; Bangladesh in summer and Ramadan; Mauritania; Riga; Guernsey; Nottingham and Sheffield.
- Shares of mosques in divided cities (phase E below).

The rest of this file is the history of the plan.

## Status (2026-11-29)

1,537 cities in 237 countries judged. Tiers: T1 29 (Turkey, Bosnia, Karachi), T3 182, T4 1,326 (release 0.2.2, D-037). All 237 countries reviewed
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

6. Fresh grouped city checks for countries whose authority picture changed (PK, TM, YE, US, FR, ZA, UA, IN): 67
   grouped cities done (D-026; no tier changed). India: the 55 cities in regional-body states re-checked one by one
   (D-029; no tier changed). Open: Odisha Imarat-e-Shariah lead; IN/rajmahal coordinates.
7. Archive every cited page on the Internet Archive and verify quotes against the snapshot (D-025: 743 of 934
   pages archived, 97% of quotes found in the copies; retry the refused ones on a later day).
8. Timetables (D-027): Western Sahara now passes T1; Sweden and Sri Lanka fit as evidence only;
   Russia (DUM RF: only an image calendar) and Ukraine (PDFs extract column by column) have none.
9. Pakistan Shia (D-028): recorded as convention a6 (Leva/Qum 16°/14°, Maghrib 4°, secondary only); no Pakistani
   Shia body publishes a method. Open: a printed jantri from a Shia institution; city answers name a6 at next check.
10. **0.3.0: standing x reproduction** (D-038, D-039), adopted 2026-12-04. Plan:
    `methods/data/review/plan_0.3.0.md`. Phase A (schema, grading, fitting) first, then B (upgrade known
    tables) and C (approved tables not yet read). **Done 2026-12-07** (D-040 to D-043): A 101, B 61, C 625,
    D 750.
11. **After 0.3.0:**
    - Phase D: the divided countries (Pakistan, India, federal Iraq, Nigeria, Lebanon), with each producer
      named as a timing source.
    - Phase E: mosque sampling, which needs owner approval.
    - The approved large tables: Jordan, SZGMC Al Ain, Qatar.
    - Better elevation sources (BPS, HCP).
    - Typing the evidence of Qatar's sanctions.
    - The KRG table images.
