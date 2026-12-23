# Changelog

## Unreleased

- Code only: a user's change of Fajr, Isha or Asr no longer alters the other prayers (D-176).
- Code only: in Norway's calendar Isha stays 40 minutes after Maghrib when the sun sets after midnight (D-177).
- Code only: a mosque's fixed Dhuhr time is not used on a day when Asr has begun by then (D-178).
- Code only, default times: seven Arctic Russian cities keep their real sunrise and sunset on the 32 days in ten years next to the polar days that took latitude 45 (D-179).
- Data: Paris has `isha_interval_min` 90 instead of 87; no default time changes (D-180).
- Code only: a user's night rule keeps the city's own minutes; a fixed adhan never falls outside its prayer's time (Dakar's Asr one minute later on about 11 days a year); Diyanet's calendar no longer
  jumps next to longitude 180 (D-181).
- Code only: Montreal's method no longer fails at far-away latitudes (D-182).
- Code only: Norway's calendar no longer fails far north of Tromsø (D-183).
- Code only: Diyanet's polar rule keeps the angles, Asr school and night rule a user has set (D-184).
- README: advice to leave out a city's fixed clock times when a user picks its method in another country (D-185).

## 1.0.1 (2026-12-23): rules for polar days, and settings for users

- **Polar days can follow five rules** (D-174, D-175): the Muslim World League's (default), latitude 45 already on very short and long days, the nearest place, Egypt's and Diyanet's.
  New: `event_method.polar` and `meta.event_method.polar_rules`, with sources.
- **Users can change every part of a method**: `meta.event_method.user_settings`, and `--polar` and `--set` in `methods/events.py`.
- No default time changes.

## 1.0.0 (2026-12-23): the final version

This closes the planned work on the dataset. Later releases will only correct errors, add local evidence or do the yearly upkeep (ROADMAP.md).
**It does not mean every city is certain:** 570 of 1,537 cities follow their own best source, 635 another source of their country, and 332 a convention
without local evidence. Each city's `event_method.basis` and `grade` say which.

- **Indonesia, 41 cities:** sunrise and Maghrib now count the height of the city, as the ministry's table does. In Bandung Maghrib was 4 to 5 min too
  early. New field `elevation_m` (D-172).
- **Arctic Russia:** on a few days a printed margin put Asr, Maghrib or Isha some minutes before the prayer it follows. No longer (D-172).
- **The release file is enough by itself:** `meta.event_method.fields` explains every field, and a test computes every city from the file alone.
- **Checked for 2027 to 2036** with the new `methods/ten_year_check.py`: 1,872,066 city-days, no missing time, none out of order.
- README has a guide to using the data.

Changes since 0.4.0 made before this:

- **No blank values** (D-163): every city has a dawn angle, a night rule and an Asr school. `event_method.assumed` lists
  the values that no source states.
- 332 cities rest on a convention (was 360): South Korea follows its federation's stated method and Tel Aviv follows Jerusalem.
- Southeast Asian countries without a source use their region's median (19.8/18.1); Eritrea and South Sudan use 18/17;
  Mongolia and North Korea get the Hanafi Asr; some territories, Macau and Armenia follow a named place.
- **New local evidence** (D-164): Georgia uses its Muslim administration's calendar (Diyanet's method), Burkina Faso its
  federation's Ramadan tables, Trinidad and Tobago the Darul Uloom's 2026 table (Hanafi Asr). The Maldives, still an estimate,
  use the table of a local app. Hyderabad follows its own mosque chart (Fajr and Maghrib later).
- The release file explains every high-latitude rule it uses (`meta.event_method.high_latitude`), so the times can be computed without reading our code.
- Birmingham, Manchester, Leeds, Glasgow, Liverpool, Leicester, Bristol, Newcastle and Edinburgh follow their own mosques' tables (D-171).
- Moscow, Saint Petersburg, Nizhny Novgorod, Rostov, Samara, Saratov, Krasnoyarsk and Krasnodar follow their regional muftiates' tables (D-170).
- Toronto, Ottawa, Calgary, Edmonton and Vancouver follow their own mosques' tables instead of 13/13 (D-169).
- Montreal and Winnipeg follow their own mosques' tables; Japan outside Tokyo uses standard Asr; Senegal uses its fixed Dhuhr and Asr (D-166).
- Nigeria outside Abuja, and nine countries around it, use 18/17; Côte d'Ivoire has its fixed Dhuhr and Asr (D-167).
- Ukraine: Fajr is 100 minutes before the printed sunrise all year, as its calendar prints; up to 43 minutes later in summer (D-168).
- **Needs time-zone data of late 2026:** British Columbia, Alberta and Manitoba no longer change their clocks.
- Czech Republic, Greece, Serbia and Liechtenstein use local tables; Switzerland and Lille get a sourced summer rule (D-165).

## 0.4.0 (2026-12-22): a time for every prayer

- **Every city has an `event_method`** (D-138, D-139): what to compute its six adhan times with, and the basis for it.
  - 546 cities: the measured model of the city's best source;
  - 15: values the source states, not checked against a table;
  - 616: another source or table of the same country;
  - 360: a regional convention. **This is no evidence of what local mosques do.** Show it to users as unverified.
- **`methods/events.py`** is the reference implementation, with high-latitude rules and a polar fallback.
- **Adhan habits:** places where mosques call at another time than the printed one (Turkey, Bosnia, Kosovo, Tatarstan,
  Tajikistan). Turkey's winter windows are dated and need a yearly check.
- **European common formula** of Diyanet (D-133, D-134), reproduced for Austria, Germany, the Netherlands, Belgium and
  Switzerland.
- **Norway and London** have their own seasonal rules (D-140).
- **Divided cities** also show their best-evidenced source (`best_source`); their grade stays D.
- **Grades:** A 168 cities, B 74, C 550, D 745.
- Kazan, Helsinki, Astrakhan, Kosovo and Sydney follow rules measured from their printed tables (D-144).
- Thailand, Bulgaria, Cyprus, Iceland, Luxembourg, Slovenia, Croatia and Mauritius follow their own official tables; Mauritius with its printed azaan times (D-145).
- Melbourne and Sydney follow their own main mosque body (D-146).
- South African Hanafi cities get the azaan times of 33 mosques instead of the start of the time; Delhi a provisional Dhuhr; Cape Town gets its own council (D-147).
- Dhuhr by the clock in Pakistan (official azan calendar) and, with low confidence, in India and Bangladesh; weekday rules; Asr corrected in Mangaluru and Myanmar (D-149).
- Paris follows the Grand Mosque's printed table, Panama City its Jama Mosque (D-150).
- Botswana, Lesotho, Mozambique and Zimbabwe follow published local tables (D-151).
- Côte d'Ivoire, Vilnius, Martinique, Toulouse, Copenhagen, Cayenne and Skopje follow tables or methods of their own bodies (D-153 to D-157).
- Bangladesh's adhan times come from the Islamic Foundation's Dhaka schedule: Dhuhr 12:45, Isha about 26 min after its start (D-158).
- Every city was checked every 61 days to December 2036: no missing time (D-152).
- Brunei: two misprints in the ministry's online table, found with its printed 2026 Taqwim, no longer skew the fit (Dhuhr was about 4 min early all year); Bahrain's official calendar now counts (D-160).
- Jerusalem follows the al-Aqsa perpetual timing that Palestine's Dar al-Ifta prints and approves: Fajr 6 to 9 min later and Maghrib about 3 min later than before (D-161).

## 0.3.0 (2026-12-07): standing x reproduction grades

Each city now answers two questions (D-038, D-039):
- **Standing (S1-S4):** do people follow this schedule?
- **Reproduction (R1-R4):** can an app regenerate it?

They combine into a grade from **A** to **D**. The tier (T1-T4) and the parameter provenance are kept as
columns.

- **Grades:**
  - A: 101 cities;
  - B: 61;
  - C: 625;
  - D: 750 (divided cities, or no known source).

  Before research added any sanction, usage or table evidence, the same rules gave A 0, B 32.
- **A by country:**
  - Egypt 21 and Turkey 21;
  - Algeria, Malaysia, Morocco and Oman, 10 each;
  - Saudi Arabia 8;
  - Bosnia 7;
  - Kuwait 4.
- **B by country:**
  - Indonesia 41;
  - Syria 10;
  - Qatar 6;
  - Palestine (Gaza) 3;
  - Kota Bharu (Malaysia) 1.
- **New fields:** `standing`, `reproduction` and `grade`, each with its reasons, plus a `model` block per city.
  The model block holds the fitted or stated parameters with their provenance, residuals per prayer, month
  and city, out-of-sample tests, seasonal rules and validity. Divided cities also list their candidate
  `timing_sources`. The CSV has matching columns.
- **Timing sources** (`methods/data/sources_timing/`): the bodies that compute, sanction, publish or are
  followed for each schedule, with typed evidence. Research covered 16 countries in phases B and C.
- **Multi-city fits** of the sources' own tables, with out-of-sample tests:
  - **Text tables:** every row is found in the cached page.
  - **Scanned tables:** read twice, independently, and a row is used only where both readings agree.

  The tables themselves stay local and are not redistributed (D-038.4).
- **Engine conventions:**
  - Diyanet takes the sun's position once per date (D-041).
  - An elevation term applies where a table maker corrects for height, as Indonesia's Kemenag does (D-043).
  - A source can publish another body's schedule: Kuwait's ministry publishes the Al-Ojairi calendar (D-042).
  - A city that the national model does not reproduce is capped at R3 (D-042).
- **Open owner questions:** in `methods/data/review/owner_questions_2026-12-07.md`. Printed columns and printed
  precaution minutes are recorded as printed and marked provisional.

## 0.2.2 (2026-11-30): correction of the T1 tier

**Correction.** Releases 0.2.0 and 0.2.1 listed 92 T1 cities as "reproduced with the parameters the authority
states". For 63 of them (Indonesia, Saudi Arabia, Morocco, Western Sahara) the authority's official timetable
is indeed reproduced, but the Fajr/Isha values come only from secondary sources (apps, blogs, aggregators):
the authority itself does not state them. An independent review found this (D-037).

- T1 now needs the official table reproduced AND every Fajr/Isha value stated by the authority itself AND a
  complete method: **T1 29** (Turkey 21, Bosnia 7, Karachi 1), T2 0, **T3 182**, T4 1,326. Cities whose official
  table is reproduced by secondary values keep that information: `official_timetable_fit.reproduced_within_2_min`
  and the CSV column `official_timetable_reproduced`.
- T2 corroboration must come from independent domains: apps, calculators and app stores do not count.
- A fit counts as an official timetable only when the table is on the authority's own site
  (`source_is_authority_own`). Copies on app sites are evidence only.
- `parameter_provenance` now says `stated_primary`, `stated_secondary`, `filled` or `unsourced`. Before,
  numbers were `stated` whenever any claim supported them. New CSV column `secondary_parameters`.
- Open owner questions are collected in `methods/data/review/owner_questions_2026-11-30.md`. The review report
  is `methods/data/review/review_2026-11-30.md`.

## 0.2.1 (2026-11-30): more archived evidence

- Internet Archive (D-025): a second round of Save Page Now requests saved 180 more cited pages. Now 743 of
  934 cited pages have a Wayback snapshot (544 within 90 days of our check), and 72% of evidence links in the
  export carry an `archive_url` (was 58%). Of the 3,511 verified quotes on archived pages, 3,400 (97%) are
  also found in the snapshot. archive.org refused further anonymous captures after about 200 a day; the
  remaining pages (mostly Wikipedia and some news sites) will be retried later.
- City answers re-checked against the round B authority records (D-036). No tier changes: T1 92, T3 119,
  T4 1,326.

## 0.2.0 (2026-11-30): official timetables and archived evidence

- Tiers: T1 92 cities (was 22), T3 119, T4 1,326. New at T1, each because the authority's own published
  timetable is reproduced within 2 minutes by the parameters it states: Indonesia (41), Morocco (10), Saudi
  Arabia (8), Bosnia (7), Western Sahara (4) (D-027, D-031, D-032).
- Rule changes:
  - An authority's own timetable that passes the comparison outranks secondary claims stating other values;
    a disagreeing primary claim still blocks it (D-032).
  - The row check reads tables that print hour and minute in separate columns (D-031).
- Internet Archive (D-025): each evidence link carries `archive_url`, a Wayback snapshot (58% of links so
  far), and `archive_quotes_found`, how many verified quotes were found in that copy (94% overall). More
  snapshots are being requested.
- Re-research (D-026 to D-035):
  - Cities in eight countries with new authority records were re-checked, and 55 Indian cities against the
    regional bodies.
  - Pakistan's Fiqh-e-Jafaria convention is recorded.
  - China, Russia, Nigeria, Bangladesh, Iraq, Palestine and Azerbaijan were re-researched, as were the T3
    authorities. None of the large T4 countries' bodies states angles on a readable page, so they stay T4.
  - Algeria drops to T4: its Isha value rested on an app, and an astronomers' statement contradicts it.
- New owner questions: whether a table without Asr/Isha (Iran, Iraq's Sistani tables) can count for T1;
  Jerusalem's body; Moscow's two muftiates; Algeria's Isha; Bangladesh's precaution minutes.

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
