# Changelog

## 0.1.0 (2026-11-29): first release

One record per city for 1,537 major cities in 237 countries: the authority that sets the prayer times, its
parameters, where each value comes from, the evidence URLs and a tier. Files: `world-prayer-methods-0.1.0.json`
(full records) and `.csv` (one row per city), attached to the GitHub release; rebuild with
`python methods/export.py 0.1.0`.

- Tiers: T1 22 cities (Turkey's Diyanet, Karachi's Banuri Town; Egypt's Dar al-Ifta table also passes), T3 189,
  T4 1,326, no T2. Most of the world is T4 because no national body states a method, or no source could be
  checked: the dataset says so instead of filling a guess.
- Every parameter has a provenance: `stated` (a verified quote says it), `filled` (from verified primary claims
  in city checks), `unsourced` (no verified quote; 33 values: do not rely on them).
- Fits of official timetables (what angles and offsets reproduce a published table) are given separately as
  evidence, never as parameters.
- AlAdhan's default for each location is included only for comparison and is labelled as not evidence.
- Changes since the review (DECISIONS.md D-007 to D-023): quote-check false negatives fixed; city evidence
  reaches the country; community bodies no longer lift a city above its country; 23 more official timetables
  compared; the 20 problem countries re-researched (unsupported values removed); city-name corrections in
  `city_corrections.json`.

Known gaps: 1,515 cities are uncertain (T3/T4 or disagreement). Open questions that are religious rulings
(high-latitude rules, precaution minutes, which body a city in a divided country follows) are listed for the
owner in `methods/data/review/owner_points.md` and the decision log; the dataset does not rule on them.
