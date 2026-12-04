# Plan: release 0.3.0, standing x reproduction (D-038, D-039)

The goal of 0.3.0 is that each city record answers two questions. Which schedule do people follow (standing,
S1-S4)? Can an app regenerate it (reproduction, R1-R4)? The design is in section 3 of
`methodology_review_2026-11-30.md`. T1-T4 and the `stated_*` provenance stay as columns.

The work has four phases, in order. Phase A is code only. Phases B and C are research by subagents (at most 8 at
once). Release 0.3.0 ships after phase C.

## Phase A: schema, grading and fitting (code, no research)

1. **Timing sources.** Add a record per country, `data/sources_timing/XX.json`. It lists the bodies that
   produce or approve a schedule. Each body gets:
   - roles: `computes`, `sanctions`, `publishes`, `followed_by`, each with its claims;
   - a type: `state_religious`, `state_technical`, `chartered_traditional`, `scholarly_or_madhhab`, `community`
     or `convention`;
   - validity: `valid_from`, `valid_to`, `superseded_by`;
   - scope: country, region (Malaysian states, the KRG) or city.

   Import the current authorities as timing sources, keeping their ids so city answers stay valid.
2. **Tables.** Extend the timetable records (`data/timetables/`) to hold:
   - rows from several cities and dates, each row with its place, date, printed columns and source;
   - a `transcription` field: `text`, or `ocr` with two transcriber ids. Only rows where both agree are used.

   Tables stay local and out of the release (D-038.4).
3. **Fitting.** Generalise `fit_timetable` into a single model fitted across all rows. The model has:
   - the Fajr and Isha angles, or an Isha interval;
   - the Asr school;
   - offsets per prayer, kept small;
   - rounding;
   - `seasonal[]` rules with date windows (Ramadan Isha +120).

   Validate out of sample: fit on one city's rows, test on the others. Record residuals per prayer and per month.
4. **Grades.** In `checks.py`, add:
   - `standing_grade(source, claims)`, following the S1-S4 table in section 3.3 of the review;
   - `reproduction_grade(fit, rows)`, with the D-039 tolerances;
   - the combined label: A = S1-S2 and R1-R2; B = S1-S2 and R3, or S3 and R1-R2; C = S3 and R3, or R4;
     D = S4.

   Unit tests for each rule.
5. **Provenance.** Model values get `stated_by_computer`, `stated_by_sanctioner`, `stated_secondary` or
   `fitted`. When a stated method and the fit disagree beyond tolerance, the record is flagged, not downgraded.
6. **Export.** In the release:
   - headline fields `standing`, `reproduction` and `grade`;
   - a `model` block holding parameters, provenance, residuals, seasonal rules and validity;
   - `timing_sources` for divided cities;
   - the old `tier` and provenance kept.

   The CSV gets matching columns.
7. **Back-fill from existing data.** Grade the cities already researched. Turkey, Bosnia and Karachi should
   come out S1 with R2. Check that no city loses evidence and that every T1 city scores at least B.

## Phase B: upgrade what we already have (reproduction)

These countries have a known table and need more cities, seasons or a Ramadan month to move from R2 or R3 to R1:

| Country | What to add |
|---|---|
| Turkey | a second city and two more seasons from namazvakitleri.diyanet.gov.tr |
| Bosnia | the same, from the Takvim |
| Egypt | a second city (Alexandria or Aswan) and season from the Survey or Dar al-Ifta; a source for the unified adhan |
| Morocco | a second city and season from the ministry's `horaires-YYYY-MM.js` files; a citation that ministry mosques follow it |
| Saudi Arabia | a Ramadan month of KACST data (records the +120 rule); the ministry's adhan instruction |
| Indonesia | Kemenag SIHAT tables for Bandung or Surabaya (elevation); the Muhammadiyah schedule as a second source |

## Phase C: approved tables not yet read (standing and reproduction)

About 100 cities are in this phase. One subagent per country runs these steps:
1. Map the producers and sanctions.
2. Get the table, by text or by OCR with two transcriptions.
3. Fit two cities across three seasons.
4. Record practice evidence and validity.

| Country | What the agent looks for |
|---|---|
| Palestine | the perpetual calendar |
| Syria | the ministry calendar of 2025 |
| Qatar | the Calendar House or Awqaf desk calendar |
| Kuwait | the Al-Ojairi calendar, plus a primary text for the 2006 cabinet decision |
| UAE | the Awqaf tables |
| Bangladesh | the Islamic Foundation's district tables |
| Oman | Oman's own tables |
| Algeria | the CRAAG or ministry table |
| Iraq | the KRG's unified adhan |
| Malaysia | the state zone tables, linking cities to their state |

Jordan joins this phase if the owner approves the 17.9 MB PDF.

Release **0.3.0** at the end of phase C. The release notes give the grade counts and what changed.

## Later (after 0.3.0)

- **Phase D: divided countries** (Pakistan, India, federal Iraq, Nigeria, Lebanon). Name each producer as a
  timing source: Dawat-e-Islami naqshas, Nizam-e-Salaat, Deobandi tables, Shia jantris, Sistani tables, the
  Sunni Endowment. Cities become S4 with named sources until shares are measured.
- **Phase E: minority countries.** These can only move through mosque sampling, which needs the owner's approval
  (a bulk fetch).

## Waiting on the owner

- Mosque sampling (phase E, and shares in phase D).
- Jordan's 17.9 MB PDF.
- Religious questions. Until they are answered, the release records tables as printed and marks these points
  provisional:
  - which printed column is which event;
  - whether printed precaution minutes are part of the time;
  - the default source in divided cities;
  - whether app defaults may fill S4 cities.

## Risks

- **Overfitting.** Keep the model minimal and validate it out of sample.
- **OCR errors.** Mitigated by two transcriptions and the fit residuals.
- **Cost.** Phase C is about 12 agent jobs; phase B about 6. Each job costs about 5% of a 5-hour window.
