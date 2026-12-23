# Decision log

Every decision about scope, evidence, rules and publishing, with its reason and sources. Newest last. Decisions
were made by Claude on the owner's instruction of 2026-11-28 ("do a deep search, then use your best judgement;
document every decision"), except where marked *owner*. A decision can be reopened: add a new entry that
supersedes the old one, never edit history.

**Standing limit.** This dataset records what each authority *practises* (a fact, with sources). Where a
question is a religious ruling (for example, which high-latitude rule an app should apply where no authority has
ruled), the dataset lists the options with their sources and does not rule.

## Earlier decisions (made in Game Pause issue #9, before this repo existed)

- **D-000a** *(owner)* Religious technicalities are never decided by the tooling or by an AI; they are researched
  from institutional sources, cited, and left to the owner. Unsourced interim behaviour is marked provisional.
- **D-000b** *(owner)* AlAdhan's per-location default method is not evidence of local practice; it only seeds
  the comparison (see `README.md`, method caveat).
- **D-000c** *(owner)* Every claim needs one URL and one verbatim quote that a script finds in the downloaded
  page; tiers T1-T4 follow the rules in `methods/README.md`.
- **D-000d** *(owner)* Ask before downloading; keep downloaded files. Never weaken TLS checks. A few sites that
  refuse our user agent are fetched with curl's default agent (`DEFAULT_UA_DOMAINS` in `methods/methods.py`).
- **D-000e** *(owner)* The local Qwen worker is paused; Claude subagents do all jobs, at most 8 at once, keeping
  the 5-hour usage window under 80%.

## 2026-11-28

- **D-001** *(owner)* Data gathering becomes its own project and public repository (`hosam95/world-prayer-methods`).
  Goal: the most reliable worldwide dataset of prayer-time calculation methods. The Game Pause Unity package will
  consume the published dataset instead of holding the pipeline.
- **D-002** Repository layout: the former `Game Pause/CityData` folder becomes the repository root unchanged
  (`methods/`, `sampling/`, `build_city_list.py`, ...), so every script runs with no path changes. The original
  folder stays in place in Game Pause until the owner removes it. Documents still say `CityData/` in places; read
  it as the repository root.
- **D-003** What is published. *Published:* code, prompts, tests, the city list, AlAdhan's method choice per city
  (`sampling/data/city_methods.json`, small derived facts), every claim (URL plus a short verbatim quote), fetch
  metadata with SHA-256 hashes of each page, all judgments, reviews and this log. *Not published, kept locally:*
  cached copies of web pages (`methods/data/sources/raw|text`, about 100 MB of other publishers' content), the
  UN and GeoNames downloads (`raw/`), the AlAdhan year samples (`sampling/raw`, `sampling/data/shards`, 700 MB),
  and agent scratch folders. Reasons: (1) GeoNames is CC BY 4.0 and only needs attribution
  ([readme](https://android.googlesource.com/platform/external/geonames/+/7a853d30915d91f323de5649b130afbd00e609de/export/dump/readme.txt));
  (2) AlAdhan's [terms page](https://aladhan.com/credits-and-terms) says the API is free and offered as is but
  neither permits nor forbids redistribution; (3) the UN WUP site points to UN terms we could not read
  (automated access refused), so the original files are not redistributed, only derived facts with attribution;
  (4) web-page copies are other publishers' works: the hashes let anyone confirm a quote against the live page,
  and the size stays small. Anyone can rebuild the caches with `methods.py fetch --go` and the sampler.
- **D-004** Licence: code MIT; our data and annotations CC BY 4.0; third-party quotes and source data keep their
  own terms (see `LICENSE`).
- **D-005** The "uncertain set" is defined as in issue #9: every city with tier T3/T4 or a disagreement (1,515
  of 1,537 at the time of writing). The stricter `needs_human` column stays as information. It is currently
  yes for every city because any doubt raised in research sets it, so it does not narrow anything.
- **D-006** Phase F review: all 237 countries were spot-checked offline (not just a 10-20% sample), because
  T4 alone covers 218 countries. Results: `methods/data/review/` (`summary.md`, `owner_points.md`); 20 countries
  with problems, 13 tier disagreements. Reviews change no judgment; fixes go through the pipeline (see
  `ROADMAP.md`).

## 2026-11-29: pipeline fixes from the review (ROADMAP step 1)

Effect of D-007 to D-010 together: T3 289 → 268 cities, T4 1,226 → 1,247, T1 unchanged (22). Kazakhstan's 10 cities
and Western Sahara's 4 country records gain T3; 31 cities in the US, Canada and Australia drop from T3 to T4.

- **D-007** Quote check: wiki citation markers (`[4]`, `[a]`, `[citation needed]`) and the spaces extraction puts
  inside brackets or before punctuation are ignored on both sides. A quote of at least 30 non-space characters
  also passes when it matches with all whitespace removed, because extracted text joins table cells and widget
  labels ("Valgenby"). Reason: the review found correct quotes rejected this way (BN, NR, LI, DK, HR). The match
  is still the exact character sequence, so a different text cannot pass; short quotes keep the strict check.
  Measured on all 1,500 distinct quotes: 19 rejected → verified, none the other way; each of the 19 was read.
- **D-008** City evidence reaches the country. Claims about a country authority made in its cities' answers
  count for that authority's tier (tagged `from_city`). A parameter the country answer left null is filled when
  every verified *primary* claim stating it agrees (`parameters_filled`, with the URLs); a stated value is never
  overwritten, and disagreement stays T4. Reason: deep checks found evidence the country job missed (Kazakhstan's
  QMDb `prayTimes.js` gives Fajr 15°/Isha 15°; Iceland's 90-minute Isha). Secondary claims never fill a value,
  so Montenegro's portal (19.5/17.5, secondary) stays a hint; Luxembourg's and Malaysia's city claims state no
  new number. An authority whose city list holds every major city of its country counts as national for the
  country tier (Kazakhstan, Western Sahara).
- **D-009** A city that inherits a non-national authority which does not list that city is capped at its
  country's tier. Reason: the tier measures evidence for a method, not that the method applies to the city; a
  community body in Sydney says nothing about Canberra (US, Canada, Australia). Mali is unchanged: both its
  bodies are national, and the city inherits the one it follows.
- **D-010** Scope typing is not corrected by hand. The review found national umbrella bodies typed "community"
  (BI, BJ, BW, CF, CG, MG, MN, NZ, LR, KE, ...). None has Fajr/Isha parameters, so no tier changes, and the
  evidence for "national" is secondary in every case. The country reason now lists what was found
  (`no authority typed national; found: a1 community (T4)`) instead of "no national authority". Re-research
  (ROADMAP step 3) fixes scope at the source.
- **D-011** Parameter values that no verified claim states are listed per authority (`parameters_unsupported`;
  5 of 217 authorities: AE.a2, CA.a1, ER.a1, NE.a1, SI.a1). They stay in the record as the agent's answer, but
  the release export must mark them as unsourced. Claims whose quote does not support their `about` category
  (94 review notes) change no tier, because tiers use only the numbers a quote contains; they are left to
  re-research rather than a text rule that would guess at meaning.

## 2026-11-29: official timetables (ROADMAP step 2)

- **D-012** The timetable job now looks beyond each authority's `official_timetable_url`: it also tries the pages
  of the authority's verified *primary* "timetable" claims in the country and city answers, and uses the first
  cached page with at least 24 printed times. The T1 check reads the candidate page that holds the extracted rows.
  Reason: the review found official tables cached but never compared (Kazakhstan's API, Albania's KMSH calendar,
  Chile, Sri Lanka, Mauritius, ...). Only primary pages qualify, so an app's table never becomes an "official
  timetable". This added 23 records (53 in total); 60 authorities still have a URL but no cached page with
  times (JavaScript pages, scanned PDFs), 104 have no timetable URL at all.
- **D-013** The subagent briefs now point at this repository (`F:\Projects\world-prayer-methods`) instead of the
  Game Pause folder.
- **D-014** Results of the 23 new timetable records (subagents copied rows from the cached pages, offline):
  16 with verified rows, 7 without (Sri Lanka and Sweden print no full date, Russia's DUM RF page has no
  Gregorian date, Oulu has no sunrise column, Uzbekistan's widget has no labels, Ukraine's PDF text runs column
  by column, Albania's rows did not verify). Egypt's Dar al-Ifta table (Cairo) passes T1 with its stated 19.5°/17.5°.
  Kazakhstan's QMDb table (Aktau) fits Fajr 15.0°/Isha 14.9° with sunrise −3 and Dhuhr/Asr/Maghrib +3; it fails
  T1 only because no source states those offsets. Fits are never turned into parameters (D-000c); they are
  listed for the owner in `methods/data/review/timetable_fits.md`. Rows the agents had to infer are not promoted:
  a place not printed on the table (Kosovo, Portugal's Braga, Western Sahara's excerpt with Rabat only) gives
  no city, so no comparison. Choices that are religious (Kosovo's table prints *Imsaku* 20 minutes before
  *Sabahu*; Mauritius prints *Soubh Sadiq* 10 minutes before the Fajr "Début") are recorded in the answers'
  notes and left to the owner.

## 2026-11-29: re-research of the problem countries (ROADMAP step 3)

- **D-015** *(owner: usage standard)* Long multi-round work proceeds without asking between rounds while the
  5-hour usage window stays under 80%; when the next round would cross it, work pauses until the reset.
- **D-016** Re-research brief `methods/prompts/agent_brief_reresearch.md`: one subagent per country reads the
  review issues and the current claim statuses, searches deeper (about 15 searches, 25 fetches, in the
  country's own languages) and overwrites the authority and parameter answers. Ids stay stable (same
  organisation = same id, new bodies get new ids, an old id is never reused for another body) because city
  answers and carried-over verified claims refer to them. The old answers stay in git history; verified claims
  of the old run are carried forward by the pipeline (`earlier_claims`). Round 1: Bangladesh, Nigeria,
  Pakistan, India (largest and Muslim-majority first).
- **D-017** Rounds 1-2 results (Bangladesh, Nigeria, Pakistan, India, UAE, Oman, Kazakhstan). Unsupported values
  were removed, not replaced: Pakistan's Ministry of Religious Affairs publishes no method (its 18°/18°/Hanafi came
  from a private site and PrayTimes), so 31 Pakistani cities go from T3 to T4 while Karachi's Banuri Town
  timetable stays T1; Oman's ministry states no method (the old Isha "90 min" contradicts its own tables, which
  run 71-83 min after Maghrib), so its 10 cities go to T4; the UAE's 19.5°/90 min (from a rejected claim) is gone.
  Added bodies: Nigeria's NSCIA, India's regional bodies (Samastha Kerala, Imarat Shariah, Srinagar's Anjuman
  Auqaf), Pakistan's Dawat-e-Islami, the UAE's Sharjah department and Sheikh Zayed Grand Mosque calendar.
  Kazakhstan's QMDb is now national with Fajr 15°/Isha 15°/Hanafi from its own pages (T3: one domain). Agents'
  own back-fits of official tables (Bangladesh ≈18°/18°, Oman ≈18°/18°, UAE ≈18°/18°) stay in notes only, as
  D-000c requires. Religious choices found (Bangladesh's 2015 precaution minutes vs the 2025 rule dropping them
  for Sehri, Fajr adhan and Iftar; QMDb's AngleBased high-latitude rule and offsets stated only in a script) are
  listed for the owner.
- **D-018** The quote check reads Bengali and Devanagari digits like Arabic ones, and `github.io`/`gitlab.io`
  pages count as secondary (a GitHub Pages copy of a Kerala timetable was typed primary).
- **D-019** Round 3: Niger and Eritrea. Both had an app default (18°/17°) carried as the national body's method;
  both are now national bodies with null parameters (Niger: Islamic Council of Niger; Eritrea: the Mufti and
  Higher Assembly added beside the Department of Religious Affairs, which only regulates). No body in either
  country publishes a timetable or method, so their cities go from T3 to T4. Whether an app default should stand
  in is a religious/practical choice left to the owner.
- **D-020** Round 3: Sierra Leone. The Inter-Religious Council (national) is an interfaith umbrella that publishes
  no prayer times; the app default 18°/17° it carried is removed. Three Sunni community bodies are recorded; none
  publishes a timetable or method. Its cities are T4.
- **D-021** Round 4: Tajikistan, Turkmenistan, Yemen, South Africa, Ukraine. Values copied from aggregators
  were removed (Tajikistan's 18°/17° came from a site that says it copies the official table; the agent found the
  official 2026 table uses Isha = Maghrib + 90 min every day, a fixed 12:40 Dhuhr and a Fajr no single angle fits,
  all recorded in notes because the Islamic Center never states them). New bodies: Turkmenistan's Muftiate
  (approves the fasting calendar for every province; an embassy page says so), Yemen's Sanaa-based General
  Authority for Awqaf (typed region: created by the Houthi Supreme Political Council in 2021, its own archived
  page says so) beside the recognised government's ministry in Aden, and South Africa's Jamiatul Ulama (Johannesburg),
  whose own site states MWL 18°/17°. Which body a city in a divided country follows (Yemen, Ukraine's two
  muftiates, Gauteng in South Africa) is recorded as a doubt; the dataset lists the bodies and does not choose.
  Tajikistan's two differing city-offset notes (Tajik vs Russian/English/Arabic editions) are both recorded.
- **D-022** Round 5: France, US, Australia, Iceland, Montenegro (step 3 complete, 20 of 20).
  France: the Grande Mosquée de Paris states no method and its 2026 tables do not fit 18°/18° (the agent's
  fit: Isha = Maghrib + 87 min, a seasonal Fajr close to the Moonsighting Committee formula), so a1 has null
  parameters and Paris no longer inherits 18°/18°; the CFCM is recorded as national (its own self-description)
  with no times, which keeps France T4. US: five community bodies with their own statements (FCNA/ISNA 15°/15°,
  the Moonsighting Committee's seasonal rule, Houston's ISGH, the Shia I.M.A.M. with Fajr 18° and Maghrib 4.5°,
  the Shariah Board of America 18°/18°); no national body, so US cities are T4 under D-009 even where a body is
  T2/T3. Australia: AFIC publishes no times (its whole sitemap was checked), so the app's 18°/17° is gone; the
  Islamic Council of Victoria and the Lebanese Muslim Association (Sydney) are added with their own timetables.
  Iceland: the main association states Isha = Maghrib + 90 min all year because of the latitude (primary); no
  body states a Fajr angle. Montenegro: `monteislam.com` is accepted as primary because the page calls itself
  the official portal of the Islamic Community and Wikipedia lists it as the Community's site; it states
  19.5°/17.5°/standard Asr, which the Podgorica table fit (19.2°/17.7°) supports. The country is T3 (one domain).

## 2026-11-29: city-list data errors (ROADMAP step 4)

- **D-023** City ids are never changed: they are keys into the shards, the city files, every answer and the
  manifest, and they are treated as opaque keys. Corrections go to `city_corrections.json` (name plus note),
  applied by the release export. Of the six items the review raised, one is a source error: UN WUP 2025 F21
  labels Cuttack (Odisha) "Cape Town", so IN/cape-town gets the name Cuttack. Kasaï-Oriental is a province label
  for Mbuji-Mayi; VN/a-nang is a slug artefact of Đà Nẵng; Hong Kong's "Tamar" point is 4 km from the site,
  under 0.3 minutes for prayer times, so it is kept; IN/maharajganj is the Bihar town (Siwan), and answers that
  discuss Uttar Pradesh are wrong about the town. Somalia's Borama issue is a wrong region name (Togdheer for
  Awdal) inside an answer's text, not the list, and is left to the next city check.

## 2026-11-29: first release (ROADMAP step 5)

- **D-024** Release 0.1.0: `methods/export.py` writes one JSON record and one CSV row per city (authority,
  scope, parameters, per-parameter provenance, verified evidence URLs primary first, official-timetable fit,
  other authorities in the country, review flags, AlAdhan default labelled "not evidence", corrected city
  name). Provenance: numeric values are `unsourced` when no verified quote contains them (D-011); Asr school,
  offsets and high-latitude rule are `stated` only when a verified claim of that authority says it supports
  them, otherwise `unsourced` (claim summaries now record the supported keys). The files are attached to the
  GitHub release, not committed (`release/` is git-ignored), so the repository stays small and each release
  is a fixed snapshot. Version 0.x signals that most cities are still uncertain.

## 2026-11-29: Internet Archive copies (ROADMAP step 7)

- **D-025** The owner chose to check existing snapshots and request new ones wherever possible. `methods/archive.py`
  handles every cited page we fetched successfully (an error page is no evidence): `check` looks up the newest
  HTTP-200 Wayback snapshot (CDX API); `save` asks Save Page Now for a fresh one when no snapshot lies within
  90 days of our fetch, so the archived copy shows the page as we checked it (12 s between requests, 5 min
  back-off on HTTP 429, two attempts per page); `verify` downloads the raw snapshot and re-runs the quote check
  on every claim verified against the live page. Records live in `data/sources/archive/`, apart from the fetch
  meta. The export adds `archive_url` and `archive_quotes_found` (found/verified) to each evidence link. The
  archive copy is a backup, never a tier input: a quote missing from a snapshot does not change a status.

## 2026-11-29: city re-checks after the re-research (ROADMAP step 6)

- **D-026** `methods.py worklist --stage citygroup --redo XX,...` puts every grouped-checked city of the listed
  countries back into grouped checks. Countries: PK, TM, YE, US, FR, ZA, UA, IN, whose authority records changed
  in step 3. Deep single-city checks (`via: single`) are kept: they are more detailed than a grouped answer, and
  the stable authority ids (D-016) keep their authority choices meaningful. That leaves 11 groups, 67 cities.
  India's 172 deep-checked cities are not refreshed by this step, though they predate the regional bodies added
  in step 3; refreshing them is a separate roadmap item. The redo worklist is saved as `citygroups.redo.jsonl`,
  because group ids are numbered after every id already used, so rebuilding the worklist would shift them.
  The saved copy is restored before the answers are imported.
- **D-027** Timetables (ROADMAP step 8): a subagent looked for plain-HTTP copies of the five tables without rows,
  on the authorities' own sites only, and added each as a primary "timetable" claim. Sweden (islam.nu's monthly
  PDF export, ISO dates) fits 17.9°/16.9°. Sri Lanka (ACJU's Ramadan 1448 sheet for Zone 01; year from the sheet
  heading, since the monthly PDFs print none) fits 19.7°/18.2°. Neither body states parameters, so both are
  evidence only (D-000c). Western Sahara: the Moroccan ministry's data file (`horaires-2026-11.js`, year and
  month in its header, day = row position) reproduces the stated 19°/17° for Laayoune within 2 min, so the
  four EH cities become T1. Row-position dates are accepted because the header fixes year and month and the
  rows are consecutive days; the agent's note says so in the answer. Russia's DUM RF publishes only an image
  calendar, and Ukraine's PDFs extract column by column: nothing to compare. Totals: T1 26, T3 185, T4 1,326.
- **D-028** Pakistan, Shia (ROADMAP item 9): about 18 searches in Urdu and English found no Pakistani Shia body
  that publishes a method or timetable. Bodies searched: Shia Ulema Council, MWM, Tehreek-e-Jafaria,
  Wifaq-ul-Madaris al-Shia, Jamia al-Kauthar, ISO, Sistani's office. Newspapers print Fiqh-e-Jafaria columns,
  and portals name the Leva Institute (Qum) method: 16°/14°, Maghrib 4°. So the record gains `a6` as a
  community *convention* (like `a3`), not a body, and the claims behind it are secondary (T3 for the authority).
  Daily Pakistan instead uses a flat rule (Sehri 10 min earlier, Iftar 10 min later than the Hanafi table). That
  difference stays in the record's doubts. Which convention Shia users follow is for the owner; a printed jantri
  from a Shia institution would settle it. The country stays T4: its national bodies (MoRA, Ruet-e-Hilal) state
  no method. City answers can now name `a6` at their next check.
- **D-029** India, regional re-check (ROADMAP step 6, open part): only cities that could fall under the regional
  bodies added in step 3 were re-checked one by one: Samastha Kerala (a3), Imarat Shariah Bihar, Odisha &
  Jharkhand (a4) and Jama Masjid Srinagar (a5). The 55 cities were chosen by coordinates; the agents confirmed
  each state. The other 117 Indian cities have no new body to consider and keep their checks. Results: 8 Kerala
  cities are covered by the Samastha-approved per-town table, which states no angles. The Bihar, Jharkhand and
  Odisha cities fall in Imarat Shariah's region, but it publishes no timetable or method online. Srinagar follows
  the Jama Masjid yearly calendar (method unknown). Border cities in Tamil Nadu, Karnataka, West Bengal,
  Chhattisgarh and Uttar Pradesh stay split between Deoband and Dawat-e-Islami. No tier changed (all 172 T4).
  Leads for later: an independent Imarat-e-Shariah for Odisha (since 1964; nothing online found); the
  coordinates and population of IN/rajmahal look like a wider area.

## 2026-11-29: weekly push toward T1

- **D-030** The owner asked to use the rest of the week's limit well. The largest gain is T3 → T1: 30 authorities
  state Fajr/Isha parameters but have no readable official timetable, or one their stated values do not
  reproduce (216 cities, 185 of them T3). Brief `prompts/agent_brief_timetable_hunt.md`: find the authority's own
  plain-HTTP timetable (or data file) and any precaution minutes it states, append them as primary claims, and
  never fill a value from a fit. Then the large T4 countries are re-researched with the step-3 brief, in order of
  city count: China, Russia, Nigeria, Bangladesh, Iraq, Palestine, Azerbaijan. Order follows cities gained per subagent.
- **D-031** Results of the timetable hunt (D-030). The 7 subagents found official plain-HTTP timetables for 13
  authorities. Three now pass T1: Indonesia (Kemenag's SIHAT data for Jakarta, the record's 20°/18°), Saudi
  Arabia (KACST's Umm al-Qura month data for Riyadh, 18.5° and Isha 90 min) and Bosnia (the Rijaset's 2026
  takvim, computed for Sarajevo per the takvim's own statement, with the temkin minutes on file). T1 goes from
  26 to 82 cities. Two cases were accepted on purpose. Saudi Arabia's page identifies the place only by Riyadh's
  coordinates in the request; Bosnia's calendar pages print no place, but the Rijaset's takvim says they are for
  Sarajevo. Both are recorded in the answers' notes. Rule change: `checks.row_in_text` also accepts tables that
  print hour and minute in separate columns (Bosnia: "5  35"), only as a fallback with spaces alone between
  the six times (tests in `test_row_spaced.py`). Still failing:
  - Malaysia: +2/+3 min ihtiyat that JAKIM's almanac does not state.
  - Morocco: the Western Sahara record carries the ministry's offsets, but Morocco's own answer does not.
    Both use one ministry file; a params fix is queued.
  - Johannesburg: the Asr school is not stated.
  - Stockholm (Islamiska förbundet): the page has Diyanet-like minutes nobody states.
  - Dublin: the table switches its summer rule in August.
  Austria's page does not show its city. Iran's Institute of Geophysics PDF (Tehran, archived copy, since the
  site sits behind a browser check) has no Asr or Isha column; whether a 4-prayer table can count for T1 is an
  owner question. Kazakhstan, Kyrgyzstan, Kuwait, Montenegro, Belgium, Mali, France (MdF) and Algeria
  (geo-blocked) found nothing new. Jordan publishes a 17.9 MB annual calendar PDF, over the 15 MB fetch limit,
  that may state its minutes. In IR.a1 the agent removed `maghrib_angle` from the `supports` of an
  already-rejected claim whose quote gives 4.5 only in words, so that the file passes the schema check.
- **D-032** An authority's own timetable outranks disagreeing secondary claims. Morocco's ministry data file is
  reproduced within 2 min by 19°/17° with the offsets now on record. Its offsets were added from the claim
  already verified for Western Sahara (same ministry, secondary bladi.net). Yet the authority was T4, because
  one French blog (aw9atsalat.com) says 18°/18°. Rule: when the official-timetable comparison passes, verified
  *secondary* claims that state other values no longer count as a disagreement; the reason is kept in the tier
  reasons. A disagreeing *primary* claim still makes the authority T4 (tests in `test_tier_timetable.py`).
  This is a rule about weighing evidence, not a religious ruling: the times themselves come from the ministry.
  Morocco's 10 cities become T1, and no other authority changed tier. Totals: T1 92, T3 129, T4 1,316.
- **D-033** Round B re-research of the largest T4 countries: China, Russia, Nigeria, Bangladesh, Iraq, Palestine,
  Azerbaijan (330 cities). The common result: none of their bodies states Fajr/Isha angles on a page we can read,
  so all stay T4. Records are now more accurate:
  - **China:** the China Islamic Association publishes only a date calendar. An unofficial nationwide county
    table (islam.org.hk, 15°/15°, its compiler earlier wrote 18°/18°) and a Xining mosque are recorded.
    Timetables circulate on WeChat or as images.
  - **Russia:** DUM RF becomes `community`, since no primary text says it is national. The Tatarstan muftiate
    states a summer Isha rule (sunset + 1h30). Moscow is flagged, because DUM RF and TsDUM differ there. The far
    north has no stated high-latitude rule outside Tatarstan.
  - **Nigeria:** NSCIA states only its moon-sighting role. The Abuja National Mosque is added, with a daily
    table that fits about 19.5°/17.5° (evidence only).
  - **Bangladesh:** the Foundation's own notices are quoted. Its current daily schedule seems to have dropped
    the 2015 precaution minutes (owner point).
  - **Iraq:** Sistani's office states Fajr 18° and Maghrib 4.5° (primary) and publishes readable per-city
    Ramadan tables without Asr/Isha. The Sunni and Shia Endowments and the Kurdistan ministry are added. Iraqi
    city answers refer to old ids and need a re-check.
  - **Palestine:** four bodies are recorded, and one approved fixed calendar ("Al-Aqsa timing") is reported but
    not found. Jerusalem's body is an owner point.
  - **Azerbaijan:** the Caucasus Muslims Board's table fits about 16°/14.5° with a Ja'fari Maghrib, but it is
    stated nowhere and published only as images. A Sunni community (İslam Evi) with a different table is
    recorded.
  Where a 4-prayer table could count for T1 (Iran's Institute of Geophysics, Iraq's Sistani tables): owner
  question.
- **D-034** Round C (brief `prompts/agent_brief_corroborate.md`) targets the T3 authorities. Some already have a
  primary statement but only one domain: Malaysia, Kuwait, Montenegro, Portugal, Algeria, Tunisia (2),
  Kazakhstan, Kyrgyzstan, Austria. Others have no primary statement: Egypt's survey authority, Iran,
  Jordan, Afghanistan. Corroboration must be independent: another official body, an academic source, a reputable
  newspaper, or the body's second domain. Prayer apps and calculators, and pages that copy them, do not count,
  because they copy each other (as AlAdhan's defaults did for the original records). Archived `id_` copies of
  an authority's own pages count as primary when the live page is unreachable (precedent: RO.a1, SI.a1).
- **D-035** Round C results: no tier went up, and Algeria went down.
  - **Malaysia:** the Selangor and Federal Territory mufti offices state 18° for Isha and Fajr (secondary,
    independent domains). JAKIM's own Isha statement and per-prayer ihtiyat were not found, so Malaysia stays T3.
  - **Algeria:** a statement by 23 Algerian astronomers (many from CRAAG, which drafts the ministry's
    timetable) gives Fajr and Isha both 18°. The record's Isha 17° rested on IslamicFinder alone. The claims now
    disagree, so Algeria is T4 (10 cities) until an official Algiers timetable or the owner settles it. This is
    a correct demotion: the old T3 rested on an app.
  - **Egypt (survey authority) and Jordan:** Dar al-Ifta's fatwa (19.5°) and a 2015 academic study (Fajr 18°)
    are added as secondary claims. Neither body's own statement was found.
  - **Tunisia:** both official sources measure about 18°/18° but state nothing.
  - **No independent second source:** Kazakhstan, Kyrgyzstan, Austria, Kuwait, Montenegro, Portugal. For these
    the authority's own site is the only statement; T2 would need a written enquiry to the body.
  - **No primary text:** Iran (the methodology page is behind a browser check and empty in the archive) and
    Afghanistan (images only).
  Totals: T1 92, T3 119, T4 1,326.
- **D-036** City re-checks after round B (same method as D-026; saved worklist `citygroups.redo2.jsonl`). 71
  grouped cities were re-checked in Azerbaijan, Bangladesh, Nigeria, Palestine and Russia, plus all 16 Iraqi
  cities one by one, because their answers used old ids. Results:
  - Abuja follows the National Mosque's table.
  - Zaria is a split city (headquarters of the Shia Islamic Movement).
  - The Bangladesh cities follow the Islamic Foundation's district schedules.
  - Azerbaijan follows the Caucasus Muslims Board's selector; the West Bank follows the approved national
    calendar.
  - Krasnodar gets a regional muftiate (no timetable).
  - Iraq: the Kurdistan cities follow the KRG's centralised adhan. The federal cities are community splits:
    Sistani's per-city tables for Shia mosques (20 cities listed on sistani.org); the Sunni side is unknown,
    since the Sunni Endowment publishes nothing readable.
  No tier changed (these countries have no national body stating a method). Totals: T1 92, T3 119, T4 1,326.

## 2026-11-30: correction after the independent review

- **D-037** An independent review (`methods/data/review/review_2026-11-30.md`) found that T1 never checked where
  the values came from. Any verified primary claim, even one only about the timetable itself, plus a passing
  timetable comparison was enough. So Indonesia, Saudi Arabia, Morocco and Western Sahara (63 cities) were T1 on
  values that only apps and blogs state. Releases 0.2.0 and 0.2.1 called these "the parameters it states": that
  was wrong. Rules from now on:
  1. **T1** needs the authority's own published timetable reproduced within 2 min AND every Fajr/Isha value
     stated by a verified primary claim AND a complete method (a Fajr and an Isha value). A table reproduced
     only by secondary values gives T3, with the reason in `tier_reasons`; the release still reports the
     match under `official_timetable_fit` and the CSV column `official_timetable_reproduced`.
  2. **T2** needs a complete method and two *independent* domains. Apps, calculators, aggregators, app stores
     and `.app` domains do not count (`checks.independent_domain`). This enforces what D-034 only stated.
  3. **Official timetable:** a timetable comparison counts as official only when the table is on a domain
     where the authority has a verified primary claim (`source_is_authority_own`). Copies on app or
     aggregator sites (Bangladesh's kivabe.com, Kuwait's timesprayer.com) are fits, evidence only.
  4. **Provenance:** in the release, numeric values are no longer `stated` by default. They are
     `stated_primary`, `stated_secondary`, `filled` or `unsourced` (this fixes the city-authority bug, e.g.
     Winnipeg).
  Result: T1 29 (Turkey 21, Bosnia 7, Karachi 1), T2 0, T3 182, T4 1,326. D-032 stays: a passing official
  timetable still outranks *disagreeing* secondary claims, which is why Morocco is T3, not T4.
  Not fixed by code; listed for the owner or later work (`owner_questions_2026-11-30.md`):
  - Seasonal rules (Saudi Ramadan Isha +120 min) cannot be recorded yet.
  - Precaution minutes are handled differently per country.
  - A T1 is checked at one city in one month, then applied country-wide.
  - The 2-minute tolerance admits about 0.8°.
  - The same body is recorded differently across countries (Jordan in PS, Morocco/Western Sahara).
  - Some city-authority ids (`c1`) are reused within a country.


## 2026-12-04: two grades for 0.3.0 (owner decisions on the methodology review)

- **D-038** *(owner)* After the methodology review (`methods/data/review/methodology_review_2026-11-30.md`), the
  owner decided:
  1. **Standing x reproduction** replaces the single tier as the headline grade from 0.3.0. *Standing* (S1-S4):
     is this the schedule the city actually follows (sanction by decree, fatwa or resolution; operational
     evidence such as a unified adhan or state-run mosques; usage claims). *Reproduction* (R1-R4): does a
     calculation model regenerate that schedule. T1-T4 and the `stated_*` provenance stay as columns.
  2. **Fitted values are allowed**, always labelled `fitted` with their residuals, never shown as stated. This
     supersedes D-000c and D-014 for the reproduction model only; claims still need a URL and a verbatim quote.
  3. **OCR is allowed** for tables that exist only as images or PDFs, with two independent transcriptions of
     at least 14 dated rows; only rows where they agree are used.
  4. **Tables are not redistributed.** The dataset keeps links, archive snapshots, fits and residuals; table
     copies stay local, like cached pages (D-003).
- **D-039** Defaults chosen for the non-religious open points of the review (changeable by the owner):
  - **R1 tolerance:** every compared prayer within 1 min (2 min where the table rounds or truncates) at 2 or
    more cities x 3 or more seasons, a Ramadan month included where a seasonal rule exists. R2: the same at one
    city over several months. R3: a stated method not checked against the table, or a one-month fit. R4: no
    usable model.
  - **Validity:** superseded methods (Turkey before 1983, Umm al-Qura Fajr before Dec 2008, Kedah before 2020,
    Syria before 2025) are recorded as history (`valid_to`, `superseded_by`), not as current alternatives.
  - **Independence** is judged by lineage (which body computes the times), not by domain; a faithful copy of
    the table is a copy, never corroboration.
  - Still waiting on the owner: mosque sampling (Mawaqit and mosque websites, a bulk fetch), Jordan's 17.9 MB
    PDF, and the religious questions (column-to-event mapping, printed precautions, defaults in divided cities,
    app defaults for S4 cities). The plan is `methods/data/review/plan_0.3.0.md`.


## 2026-12-04: 0.3.0 phase A, grading and fitting in code

- **D-040** Design choices made while implementing phase A of `methods/data/review/plan_0.3.0.md` (`methods.py
  grade`, `fit.py`, `checks.standing_grade` / `reproduction_grade` / `combined_grade`). All are defaults the owner
  can change; none decides a religious point.
  1. **Evidence kinds.** Claims get an optional `evidence_kind` (`sanction`, `operational`, `usage`, `method`,
     `table`). Nothing is inferred from existing claims (not from `about`, not from the domain): an untyped
     verified claim counts only toward S3. A sanction counts only as a verified *primary* claim (the sanctioning
     body's own text, review 3.5); that the body is "recognised" is left to the researcher who types the claim.
  2. **Usage independence** is approximated by domain until roles record lineage: a usage claim must be on an
     independent domain (`checks.independent_domain`) that is not one of the source's own (domains of its
     verified primary claims).
  3. **Timing-source import.** `grade` creates `data/sources_timing/<ISO2>.json` from the country authorities,
     ids kept, with `type` null and empty roles (no type is inferred from the old authority type), and appends
     authorities added later; it never edits an existing source. City-specific authorities (`new_authority`,
     ids such as `c1` that repeat within a country) are not imported; they are graded from the city file as
     `city:<id>`.
  4. **R2 "several months"** = 3 or more calendar months and 5 or more rows; seasons for R1 are the four
     meteorological quarters (a spread measure only). The 2-minute tolerance applies only when the table record
     says `rounds: true`; legacy tables use 1 minute.
  5. **R3 stated method** needs a Fajr and an Isha value stated by the source's own verified primary claims;
     values stated only by apps or blogs are no model (R4). A fit of a copy of the table (not on the source's own
     domain, D-037.3) within tolerance is R3, never R1 or R2.
  6. **The model** fits Fajr and Isha by angle with no offset (the angle absorbs it), or Isha as minutes after
     Maghrib; offsets are whole minutes, at most 10, on sunrise, Dhuhr, Asr and Maghrib; rounding is nearest, up
     or down; high latitudes use praycalc's angle_based default. Seasonal rules are given by the source record,
     never discovered (a rule whose value is null gets the value fitted inside its window). Out-of-sample:
     fit on each city alone, test on the others; R1 needs every test within tolerance.
  7. **Provenance.** A stated value replaces the fitted one when no prayer it affects gets worse than the
     tolerance (or the fit itself); otherwise the fitted value stays and `model.flags` records the mismatch.
     A verified primary claim of an imported authority counts as `stated_by_computer` (the authority records name
     the producing body); a primary `sanction` claim or one under `roles.sanctions` is `stated_by_sanctioner`.
  8. **Cities.** A divided or unknown city (`applies` = `unknown` or `community_split`) is S4 and lists every
     candidate source; the release gives it no single model. A city inherits its source's reproduction; its
     standing adds the city's own claims and is capped at the country's standing when the source's scope does not
     list the city (as D-009 for tiers). The country grade is its weakest national source's.
  9. **Tables stay local**: new tables live in `methods/data/timetables/tables/` (gitignored); the release keeps
     only the model, residuals and source URLs. Legacy rows in `parts.timetable` still load. `row_in_text` now
     matches the columns a row has, so tables without Asr or Isha columns can be checked.
  Result on the current data (no research has typed any evidence yet, so no city is above S3): A 0, B 32,
  C 755, D 750. T1: Turkey (21) B (S3, R2: Ankara over Jan-Mar within 1 min); Bosnia (7) C, because the Takvim
  misses one July sunrise by 2 min at the 1-minute tolerance (T1 allowed 2); Karachi C, because its table covers
  one month (October). Phase B (more months and cities) is what moves them.


## 2026-12-07: phase B and C round 1, engine conventions

- **D-041** Results of the first 8 table jobs (TR, BA, EG, MA, SA, ID, SY, PS; brief
  `methods/prompts/agent_brief_tables.md`) and the engine changes they showed:
  1. **Sun epoch.** Diyanet evaluates the sun's position once per date (day start), not at each prayer's time.
     `praycalc` takes `sun_epoch: "day_start"`; the fit tries both conventions and prefers `event` on ties. A
     calculation convention, not a religious choice.
  2. **Unpadded minutes.** Some tables print 5:3 for 05:03 (Egypt's Survey); the row matcher accepts it.
  3. **Archived copies** (`web.archive.org/web/<ts>id_/<url>`) belong to the original site; a Telegram channel
     counts as its own site (`t.me/<channel>`), not as `t.me`.
  4. **Table pages are fetched** with the cited pages (`methods.py fetch` now includes the row URLs of text
     tables), so their rows can be checked like T1 rows.
  5. **Rounding tables.** Bosnia's Takvim and Morocco's ministry tables print whole minutes with fixed safety
     margins; their `rounds: true` is accepted (2-minute tolerance, D-039).
  6. **Derived rows are not printed rows.** Bosnia prints only Sarajevo; other places are Sarajevo plus a printed
     difference. Such derived rows do not count toward R1 for now.
  7. **Researched tables replace the old extraction.** Once a source has a table in `data/timetables/tables/`,
     the legacy single-city extraction (`parts.timetable`) no longer enters its fit: mixing Saudi Arabia's old 7
     Riyadh rows into KACST's 71 new ones pushed one Maghrib to 2 min.
  8. **Not yet modelled: elevation.** Morocco (Oujda) and Indonesia (Bandung, about 700 m) shift sunrise and
     Maghrib by height. Fitting a per-city shift would overfit, so those rows are held back until praycalc has an
     elevation term with a cited elevation per place.
  New owner questions (religious, recorded as printed, provisional): Diyanet's mosque Fajr adhan is one hour
  before sunrise outside Ramadan, not the printed İmsak; Syria's 2026 Maghrib +2 min; Gaza prints two Fajr
  columns (first and second adhan); Kemenag's printed 2-minute ihtiyat; Bosnia's Takvim local differences have
  the opposite sign to astronomy south of Sarajevo (Trebinje, Mostar, Neum); Kemenag or Muhammadiyah as default.
  Result: A 67, B 65, C 655, D 750 (was A 0, B 32 before research). Egypt (Survey) and Saudi Arabia (KACST) reach
  R1 and grade A; Turkey, Bosnia and Morocco A at R2; Indonesia (Kemenag) R1 but S3, so B; Syria S1 R3, B;
  Palestine: only Gaza's ministry tables (R2), the West Bank perpetual calendar was not found as a table.

## 2026-12-07: phase C round 2

- **D-042** Results of the round 2 table jobs (DZ, MY, OM, KW, QA, AE; Bangladesh and Iraq were stopped at the
  usage limit and rerun later) and the rules they needed:
  1. **A source can publish another body's schedule.** Kuwait's ministry (a1, the source the city answers name)
     gives its times "according to the computation of the Al-Ojairi Scientific Center" (its own app; the
     cabinet made Al-Ojairi's calendar official in 2006). A source now sets `schedule_of: "<id>"`, backed by a
     claim in its roles. It is graded on both sources' claims and on that body's tables, which replace its own
     legacy copy (as D-041.7). Kuwait moves from C to A (S2, R2).
  2. **Research-added sources are graded too**, under `script_judgment.timing_sources`, so a producer found by
     research is visible even when no city answer names it. Cities still use only the sources their answers
     name.
  3. **A city the national model misses does not inherit its grade.** JAKIM's Kelantan zone (Kota Bharu) fits
     Isha 17.1 deg, against 18.1 in every other zone. One national model cannot carry it, and its rows are held
     outside the table. A table now lists such cities in `not_reproduced`, and they are capped at R3 with the
     reason. Kota Bharu: S1 R3, B. Ipoh (zone PRK02, with two reference points and no rule for which prayer uses
     which) has no rows and still inherits, which is the general rule for cities without rows.
  4. **No tuning of places to fit a table.** Oman's Muscat rows would fit slightly better with a shifted
     coordinate; the dataset coordinate is kept, and Oman stays R2.
  5. **Missing `evidence_kind` counts for nothing**, as D-040 says: Qatar's Calendar House has sanction claims
     without a kind, so it stays S3 (B). Not inferred by the coordinator; the next research pass can type them.
  6. **The UAE's grade follows its weakest national source.** The Sheikh Zayed Grand Mosque Centre's Abu Dhabi
     tables give a4 R2 (B), but the federal Awqaf (a2) has no fetchable table (POST-only and keyed APIs), so
     the country stays C.
  7. **Derived rows** (Qatar's per-town differences from Doha) stay out of the fit, as D-041.6.
  New owner questions (recorded as printed, provisional): Oman's +5 min on Dhuhr, Asr and Maghrib; Algeria's
  +1 to +4 min margins and its first adhan; Qatar's printed Maghrib margin and the Awqaf widget being 1 min
  earlier on Dhuhr and Asr; whether SZGMC's tables are what Awqaf uses; the UAE high-rise correction; Kelantan's
  earlier Isha; Malaysia's precaution minutes.
  Result: A 101, B 61, C 625, D 750 (round 1: A 67, B 65). New A: Algeria (S1 R1), Malaysia (S1 R1; Kota Bharu
  B), Oman (S2 R2), Kuwait (S2 R2). Qatar B by city, C by country; UAE C.
  Rerun after the reset: **Bangladesh** C (S3 R3). Only the Islamic Foundation's Ramadan 1447 district tables
  exist as its own publication (7 districts, 210 rows, fit within 1 min, rounded), which is 2 months and 2
  seasons; no operational or usage evidence was found. Its 2025 decision to drop the old +3 min precautions is
  recorded as `valid_from`. **Iraq** stays D by country (divided, phase D). The KRG ministry (a5) is S2 from
  reports of its unified adhan and its instructions to mosques, but R4: its table is not on a page a script can
  read (gov.krd returns 403), so it stays C.
  More owner questions: Bangladesh prints the Sehri end (eastern edge of the district) and the Fajr adhan
  (western edge) separately; which is Fajr, and whether a district table applies to a city inside it.

- **D-043** Elevation (closes D-041.8). `praycalc` takes an optional `elevation_m` and widens the sunrise and
  Maghrib depression by 0.0347*sqrt(h) deg, the usual dip of the horizon. A table gives each place a cited
  height in `elevations` ({place: {m, source_url, quote}}). The height counts only when its quote is found in
  the fetched page and states the number. The fit tries `horizon: sea_level` and `elevation`, prefers sea level
  on ties, and never fits a height: fitting one per city would overfit. Out-of-sample tests keep the full fit's
  horizon, because one city at one height cannot tell the two conventions apart. The model block lists the
  heights an app needs (`elevations_m`).
  Results:
  - **Indonesia (Kemenag) corrects for height.** With Bandung's 768 m (id.wikipedia), Bandung's 25 rows rejoin
    the table, and the fit picks `elevation` with every city within 1 min. Single-city tests trained at Banda
    Aceh, Bandung or Medan miss by 2 min. Their heights are the weakest figures (a rounded mean, a city
    reference, an airfield), and Kemenag's own reference heights are unknown. Kemenag is therefore R2 (it was
    R1 without Bandung). Its grade stays B, since its standing is S3.
  - **Morocco (Habous):** with heights, Rabat and Oujda fit within 1 min but Agadir worsens. The score ties, so
    the fit keeps sea level, and Morocco stays R2 (A).
  All the heights come from Wikipedia: no official or station figure was found as text, and neither table maker
  states the height it uses. Better sources (BPS, HCP, the makers themselves) would raise confidence.

## 2026-12-07: phase D round 1 (divided countries)

- **D-044** Phase D, first pass (brief `methods/prompts/agent_brief_phase_d.md`). Each producer in a divided
  country is named as a timing source and graded on its own. Cities stay S4 until the shares of mosques are
  measured (phase E). Agents were stopped early at the usage limit; each left a `RESUME.md` in its scratch folder.
  1. **Maghrib as a sun depression.** Shia tables put Maghrib when the sun is a few degrees below the horizon,
     beyond the 10-min offset cap. The fit now tries a Maghrib angle (1.0 to 8.0 deg) only when an offset
     misses by more than 1 min, and prefers the offset on ties. This is a calculation convention: which
     moment is Maghrib stays the owner's question, and the table is recorded as printed.
  2. **Results:**

     | Country | Producer | Grade | Fit |
     |---|---|---|---|
     | Pakistan | a4, Jamia Banuri Town (Deobandi) | S3 R1, B | 18/18 Hanafi |
     | Pakistan | a5, Dawat-e-Islami (Barelvi) | S3 R1, B | 18.2/18 Hanafi |
     | India | a3, Samastha Kerala table (Darimi) | S3 R1, B | 19.8/18.5 |
     | Lebanon | s2, al-Manar calendars (following Khamenei) | S3 R1, B | 16/15, Maghrib angle 4.5 |
     | Nigeria | a3, Abuja National Mosque | S3 R2, B | 19.5/17.5, one city |
     | Iraq | a1, Sistani office's Ramadan tables | R4 | best fit misses by 2 min on Fajr and sunrise; no Asr or Isha printed |

     Not tabled yet:
     - India: Deoband and Dawat-e-Islami;
     - Lebanon: Fadlallah's service (it serves only today's Beirut times) and Dar al-Fatwa (its site is under
       construction);
     - Iraq: the Sunni Endowment (one OCR reading so far) and the Shia Endowment (its site cannot be reached);
     - Nigeria: Astro-Qiblah, whose calendar is not found online.

     No producer has usage or operational evidence yet, so all stay S3.
  3. **Qatar.** The Awqaf ministry publishes the Calendar House's schedule (`schedule_of`, D-042). Its sanction
     claims are the House's own account, not the deciding body's text, so they stay untyped. Qatar is B by
     country (S3 R2).
  4. **Bandung's height** is now 704 m from BPS (official statistics), replacing Wikipedia's 768 m. Indonesia
     stays R2.

  5. Follow-up the same day:
     - **Iraq a3 (Sunni Endowment):** the Baghdad Ramadan 1444 imsakiya was read twice independently, and the
       two readings agree on all 30 rows. It fits within 1 min: Fajr 18.2, Isha 17.0, standard Asr. One city
       and one month, so R3.
     - **Iraq a1 (Sistani):** the 2-min miss is not a change of method between 2016 and 2026. It is probably the
       office's own reference points per city, which are unknown. Our coordinates are not tuned (D-042.4).
     - **Pakistan:** no usage evidence found for Banuri Town or Dawat-e-Islami in 6 searches.
  New owner questions:
  - Banuri prints zawal, not Dhuhr;
  - Dawat-e-Islami prints both Hanafi and Shafi Asr and Isha;
  - al-Manar's Maghrib and Fadlallah's "redness gone" column come after sunset;
  - Nigeria: Isha at sunset + 65 min (Astro-Qiblah) or about 17.5 deg (Abuja);
  - India: the Samastha column mapping.

- **D-045** Phase D round 2 and the evening jobs (after the 15:30 reset). Two tables are held back, and they stay
  in scratch:
  1. **A place chosen by the fit is not a printed place.** The Iraqi Sunni Endowment's web widget (dws.gov.iq)
     gives one set of times with no city. Assigning it to Baghdad because Baghdad fits best would make the fit
     prove itself. The table waits until a page or script states the place. The Endowment's twice-read Baghdad
     imsakiya, which does state its place, stays.
  2. **Rows from before a source's `valid_from` are history.** In 2025 Bangladesh's Islamic Foundation dropped
     the +3 min precautions. Its 2024 Ramadan table belongs to the old rules, so it is not mixed into the
     current model (D-039).
  3. **Results:**
     - **UAE Awqaf (a2):** its own Abu Dhabi table for 2015-2017 (178 rows, Wayback). Fajr fits different angles
       in different years, so it is not reproduced and stays R4. Six misprinted Maghrib cells are kept as
       printed.
     - **India, Dawat-e-Islami (a2):** a table for 5 cities in Nov and Dec 2026. The Wayback rows for November
       are not yet matched, so it is R3 for now.
     - **Syria:** no non-Ramadan ministry table exists online, so it stays S1 R3.
     - **Pakistan, Lebanon and Nigeria:** no new producer tables and no usage evidence. Lebanon and Nigeria
       found further producers only as print or social media.
     - **Sistani's 2-min miss:** the office's own printed sunsets match our coordinates, so the cause is not the
       place. It may be the office's rounding or refraction convention, which is still open.

- **D-046** (2026-12-10) `dawateislami.net` joins `DEFAULT_UA_DOMAINS` (D-000d). With our own agent, its city
  pages redirect to a generic page, so 14 cached pages held no times. Those pages were re-fetched with curl's
  default agent, and all 244 rows of India's Dawat-e-Islami table now check out. It stays R3: it covers only Nov
  and Dec 2026, and its out-of-sample tests reach 2 min. A January fetch would add a third month. The diagnosis
  was done by the local Qwen worker and checked by Claude; Qwen changed no rows.

- **D-047** (2026-12-10) **Lebanon, Dar al-Fatwa (a1).** Its own homepage had a Beirut prayer-times widget, and
  archived Wayback copies exist from 2017 to 2025. The widget is the site's own: server-rendered, with no
  third-party script or iframe. 30 captures were read. A capture date is not a printed date, so the 15 captures
  whose widget prints no date are held back, under the same rule as a place a source does not print (D-045). The
  15 dated rows (2018-2022, 12 months, all seasons) fit Fajr 19.5, Isha 17.6, standard Asr, no offsets, worst 1
  min: S3 R2, so B, and 3 more Lebanese cities move to B. With the undated rows included, the fit missed by up
  to 50 min. The local Qwen worker found the captures and built the table; Claude reviewed it and made the
  holds.
  Result: A 101, B 66, C 620, D 750.

- **D-048** (2026-12-10) **Uzbekistan, Muslim Board (a1).** The Qwen worker built a Tashkent table from the
  Board's own muslim.uz homepage header, using Wayback captures that print the date: 22 rows over 17 months,
  2025-2026. It held back 3 rows from mid-2026 that missed its fit by 3-5 min. The coordinator restored them,
  because rows are never dropped to make a fit pass. With all rows the fit is Fajr 15.5, Isha 15.1, Hanafi Asr,
  worst residual 3 min, so a1 is R4. A change in the Board's method in mid-2026 is possible but not shown; it is
  an open question for the owner (owner_questions item 29), and no `valid_from` split is made without a source.
  Standing rises from S3 to S2: the Board's post on its prayer-time bot is operational evidence, and
  namoz-vaqti.uz is an independent usage claim. The country stays C. Quote caveat: the homepage quote is that
  day's times, so a later fetch will not match it; the cached copy is the evidence.

- **D-049** (2026-12-10) **Kazakhstan, Muftiate (a1).** The Muftiate's site muftyat.kz/namaz_times gets its
  times from its own API (api.muftyat.kz/prayer-times/<year>/<lat>/<lng>, plain GET). The page states the times
  are "calculated with the ҚМДБ methodology". The coordinates used are the Muftiate's own, from the city list on
  its page (Almaty id 72; Aktobe). The local Qwen worker built 96 rows: Almaty and Aktobe, the 1st and 15th of
  each month, 2025-2026. They fit Fajr 15, Isha 15, Hanafi Asr, worst 1 min. The out-of-sample test misses by
  2 min (city-specific margins), so R2. The followed_by claim, a 2023 order unifying worship in all mosques,
  does not name the timetable, so the grader treats the standing as self-description, S3. Grade B; 10 cities
  move from C to B. The API prints an "imsak" column later than its "fajr"; this is recorded as printed and is
  owner question 30.
  Result: A 101, B 76, C 610, D 750.

- **D-050** (2026-12-10) **Kyrgyzstan, Muftiate (a1).** muftiyat.kg documents a public calendar API
  (/kg/api/v1/calendar/{location}/?start=&end=), and its calendar page shows the same times. The local Qwen
  worker built 244 rows for Bishkek (location 1) and Osh (location 2) for March, June, September and December
  2026. They fit Fajr 18.1, Isha 15.9, Hanafi Asr, Maghrib = sunset + 7 min, worst 1 min. The out-of-sample test
  trained on Osh misses Bishkek's Isha by 2 min, so R2. The coordinator moved Sputnik's quote from usage to
  publishes: Sputnik co-prepared the times with the Muftiate, so it is not an independent usage witness.
  Standing stays S3, and the grade is B; 10 cities move from C to B. The fixed +7 min after sunset is recorded
  as printed and is owner question 31.
  Result: A 101, B 86, C 600, D 750.

- **D-051** (2026-12-10) **Jordan, Ministry of Awqaf (a1).** The Iftaa Board's Resolution 250 (2018, aliftaa.jo)
  says the Ministry issues a detailed annual calendar for the Kingdom. It says this calendar rests on committee
  studies, that following it validates acts of worship, and that mu'adhdhins keep to it: sanction and
  operational evidence, so S1. The local Qwen worker built 90 rows for Amman, over 27 months from 2021 to 2026,
  from Wayback copies of the Ministry's own prayer-times page; the live site was unreachable from here. Only
  the default city (Amman) is archived, because the selector uses POST. The rows fit Fajr 18, Isha 18, standard
  Asr, sunrise -6, Maghrib +7 min, worst 1 min. With one city there is no out-of-sample test, so R2 and grade A;
  10 cities move from C to A. The coordinator removed a second, "usage" copy of the operational quote, so that
  one sentence is not counted twice. The page prints afternoon times in 12-hour form without AM/PM; the
  conversion is confirmed by the fit.

- **D-052** (2026-12-10) **Azerbaijan, Caucasian Muslims Board (a1).** Standing S2 (it was S3). The Board's own
  Ramadan page tells other regions to use the times on its site (operational evidence), and metbuat.az says its
  times follow the Board's official calendar (independent usage). The Board's fatwa against other calendars is
  quoted only through Report.az, so there is no primary sanction text. The Board publishes its monthly namaz
  calendar only as JPEG images on qafqazislam.com (qmi.az has been dead since about 2013). An OCR table needs two
  readings that agree, and with no subagents this session there is only one possible reader, so no table was
  made: R4, grade C. The image URLs are in the Phase D queue: teqvim/2026/{Baki,Gence,Naxcivan}/<month>.jpg,
  each under 1 MB. The printed columns (İmsak, Sübh azanı, Gün çıxır, Zöhr, Əsr, Gün batır, Məğrib azanı, İşa,
  Gecə yarısı) are recorded as printed for the owner.

- **D-053** (2026-12-10) **Tunisia, National Institute of Meteorology (a1).** INM's page meteo.tn/ar/heures-prieres
  draws on its own API, meteo.tn/horaire_gouvernorat/<date>/<governorate>/<delegation>. The local Qwen worker
  built 18 rows for Tunis, Bizerte and Gabes over 6 months of 2026, Ramadan included. They fit Fajr 18.1, Isha
  18.1, standard Asr, Dhuhr +7, Maghrib +3, worst 1 min, and the out-of-sample test also holds within 1 min, so
  R1. No sanction or usage text was found, so S3 and source grade B, and 10 cities move to B. The country stays
  C because the Ministry of Religious Affairs (a2), also national, has no table yet (weakest source rule). Open
  points:
  - The Ministry republishes the same times through its widget and imsakiya PDFs; not fetched (Phase D queue).
  - Every time is printed as "starting from" (ابتداء من), recorded as printed (owner question 32).
  Result: A 111, B 96, C 580, D 750.

- **D-054** (2026-12-10) **Tajikistan, Council of Ulema (a1).** The Council's site (shuroiulamo.tj/ru/namaz/ntime/)
  prints a monthly table for Dushanbe. The local Qwen worker built 334 rows covering January to November 2026, and
  the coordinator made two corrections.
  1. The worker had shifted the printed columns one place. They are remapped to the printed order: Fajr, Zuhr,
     Asr, "sunset, prayer makruh", Maghrib, Isha (there is no sunrise column).
  2. Its "sanction" and "usage" quotes concern the Eid date and the Eid prayer time, not the daily table. They are
     moved to a note on the source, so standing comes only from the site's own statements and a credit line on
     vaqtinamoz.asia.
  The table is not astronomical start times as printed: Zuhr is 12:40 every day, Isha is Maghrib + 90 min, and
  Fajr and Asr drift up to 20-25 min against astronomy. So there is no usable model, R4, grade C. Whether it is a
  congregation schedule is owner question 33. Other towns are printed as whole-minute differences from Dushanbe
  and are not turned into rows.

- **D-055** (2026-12-10) **Libya.** The Authority of Awqaf (a1) runs a 22-city widget on awqaf.gov.ly, but the site
  sits behind a Cloudflare challenge, so a1 is unchanged. The local Qwen worker added Libyan Dar al-Ifta as a
  research source (s2): its site ifta.ly links to "مواقيت الصلاة", backed by api.ifta.ly/api/v1/prayer-time.
  It also built 8 Tripoli rows from that API, which fit within 1 min. The coordinator held the table back, under
  the same rule as D-045: the API prints neither the year nor the city. The year came from the retrieval date,
  and the city from a label inside the site's script bundle, not from the page text. The table is kept in
  runs/claude/scratch/qwen_ly/. The grade is unchanged. Benghazi Awqaf imsakiyas exist only as images and are
  queued for two-reader OCR in Phase D.

- **D-056** (2026-12-10) **Kosovo, Islamic Community (a1).** BIK's 2026 Takvim is a text PDF of 247 KB
  (dituriaislame.com). The local Qwen worker built 44 Prishtina rows covering all 12 months. Four target days
  were lost because pypdf merged two columns. The columns are mapped by printed label, provisionally: Imsaku is
  fajr, and Sabahu is kept as printed. The PDF states its method: times are "calculated and set" for 42.5°N 21°E,
  temkin is 1.5° (6 min), and the irtifa observations were made at Deçan. These are added as primary "method"
  claims, with empty supports because the location and the sign of the temkin for each prayer are not keys we
  model. The PDF also says the calendar is "prepared and approved by the Presidency" and is an official document
  for religious practice. This is the producer approving its own calendar, recorded without an evidence kind
  (owner question 34). The fit misses by 6 min, worst case, even at the stated point, so R4 and grade C. A
  per-prayer temkin in the Ottoman manner may explain the miss; it is not modelled. BIK's daily widget prints no
  city and has served 2020 data, so it is unused.

- **D-057** (2026-12-11) **Albania, Muslim Community KMSH (a1).** KMSH's Kalendari 2026, a text PDF, prints Tirana
  plus differences for other cities, and states its reference point as Tirana, 41°20' N 19°49' E. pypdf reads the
  PDF column by column, so the local Qwen worker took its 16 rows over 10 months from KMSH's own API page
  (namaz.kmsh.al), which prints the date, city and times; on every date sampled, its values equal the PDF's. The
  fit is Fajr 18, Isha 17, standard Asr, sunrise -7, Dhuhr +5, Asr +4, Maghrib +7. This is exactly Turkey's
  Diyanet method with its temkins, and the API credits "Diyanet (KMSH)". So KMSH publishes a Diyanet-computed
  schedule. The table rounds, so the tolerance is 2 min: R2, S3, grade B, and 8 cities move to B. Open points:
  - the API's own pages for other cities differ from Tirana plus the printed differences in summer, and which one
    mosques use is not stated;
  - no sanction or independent usage evidence was found.
  Result: A 111, B 104, C 572, D 750.

- **D-058** (2026-12-11) **Palestine, Dar al-Ifta (a3).** Dar al-Ifta's 2012 calendar is a text PDF for al-Quds, and
  it prints offsets for the other cities. The local Qwen worker added two primary claims from it, kinds table and
  method, and saved 48 rows. None of the rows pass the row check: pypdf reads the PDF column by column, and hours
  are printed only when they change. So the pipeline leaves them out and the grade is unchanged. The table is
  kept, with a text_note, for a later two-reader transcription. The PDF says its times are in winter time (UTC+2)
  all year. On that basis the rows fit Fajr 18.1, Isha 17.9, standard Asr, sunrise -3, Maghrib +6, worst 2 min.
  This fit is a lead, not a grade. The 2013-2021 "taqweem" PDFs carry no prayer times.

- **D-059** (2026-12-11) **Singapore, MUIS (a1).** MUIS publishes its timetable as an open dataset on data.gov.sg
  (datastore API, plain GET). The local Qwen worker built 730 rows covering every day of 2025-2026. The coordinator
  made two corrections:
  - The worker had added a seasonal rule (Asr -1 min, 3-23 March 2026) fitted to the data. It is removed: seasonal
    rules must be stated by a source. The pattern is kept in a note.
  - An "operational" claim, "administration and management of mosques", does not name the timetable, so it is not
    counted.
  With every row, the best fit (Fajr 19.9, Isha 18.2, standard Asr, small offsets) misses by 2 min: R4, S3,
  grade C. MUIS's stated method appears only in PDFs on muis.gov.sg/resources/islamic-calendar, now in the
  Phase D queue.

- **D-060** (2026-12-11) **Right-to-left text rows; Bahrain.** `checks.row_in_text` now also accepts a row whose times
  (at least four) occur in exact reverse prayer order. A right-to-left table extracted in visual order is the same
  printed row, so the evidence is as strong as a forward match; scrambled orders still fail (tests in
  test_d060.py). Bahrain: the Supreme Council's 1442 AH calendar (islam.gov.bh, text PDF) gives 354 rows, and the
  local Qwen worker added the ministry as research source s1. Its page on almajles.gov.bh states the method: Isha
  at Maghrib + 90 min instead of 18°, and two reference locations. The rows fit Fajr 18, Isha Maghrib + 90/91, and
  standard Asr, worst 1 min. The coordinator made three corrections:
  - The worker had labelled the rows as a two-reader OCR table, with invented "claude-BH" transcriber ids. Both
    readings were the same pypdf text, so the table is now "text", checked under the new rule.
  - An "operational" quote about a planned campaign to introduce the calendar is not counted.
  - islam.gov.bh returns 403 to our fetcher. Adding it to DEFAULT_UA_DOMAINS was blocked by the permission check,
    so that waits for the owner. Until then the PDF is not cached, the rows do not count, and Bahrain stays C.

- **D-061** (2026-12-11) **Montenegro.** Researched by a Claude subagent and checked by the coordinator. The Islamic
  Community's portal (monteislam.com/vaktija) prints monthly tables for Podgorica: 152 text rows from 2026-03, 06,
  09 and 12 (live pages) and 2026-11 (Wayback). The rows that are cached and count cover 4 months. The page states
  its method: Fajr 19.5, Isha 17.5, standard Asr, and that the times match the official printed takvim, which was
  not found online. The fit is Fajr 19.4, Isha 17.7, standard Asr, with unstated offsets (sunrise -8, Dhuhr +1,
  Asr -1, Maghrib +7), worst 1 min. The other 11 towns are Podgorica plus fixed minutes, so they are left out. The
  body naming its own takvim as authoritative is recorded with no evidence_kind (owner question 34). No independent
  usage was found. Result: S3 R2, grade B.

- **D-062** (2026-12-11) **Brunei.** Researched by a Claude subagent and checked by the coordinator. MORA's own
  data endpoint behind its homepage widget gives all 365 days of 2026 for the national table: 365 text rows, one
  JSON response. The rows print a date but no place. The place comes from MORA's printed rule on its archived
  prayer-time page: one national table, add 3 min for Belait and 1 min for Tutong. Bandar Seri Begawan (Brunei-Muara)
  therefore takes the base times; this is cited, not inferred (owner question 35).
  - Three records whose Gregorian date contradicts their own printed Hijri date, and whose times copy another day,
    are kept under `held_rows` with that reason. The dates are not reliably printed (D-045), so this is not D-048
    filtering.
  - Six cells that are not times at all (e.g. '69.11', '741', or an Asr equal to Maghrib) are kept as
    `<field>_printed`.
  - Every other row is kept, including Zohor 12.06 on 2026-12-14 (neighbours 12.15-12.16) and Syuruk 6.14 on
    2026-08-11. The minimax fit therefore misses by 5 min: R4. Without those two cells it would be Fajr 20, Isha 18,
    standard Asr, worst 2 min. Whether they are misprints is owner question 35.
  - Standing has only MORA's own table and place-rule claims: S3, grade C. MORA's 19.7 MB Taqwim 2026 PDF was not
    fetched (download approval needed). The mufti.gov.bn widget shows different times (a mosque plugin) and is not a
    source.

- **D-063** (2026-12-11) **Turkmenistan.** Researched by a Claude subagent. The Muftiate has no website, and no
  year-round daily table was found online. The only Turkmen tables are Ramadan suhoor/iftar images per velayat on
  turkmenportal.com (queued for Phase D OCR). Sources: a5 (Muftiate) is state_religious, with a secondary table
  claim; Turkmenportal is added as s1, a reposting outlet that does not name the issuer. The subagent marked as
  operational a government-site quote that the state operator sends the Muftiate-approved fasting schedule by SMS.
  The coordinator removed the kind: distributing a Ramadan schedule is not mosques using the daily table (owner
  question 37). Turkmenistan stays C/D with no table.

- **D-064** (2026-12-11) **North Macedonia.** Researched by a Claude subagent. The Islamic Religious Community (BFI)
  is chartered_traditional and has 6 primary claims. One is a computes claim: the Takvim is used to calculate the
  five times. Four are publishes claims of kind table: the 2023 Takvim, which is available at muftiates and
  mosques; the Ulema association's Imsakija; and the live widget. BFI's statement that the Takvim and Imsakija are
  its "exclusive competence" is recorded with no kind (owner question 34). The only text times, the bfi.mk widget,
  print the place but no date, so no rows are taken (D-045). The two widget readings disagree with each other, by
  up to 24 min at Dhuhr, so the page may be cached. They are kept in scratch only. The Imsakija image is queued for
  Phase D. North Macedonia is unchanged: S3, no table.

- **D-065** (2026-12-11) **Afghanistan.** Researched by a Claude subagent. The Ministry of Hajj and Religious Affairs
  (mohia.gov.af) is now state_religious, with 4 primary claims of kind table: a Ramadan 1447 page saying it prepares
  and distributes sehri/iftar tables "based on religious information and astronomical calculation", which states no
  values and is about Ramadan; and three permanent Kabul table pages. Every table is an image or a scanned PDF, so
  no rows are taken; the two permanent-table images are queued for Phase D OCR. Bakhtar returned 403 and
  afghanistan.af computes its own times (not a reposting). One scanned PDF of 10.1 MB was fetched before its size
  was known, slightly over the 10 MB limit; it stays in the gitignored scratch folder. Afghanistan is unchanged.

- **D-066** (2026-12-11) **Bangladesh: the Foundation's earlier permanent table.** Researched by a Claude subagent.
  The Islamic Foundation's old portal had a perpetual Dhaka schedule (text PDF, 6 days a month, archived
  2020-04-24). It is now recorded as s1, the same producer's earlier edition. Its footnote states +3 min on Fajr,
  Dhuhr and Maghrib, and a district rule. Following the Syria precedent, s1 is history (valid_to 2025-02-27,
  superseded_by a1). The reason is that the committee decision already cited on a1 dropped the precautions for
  Sehri, the Fajr adhan and Iftar. Whether Dhuhr, Asr and Isha also changed is owner question 38.
  - The table, BD.s1.permanent_dhaka.json, has 71 rows. The PDF prints no year, so the rows are dated 2026 as
    IN.a3 is. One "30 February" row is held as a non-date. None of the rows count yet, because `row_in_text` does
    not accept this PDF's layout: "h-mm" times with sunrise printed last. Widening the checker for a declared
    printed column order is left for later, and gains no grade now. Even with every row, one cell (24 June Maghrib
    "5-53" between 6-51 and 6-53) makes the fit miss by 44 min. That cell is kept (D-048).
  - Without that cell the fit would be Fajr 17.6, Isha 18.5, Hanafi Asr, worst 2 min.
  Bangladesh a1 is unchanged: S3 R3, grade C.

- **D-067** (2026-12-11) **Nigeria.** Researched by a Claude subagent. No printed text table was found for NSCIA
  (a2) or any other national producer.
  - a1 (prayertimesnigeria.com) states its method in its own JS bundle (Wayback copy): MWL, Fajr 18, Isha 17,
    Shafi'i Asr. This is a primary method claim. The site computes in the browser, so no page text holds rows, and
    it stays R4.
  - NSCIA's 2022 homepage widget relayed AlAdhan method=3 (MWL) for seven cities. This is a method claim and a
    table claim under publishes, not computes. The widget is gone, but no source dates its removal, so no valid_to
    is set.
  - Every NSCIA and Sultanate result about timing was moon sighting or Eid, so none is used.
  Nigeria is unchanged.

- **D-068** (2026-12-11) **North Macedonia: the 2025 Imsakija image is transcribed but held back (D-045).** A
  Claude subagent read BFI's Ramadan 2025 Imsakija (bfi.mk, JPEG) twice, from the full image and from fresh 2x
  crops. The two readings agree in every cell: 29 rows, 1-29 March 2025, with the dates printed.
  - No city is printed for the table. The subagent took it as Skopje because the side box gives minute differences
    for 16 towns but none for Skopje, and the footer address is in Shkup. That is an inference, not a printed place,
    so the coordinator moved the table to scratch (claude_mk_ocr/) instead of tables/ (owner question 40).
  - As printed, Sabahu is always sunrise - 30 min. Imsaku fits Fajr 19.0 and Isha 17.9 with standard Asr and
    offsets of sunrise -4, Dhuhr +7, Asr +4 and Maghrib +6, worst 1 min. The same Imsaku/Sabahu question is open
    for Kosovo (owner question 34).

- **D-069** (2026-12-11) **Maldives.** Researched by the local Qwen worker. The Ministry of Islamic Affairs
  (islamicaffairs.gov.mv) answers 403 to every path. The Wayback index of the domain has no prayer-times page, and
  the official app bundles static data, so there is no table. a1 is state_religious. The worker added two claims,
  the ministry's announcement and an edition.mv report, that it standardised the interval between adhan and iqama
  in all mosques. These are about congregation timing, not the daily table, so the coordinator removed their kinds.
  Process note: the worker also tried a browser-impersonating client (curl_cffi) against the 403. That is outside
  the spec, which says plain requests, and it failed. Future specs say no impersonation. The Maldives is unchanged.

- **D-070** (2026-12-11) **Afghanistan: the ministry's permanent Kabul table, transcribed.** A Claude subagent read
  mohia.gov.af's Dari image twice and used the Pashto copy for third looks: 365 rows. The readings disagree on 4 of
  2,190 cells, and those rows keep both readings and stay out of the fit until confirmed (owner question 41).
  - The sheet prints Solar Hijri day and month with no year. Each printed day is used once and dated in 2026 by
    the standard calendar, as IN.a3 is. Times are printed in 12-hour form without am/pm; +12 h is applied to Asr,
    Maghrib and Isha.
  - The place is printed as Kabul centre, out to 20 km.
  - The fit is Fajr 17.9, Isha 18.3, Hanafi Asr, Dhuhr +1, Maghrib +4, nearest rounding, worst -5 min (Asr printed
    flat at 4:35 for 1-13 Sawr in both readings). The sheet states no method.
  Result: S3 R4, grade C, unchanged.

- **D-071** (2026-12-11) **Turkmenistan: the Turkmenportal Ramadan 2023 Ashgabat image, transcribed.** A Claude
  subagent read it twice, with no disagreements: 29 rows, 23 March to 20 April 2023. The dates and the place
  ("Aşgabat şäheri we Ahal welaýaty") are printed. No issuer is printed, so the rows go under research source s1,
  not the Muftiate. Much of the table follows fixed rules: Ertir namazy = imsak + 40, Öýle fixed at 13:30,
  Ikindi = iftar - 100, Ýassy = iftar + 80, iftar about 13.5 min after sunset. The fit misses by 19 min: s1 is R4,
  grade C. Turkmenistan's authorities are unchanged.

- **D-072** (2026-12-11) **Somalia.** Researched by a Claude subagent. No printed text table was found.
  - The federal ministry (a1) answers 403, and its archived prayer-times category is a maintenance page.
  - The Somaliland ministry (a2, state_religious) reported that the minister handed the Ramadan 2025 prayer
    timetable ("Jadwalka Salaadaha") to Hargeisa's imams. This is kept as operational: a full prayer timetable
    given to mosque imams, unlike Turkmenistan's SMS fasting schedule for the public (D-063) and unlike the Eid
    and Ramadan-start rule. The coordinator treats it as an interpretation, owner question 43.
  - A 2020 item on "unifying the call to prayers" names no calendar, so it has no kind.
  The 2025 timetable may exist only in gallery photos on that page, which are queued for Phase D OCR. Somalia is
  unchanged.

- **D-073** (2026-12-11) **Yemen and Senegal.**
  - *Yemen*, by a Claude subagent. Both authorities are recorded neutrally as state_religious: a1, the Aden
    ministry (yemenawqaf.org), and a2, the Sanaa authority (awqaf.ye).
    - a1 prints a monthly Aden table "prepared by" a named astronomer, with the printed coordinates: 61 text rows
      for Nov (Wayback) and Dec 2026 (live). It fits Fajr 16.4, Isha 17.0, standard Asr, Dhuhr +2, worst 1 min.
      Its 12-hour times without ص/م are converted to 24-hour.
    - a2 gives one homepage row for Sanaa (Wayback).
    - Other cities and months need a Livewire POST, and awqaf.ye refused connections. Each body describing its
      own table as the official reference is recorded with no kind (owner question 34).
  - *Senegal*, by the local Qwen worker. CERFI's monthly Dakar PDFs (text layer) give 184 rows over 6 months. The
    sheets print no year, so the rows are dated as a perpetual table, as IN.a3 is. They fit Fajr 18,
    Isha = Maghrib + 62, standard Asr, worst -5 min on Fajr at the equinoxes: R4. No seasonal rule is added (owner
    question 44). The coordinator made two corrections:
    - valid_from 2011-06-29 is removed. The sheets cite a 2011 imams' seminar as the source of the times, not an
      effective date.
    - CERFI's own printed iqama guidance ("Début de la prière dans les Mosquées après l'appel ...") is not counted
      as operational.

- **D-074** (2026-12-14) **A declared printed column order in `row_in_text`.** A table file may set `printed_order`,
  the order in which its columns are printed (for example sunrise last). When it does, `row_in_text` also accepts
  the row's times in exactly that order, with "h-mm" allowed as the hour-minute separator. The order must cover
  every time the row has, and at least four. This is the same printed row read in its own order, so the evidence
  is as strong as the forward match. Other orders and wrong values still fail (test_d074.py, mutation-checked).
  Bangladesh s1 (D-066) declares its order, and all 71 rows now match the archived PDF.

- **D-075** (2026-12-14) **Azerbaijan: the Caucasus Muslims Office teqvim images, transcribed.** A Claude subagent
  read 6 monthly JPEGs from qafqazislam.com twice, using different crops and scales: Baku in Mar, Jun, Sep and
  Dec 2026, and Ganja and Nakhchivan in Nov 2026. That gives 182 rows with no disagreements in 1,638 cells. Every
  sheet prints its city, month and year.
  - Columns as printed: Sübh azanı is fajr and Məğrib azanı is maghrib (provisional). İmsak, Gün batır (sunset)
    and Gecə yarısı (midnight) are kept as printed columns.
  - The fit is Fajr 16, Isha 15, Maghrib 3.5°, Hanafi Asr, worst 2 min. Trained on Baku, it misses Ganja and
    Nakhchivan by at most 1 min.
  - Under the strict 1-min tolerance, a1 is R4: S2 R4, grade C. The sheets state no method (owner question 46).

- **D-076** (2026-12-14) **China.** Researched by a Claude subagent. No producer serves its times as text that a
  plain GET reaches, so there is no table yet.
  - a1, the China Islamic Association, is state_religious. Its site carries calendars only, with no prayer times.
  - a2, islam.org.hk, is community. Its own notes state the method: Fajr and Isha 15°, Hanafi Asr,
    sunrise/sunset at 0.83°, Dhuhr at solar noon + 5, Maghrib at sunset + 5, Fajr ending at sunrise - 5, and
    coverage of about 2,500 counties. These are primary method claims. The compiler's blog adds a summer
    high-latitude rule (1/7 of the night, simplified to ±70 min), recorded as a secondary claim with no seasonal
    entry, because no dated window is stated. a2's generator returns broken output and has no archived copies.
  - a3, the Dongguan Grand Mosque in Xining, publishes image tables only (via bendibao); they are queued for OCR.
  - The compiler's article in the CIA's magazine (2002) is co-publishing, not sanction.
  Expected: a2 R3 (a complete stated method), the others R4. Owner question 47.

- **D-077** (2026-12-14) **Pakistan, phase D (Shia and the ministry).** Researched by the local Qwen worker.
  - MoRA (a1) publishes only a monthly Hijri-Gregorian date calendar and moon-sighting news, with no prayer
    timetable. The worker's table claim for the date calendar is left without a kind.
  - a6 (Fiqh-e-Jafaria): no producer was identified. A secondary method claim (urdupoint) says Karachi's Shia
    times follow the Leva Institute, Qum convention: 16° / 14°, Maghrib 4°.
  - Ahl-e-Hadith has no producer of its own.
  - Leads for the owner: a Karachi imambargah site that prints unattributed Fiqh Jafria times, and Idara
    Zanjani's Barah Imamia Jantri (a 32 MB image PDF, sunrise and sunset only).
  - The worker's web search was mostly unusable this run, so producer discovery was limited.
  Pakistan's grades are unchanged.
  Addendum (2026-12-14): the two Xining "timetable" images turned out to be screenshots of a WeChat info card for
  the mosque, with no prayer times, so there is nothing to transcribe. The real tables seem to be reachable only
  through WeChat or behind a bot challenge, which we do not bypass.

- **D-078** (2026-12-14) **Singapore follow-up.** The local Qwen worker read all 18 PDFs on MUIS's islamic-calendar
  page; 17 have a text layer, and the 2026 calendar is scanned. None states a method (angles, Asr school or
  precaution minutes), and none says mosques use the timetable. Two table claims, for the 2025 and 2026 prayer
  timetables, are added under publishes. Nothing explains why Asr runs 2 min early on 10 days in March 2026.
  Singapore is unchanged at R4 and C. The owner may want to ask MUIS directly.

- **D-079** (2026-12-14) **Mauritania.** Researched by a Claude subagent. The Ministry of Islamic Affairs (a1) is
  state_religious.
  - Its 2024 Ramadan imsakiya, a text PDF (Wayback), credits a named astronomer of the National Crescent Committee.
    It gives 210 rows for 7 wilayas, 11 Mar to 9 Apr 2024, and 197 of them pass the row check. The 13 rows whose
    PDF text splits a cell are kept with the others and simply not counted; the coordinator moved them back from
    `held_rows`.
  - The fit is Fajr 19.5, Isha 17.4, standard Asr, sunrise -2, Maghrib = sunset + 2, worst 1 min. Out of sample,
    the worst is 2 min.
  - Ramadan alone is one season. The homepage widget gives no day, so its times cannot be dated (D-045).
  - Imsakiyas from other years fail the row check or are over 10 MB (2023 about 12 MB, 2022 about 47 MB).
  - The ministry's 2022 text calling the times "adopted by the ministry" is recorded with no kind (owner
    question 34). Its 2024 correction note on Maghrib versus sunset is a method claim without values (owner
    question 48).

- **D-080** (2026-12-14) **Mali.** Researched by a Claude subagent; nothing changed. The HCIM and ministry domains
  do not resolve, and Mali-Météo has no prayer page. Searches found only third-party calculators. Mawaqit pages for
  single Bamako mosques exist, but they are mosque settings, not a national producer. They are left for phase E,
  which measures what mosques use. Mali stays C.

- **D-081** (2026-12-14) **Tunisia: the ministry's widget.** The local Qwen worker found that the Ministry of
  Religious Affairs (a2, now state_religious) serves `getData/<city>`. It prints the five times with a day and
  month ("11-DECEMBRE") and no year; the page prints only the Hijri date.
  - Its two Tunis readings equal INM's API (a1) exactly on the same days. No ministry text names INM, so no
    `schedule_of` is set (owner question 49).
  - No dated rows are taken (D-045). The two readings are kept in scratch, not as an empty table.
  - Three publishes claims of kind table are added: the widget row, its city list, and the 1446 imsakiya
    announcement. The imsakiya's Google Drive PDFs were not downloaded.

- **D-082** (2026-12-14) **Sri Lanka: ACJU zone tables.** Researched by a Claude subagent. The All Ceylon
  Jamiyyathul Ulama (a1, scholarly_or_madhhab) publishes text PDFs per zone.
  - Its perpetual sheets give 367 rows: Colombo over 6 months, Kandy, Jaffna, and the Galle/Matara zone (as
    Galle) over 2 months each. They are dated 2026, as IN.a3 and BD.s1 are, and a printed 29 February is held as
    undatable. A dated Ramadan 1448 sheet adds 38 Colombo rows (Feb-Mar 2027), equal to the perpetual times.
  - The sheets print both ASR-SHAFIE and ASR-HANAFI. The Shafi'i column is mapped to asr and the Hanafi one kept
    as printed; neither is labelled as the main one (owner question 50).
  - The fit over 405 rows, 4 cities and 4 seasons is Fajr 19.8, Isha 18.1, standard Asr, Dhuhr and Asr +1, worst
    1 min. Out of sample, the worst is 2 min; the zone reference points are not printed.
  - ACJU's 2025 statement asking Zone 01 mosques to call the Ramadan Maghrib adhan 1 min after the calendar time
    is kept as operational: it is the ulama body instructing mosques about its own calendar. It is not a seasonal
    rule. The "in practice to this day" line has no kind (owner question 34).
  - The Muslim Affairs department's widget differs (Fajr 04:58 against 4:51). It looks like a generic plugin and is
    not recorded.

- **D-083** (2026-12-14) **Libya follow-up.** The local Qwen worker checked ifta.ly again and found nothing usable.
  Its API (api.ifta.ly/api/v1/prayer-time) returns day and month with no year or city and ignores parameters;
  the homepage renders in the browser; and Wayback has no copies of the API. awqaf.gov.ly still answers with a
  Cloudflare 403, not bypassed. The D-055 hold stands, and Libya is unchanged.

- **D-084** (2026-12-14) **UAE: impossible Maghrib cells.** The Awqaf Abu Dhabi monthly table (a2) missed its fit
  by 689 min. The cause is four Maghrib cells printed earlier than the same day's Asr (e.g. '06:23 ص'). Following
  D-062, a cell that cannot be a time in its row is kept as `maghrib_printed` and not compared. This is not a fit
  filter: the test is only the printed order of the day's own times. The two cells that are odd but possible
  (2015-12-25 and 2016-01-11) stay as printed. Rule for future tables: a printed time that falls outside the
  day's own prayer order is kept as `<field>_printed`. Everything else is compared as printed.

- **D-085** (2026-12-14) **Joined times in PDF text; Iran.** Some PDF text layers run a row's times together
  with no separator ("4:436:0712:1118:1518:3423:22"). A table file may declare `joined_times`. `row_in_text`
  then accepts the row's times one directly after another (an optional single space allowed), in prayer order or
  in the declared `printed_order`. The order may name printed-only columns (e.g. `sunset_printed`), which must then
  match in place too. At least four times are needed, and the chain may not start inside a longer number
  (test_d085.py, mutation-checked).
  Iran, by a Claude subagent: the University of Tehran Institute of Geophysics' Calendar Center (a1, now
  state_technical) publishes yearly text PDFs per city.
  - Wayback copies give the full Solar Hijri year 1404 for Tehran, Mashhad, Tabriz, Shiraz and Ahvaz: 1,825 rows.
    Dates are converted from 1 Farvardin 1404 = 2025-03-21, and every printed weekday agrees.
  - The tables print no Asr or Isha. Sunset and midnight are kept as printed.
  - The fit is Fajr 17.7, Maghrib 4.5° below the horizon, offsets 0, worst 1 min. Out of sample, the worst is
    1 min for every training city.
  - Claims:
    - A 2010 Khabaronline article by a Calendar Center expert states 17.7° / 4.5° (secondary, method) and says
      IRIB announces these times (operational).
    - Mehr reports that most people follow IRIB's adhan (usage).
    - The Institute's own report that the Leader agreed its council's view be followed is recorded under
      sanctions with no kind (owner question 51).

- **D-086** (2026-12-14) **UAE: Dubai's IACAD tables.** The local Qwen worker found IACAD's own yearly "Prayer
  Timings - Dubai" xlsx files (Wayback copies, 2022 to mid-2025): 1,273 rows, 42 months.
  - The files store Asr, Maghrib and Isha as 12-hour fractions. They are converted +12 h, which puts every row
    back in prayer order.
  - The fit is Fajr 18.2, Isha 18.1, standard Asr, small offsets, worst 1 min.
  - iacad.gov.ae itself answers 403, which was not bypassed.
  - The coordinator corrected the claims. emirates247's "data sourced from IACAD" is republishing, so it is moved
    to publishes. Khaleej Times' report that IACAD will adopt a Shariah committee's calendar has no kind.
  - The pipeline cannot read xlsx text yet, so these rows do not count until xlsx extraction is added.

- **D-087** (2026-12-14) **Russia: three muftiates' tables.** Researched by a Claude subagent. Each producer is
  recorded neutrally as community.
  - DUM RT (a2, Tatarstan): its CSV for Kazan gives all of 2026, 365 rows. It prints Fajr and a mosque Fajr time,
    and a fixed 12:00 Zuhr. Its own page states Hanafi Asr and summer rules: Isha = sunset + 1 h 30 min, and sahur
    ending 2 h before sunrise. They have no dates, so no seasonal rule is added. Two operational claims say
    Tatarstan mosques pray at the printed times.
  - TsDUM (a3): its cdum.ru pages give 2026 for Moscow, Khabarovsk, Salekhard and Astrakhan, 1,460 rows. The year
    is printed in the page's menu, and every weekday agrees. In Salekhard, 10 Fajr/Isha cells outside the day's
    prayer order are kept as printed (D-084).
  - Dagestan (a4): 153 Makhachkala rows from islamdag.ru, which is co-publishing (own: false). 152 of them equal the
    Muftiate's own undated JSON.
  - Fits:
    - a4: Fajr 17.6, Isha 14.9, standard Asr, worst 1 min.
    - a2 and a3: October to February fits within 1 min (a3 18.3/17.3, Hanafi), but April to August needs a summer
      rule that no source states. Worst 59 min (a2) and 232 min (a3, Salekhard).
  - The Minbar 2021 "usage" quote is by the head of the Muftiate's own commission, so it has no kind.
  - Expected: all S3; a4 R3, a2 and a3 R4.
  These tables show how Russian muftiates handle summer and polar latitudes, which bears on Game Pause's polar
  rules (owner question 52).

- **D-088** (2026-12-14) **xlsx text extraction.** Added `xlsx_to_text` to the fetch pipeline, written by the local
  Qwen worker and reviewed by the coordinator. It uses only the standard library. An .xlsx (by content type, or a
  zip whose URL ends in .xlsx) is stored as text with one line per sheet row, cells in column order. Cells with a
  time or date format print as "H:MM" or "YYYY-MM-DD", from the 1900 serial system. This is the spreadsheet
  counterpart of `pdf_to_text`: the cached text of the producer's own file is what `row_in_text` checks. Tests are
  in test_xlsx_text.py. With this, Dubai's IACAD rows (D-086) can be checked.

- **D-089** (2026-12-14) **Niger.** The local Qwen worker found no producer online. ANP, Le Sahel and ORTN print no
  prayer tables, and the CIN only announces religious dates. Every Niamey table online is an aggregator. Niger is
  unchanged; it may need offline evidence.

- **D-090** (2026-12-14) **Russia: summer and high-latitude rules.** Researched by a Claude subagent; analysis
  scripts are in scratch/claude_ru_summer/.
  - DUM RT states its rule in its own news posts (2015, 2016). Above 48° N, Fajr and Isha "cannot be calculated"
    for part of the year. The general rule takes the time of the nearest region on the same longitude below 48°.
    For Kazan: Fajr 2 h before sunrise and Isha 1.5 h after sunset, 4 (or 5) May to 8 August. 5 primary method
    claims are added to a2 (`high_latitude_rule` only where stated), with no seasonal entry (owner question 53).
  - The 2026 Kazan rows agree with that: angles of about 18° / 15° outside summer, and Isha = Maghrib + 90 and
    Fajr = sunrise - 121 inside the stated window.
  - TsDUM states no rule. Its Moscow and Salekhard rows follow a reference-latitude rule. When the angle is not
    reached, Fajr and Isha take the same share of the night as at 45° N, on the same longitude and date. On
    polar-day dates, the whole Salekhard row is the 45° N row. That holds for 148 of 155 Salekhard days and 94 of
    96 Moscow Fajr, within 2 min, and 44°, 46° and 48° fit worse. It does not fit Khabarovsk.
  - This is an observed pattern, not a stated rule, so nothing is added to the data. It is directly relevant to
    Game Pause's polar behaviour (README: high-latitude rules), and only the owner decides there.

- **D-091** (2026-12-14) **Guinea.** The local Qwen worker found no producer table online. The SGAR site loads but
  carries no timetable; AGP has none; two news sites answer 403, which was not bypassed. The Ramadan "horaires"
  on Facebook have no producer named. Guinea is unchanged.

- **D-092** (2026-12-14) **Burkina Faso.** A Claude subagent found FAIB's Ramadan tables for 2021–2026, with
  printed city and dates. They are text PDFs on faib-calendrier-ramadan.guelya.com, a site marked
  "Copyright © 2024 FAIB" and "Offert par GUELYA".
  - The table has 240 rows: Ouagadougou for all six years, and Bobo-Dioulasso for 2021 and 2026.
  - The only columns are Imsak and Iftar, kept as `imsak_printed` and `iftar_printed`. No prayer is mapped, so
    nothing is fitted and the grade stays C.
  - The times are printed as "5h 17 mn", which `row_in_text` does not read. Each row was matched to its exact
    printed line instead, 240 of 240.
  - FAIB's printed note on the gap from Imsak to Soubh (15 or 20 min) is recorded as a method claim with no
    values.
  - Open questions go to the owner (Q54): is Guelya FAIB's own channel, and is Iftar the Maghrib time?

- **D-093** (2026-12-14) **Sierra Leone.** A Claude subagent found no producer table online. Seven searches
  found only aggregators, and nothing from the Muslim Congress, the United Council of Imams, the Supreme Islamic
  Council or the Chief Imam's office. Sierra Leone is unchanged. As with Niger, it may need offline evidence or a
  Ramadan 2027 newspaper imsakiya.

- **D-094** (2026-12-14) **North Macedonia, recheck.** A Claude subagent re-read the BFI 2025 imsakija image.
  - It is the image D-068 already read. Its only printed place is the footer address "Shkup 1000", so it still
    gives no table under D-045, pending owner question 40. A spot check of 6 rows matched the earlier scratch
    readings.
  - The Skopje Muftiate's "Takvimi" app states no method and offers no public endpoint.
  - New lead, not yet fetched: myftiniashkup.mk/wp-content/uploads/2023/03/Ditari-im-i-Ramazanit.pdf (2.0 MB),
    which may print a place. It is added to the Phase D queue.

- **D-095** (2026-12-14) **The Gambia.** The local Qwen worker found no table it could read. The GSIC posts a
  monthly "GSIC Calendar for Prayer Times" (Greater Banjul, WCR, URR), but only as images on Facebook, which
  refuses a plain GET (HTTP 400). gsic.gm, its radio and the national press print no table. The Gambia is
  unchanged. The Facebook calendars are a lead if the owner can supply copies.

- **D-096** (2026-12-14) **Somaliland, recheck.** The 15 photos in the ministry's 2025-03-04 gallery could not be
  fetched: govsomaliland.org answered HTTP 522 (its own server timing out), and the Wayback Machine holds none of
  them. The article's cover photo shows no timetable. They stay in the Phase D queue to retry later. Owner
  question 43 stays open.

- **D-097** (2026-12-14) **Indonesia: S3 to S2, grade B to A** (country and all 41 cities). Done by a Claude
  subagent and reviewed by the coordinator.
  - Two independent claims were added to a1 (Kemenag):
    - Operational: detikJabar d-6740793 says Kemenag sends the prayer schedule to mosques in every region each
      month.
    - Usage: the Ulul Albab journal (Unissula, 2019) calls Kemenag's times the public's guide across Indonesia.
  - R2 stays: single-city out-of-sample tests miss by 2 min on sunrise and Maghrib, from Kemenag's unknown
    reference heights (D-043).
  - `city_certainty.csv` dates from 2026-12-04 and is only rewritten by `methods.py report`, so it is out of
    date. It still showed Indonesia at R3.
  - Owner question 55.

- **D-098** (2026-12-18) **Iraq.** The local Qwen worker added no new data.
  - It re-ran the existing fits: Sistani a1 is R4 (no Asr or Isha printed), Sunni a3 is R3 (one city, one
    season), and the DWS API rows stay held, since the API prints no place (D-045).
  - Its best lead, almashhad.com's all-governorates imsakiya for 2026-03-12, could not be reached without
    JavaScript.
  - Web search was degraded during the run: the local SearXNG was down, and DuckDuckGo rate-limited the worker.

- **D-099** (2026-12-18) **Sudan.** Done by the local Qwen worker and reviewed by the coordinator.
  - New source s1, the Sudanese Islamic Fiqh Academy: its archived pages record its council authorising the
    prayer-time tables for 2015 and 2017. The pages don't say who computed them, so this is kept as a sanction,
    not a self-approval (owner question 56).
  - New source s2, almashhad al-Sudani: its 1447 Ramadan imsakiya for Khartoum gives 30 rows, which pass
    `row_in_text`. The site names no producer.
  - Fit: Fajr 18.7°, Isha 90 min after Maghrib, standard Asr, worst miss 1 min. That is one city in one Ramadan,
    so Sudan stays C.
  - The Academy's 2009 calendar PDFs (7.0 and 6.6 MB) were not fetched.

- **D-100** (2026-12-18) **Tajikistan.** Done by the local Qwen worker and reviewed by the coordinator.
  - New table TJ.a1.namaz_dushanbe_2025_2026: 427 rows for Dushanbe over 14 months and all four seasons, from
    Wayback `id_` copies of the Islamic Center's own /tj/namaz/ page. All rows pass `row_in_text`.
  - The 2026 rows match the older table exactly. The older table's API anchor no longer answers a plain GET.
  - Dhuhr is printed as a fixed 12:40 all year. With everything else fitted, the worst miss is 26 min, so Tajikistan
    stays R4 and grade C.
  - Whether the fixed Dhuhr is a congregation time, which would be modelled as a printed-only column, is a
    question for the owner (Q57). Standing is unchanged at S3.

- **D-101** (2026-12-18) **Uzbekistan.** Done by the local Qwen worker and reviewed by the coordinator.
  - New source s2, type community: the islomiy.info prayer-times widget, linked from islamonline.uz. Its table
    gives 93 rows for Tashkent, Samarkand and Nukus in December 2026, all passing `row_in_text`, plus a primary
    Hanafi-Asr method claim.
  - The widget's header names the Muslim Board of Uzbekistan, but no link from the Board was verified. Its times
    differ from a1's by 1–5 min.
  - Fit: Fajr 15.2°, Isha 15.7°, Hanafi Asr, worst miss 7 min; out of sample, misses reach 14 min. So s2 is R4,
    and Uzbekistan stays C.

- **D-102** (2026-12-18) **Kosovo.** The local Qwen worker added no new data.
  - bislame.net is dead. Its archived widget and bislame.com's API print no place (D-045).
  - The 2026 takvim PDFs on dituriaislame.com hold only BIK's own approval statement, which owner question 34
    covers. The existing XK.a1.takvimi_2026 table is unchanged.
  - No media outlet reprints the takvim as text. Kosovo stays C.

- **D-103** (2026-12-18) **Djibouti: S4 to S1 expected; R4 stays.** Done by the local Qwen worker and reviewed by
  the coordinator. Source a1 (the Ministry of Muslim Affairs and Waqfs) is now type state_religious, with claims
  quoted from the Journal officiel:
  - Décret 2008-0260 art. 9 tasks the Haut Conseil Islamique with "publier un calendrier fixant les horaires de
    prières" (sanction).
  - Loi 190/AN/12 art. 5.1 says the capital's mosques call the adhan by the calendar the HCI publishes (sanction).
  - Arts. 5.2 and 5.5 cover the two Fajr calls, the first half an hour early, and the Ramadan Souhour call by that
    calendar (operational).
  - No table is online: the ministry has only Facebook, and the lanation.dj widget prints no place. Grade C
    expected (was D).
  - Owner question 58 asks about the early Fajr call and whether these claims belong to a1 or to the HCI as its
    own source.
- **D-104** (2026-12-18) **Côte d'Ivoire.** Done by the local Qwen worker. Source a1 (COSIM) now has type
  chartered_traditional (uncertain), with claims from 2010 abidjan.net articles and a COSIM Facebook post:
  - computes: method claims, origin prayer.al-islam.com, with offsets for interior towns;
  - publishes: table claims;
  - usage: COSIM "informe les différentes mosquées" of the times.
  - Its calendars exist only as images or PDFs, reported but not read (cosim-ci.org calendrier JPEG 249 KB; the
    2025 Ramadan PNG 605 KB). It stays C.
- **D-105** (2026-12-18) **Qwen round with no data change.**
  - Lebanon: the round was cut short when almanar.com.lb and archive.org became unreachable, so the Saida PDFs
    were not fetched. It stays B.
  - Palestine: the worker timed out after finding Dar al-Ifta's publications page with yearly riznama and
    imsakiya PDFs. That is a lead for the next round.
  - Chad, Eritrea, Cameroon and Ghana: no producer table online. Chad's only dated 2026 calendar is a
    Facebook repost behind a login, and shabait.com answers 403. Ghana's bodies have no websites.
  - Nigeria: NSCIA, the Sultanate, JNI, ASQIN and Hisbah have no table online. Vanguard (403), the Nation (401)
    and Daily Post (410) were reported, not bypassed.

- **D-106** (2026-12-18) **Palestine.** Done by the local Qwen worker and reviewed by the coordinator. Expected S3 to
  S2 for a3; R4 stays.
  - a3 (Palestinian Dar al-Ifta) gains two claims:
    - sanction, primary: darifta.ps's own 2024-03-05 notice names the perpetual ("dahri") al-Aqsa timing as the
      approved schedule for Fajr, Maghrib and the other times;
    - usage, secondary: an An-Najah fatwa page says the muezzins follow the taqvim.
  - Why no usable table:
    - The yearly riznama PDFs for 2022–2026 are each over 10 MB, so none was fetched.
    - The 2012 Jerusalem table's PDF text runs column by column, so none of its 48 rows passes `row_in_text`.
  - For reference only, a fit on those rows read by position gives Fajr 18.1°, Isha 17.9°, worst 2 min, using the
    calendar's fixed UTC+2 clock.
  - Owner question 60.

- **D-107** (2026-12-18) **Lebanon.** Done by the local Qwen worker and reviewed by the coordinator.
  - The al-Manar table LB.s2 grows from 552 to 952 rows: Beirut, Saida, Tripoli and Tyre in 7 months of 2026,
    all four seasons, all text PDFs, every row passing `row_in_text`.
  - Fit: Fajr 16°, Isha 15°, standard Asr, no offsets. The worst miss is 2 min, on five October Maghrib days, which
    are kept (D-048). All out-of-sample city tests are within 2 min.
  - Attribution changes with the month. The October–December sheets print "according to the office of the
    shari'i representative of Imam Khamenei", and the January/April/July sheets print a different "according to
    the opinion of" line. This is recorded as claims; s2 is not split (owner question 61).
  - New source s4, type community: the Islamic Maaref Network's Telegram channel, which posts daily times under
    the same attribution.
  - Lebanon stays B.

- **D-108** (2026-12-18) **Kazakhstan; Jordan rechecked.** Done by the local Qwen worker and reviewed by the
  coordinator.
  - New table KZ.a1.muftyat_api_4cities_2025_2026, from the Muftiate's own API, which prints city and year: 192
    rows for Almaty, Astana, Shymkent and Petropavl, on the 1st and 15th of each month of 2025–26, all passing
    `row_in_text`. Imsak, sunset and midnight are kept as `_printed`.
  - Fit: Fajr 15°, Isha 15°, Hanafi Asr, worst miss 1 min. Out of sample, every city misses by 2 min, because the
    API's offsets differ by latitude band (±3 min below 48° N, ±5 min at or above); no text states this. It stays R2.
  - The worker added a "usage" claim from vaqtinamoz.asia, which only says the QMDB publishes the times and
    credits it as its data source. The coordinator cleared its evidence_kind, since co-publishing is not usage.
    Kazakhstan stays S3, grade B.
  - No summer or high-latitude rule is stated anywhere.
  - Jordan was already A (S1 R2); awqaf.gov.jo still times out, so no second city was added.

- **D-109** (2026-12-18) **Kyrgyzstan: R2 to R1 expected.** Done by the local Qwen worker and reviewed by the
  coordinator.
  - New table KG.a1.kmdb_api_2025_3cities: 1,095 rows for Bishkek, Osh and Karakol, every day of 2025, from the
    Muftiyat's own documented API. Each response prints the place name; every row passes `row_in_text`.
  - Fit: Fajr 18.1°, Isha 15.9°, Hanafi Asr, worst miss 1 min. All three out-of-sample tests are within 1 min.
  - Karakol is not in major_cities.json, so its rows carry the town's standard coordinates (42.4908° N,
    78.3936° E). Those come from a lookup, not from the fit (D-048). Adding Karakol to the city list is for the
    owner.
  - Standing stays S3: Sputnik only co-publishes, and the old vaqtinamoz claims no longer load (HTTP 520) but are
    kept. Expected grade: B.

- **D-110** (2026-12-18) **India.** Done by the local Qwen worker and reviewed by the coordinator.
  - New table IN.a2.dei_web_dec2026_delhi_hyd_mum_lko: 124 rows from Dawat-e-Islami's live pages for December 2026,
    covering Delhi, Hyderabad, Mumbai and Lucknow. All rows pass `row_in_text`. Delhi was missing from the old a2
    table.
  - One primary table claim was added for a2.
  - Fit over both a2 tables: Fajr 18.2°, worst miss 1 min, out-of-sample worst 2 min. Both printed Asr columns
    (Shafi and Hanafi) are kept unmapped.
  - Two seasons only, so R3 is expected. A third season needs a re-fetch in March 2027.
  - Nothing found for Deoband (403/406, reported, not bypassed), Nadwa, Jamia Nizamia, Imarat-e-Shariah or
    Samastha. Search was degraded throughout the run.

- **D-111** (2026-12-18) **United Kingdom; stated high-latitude rules.** Done by the local Qwen worker and reviewed
  by the coordinator.
  - a1 (London Unified Prayer Timetable, type community, valid_from 2011) gets method claims from the East London
    Mosque and londonsalahtimes.com.
  - New table GB.a1.london_unified_2026_2027: 730 rows for London over 24 months, all passing `row_in_text`, with
    `printed_order` set because sunrise is printed before Fajr.
  - Fit: the stated margins reproduce exactly, but Fajr and Isha miss by up to 18 min in a seasonal pattern. The
    source describes them as observation-based (Hizbul Ulama), so this is reported, not fitted. R4 is expected.
  - Standing: the East London Mosque's "several mosques agreed to a common timetable" is the producer's own text,
    and Islam Channel only co-publishes. The coordinator cleared both evidence_kinds. Noor Ul Islam Mosque's
    statement that it follows the timetable stays as usage. Expected S3, grade C (it was D).
  - New source s1, Wifaqul Ulama, states its rules word for word:
    - Fajr 18°; in perpetual twilight, Aqrabul-Ayyam (the nearest day with twilight) or Nisful-Layl (half the
      night).
    - Isha 15° at 48° latitude or higher, and 18° below.
    - Dhuhr = istiwa' + 4 min; Maghrib = sunset + 5 min.
  - These are the first verbatim high-latitude rules from a UK body. They bear on Game Pause's polar handling, which
    stays the owner's decision (Q62).
  - Wifaqul's PDFs print day numbers but no month, so D-045 blocks them.

- **D-112** (2026-12-18) **United States.** Done by the local Qwen worker and reviewed by the coordinator.
  - a2 (Moonsighting Committee, type community) gets primary method claims from how-we.html: seasonal Fajr and
    Isha functions, Dhuhr +5, Maghrib +3, Asr factors. It also gets two table claims.
  - New table US.a2.moonsighting_praytable_2026: 1,825 rows from its praytable.php API, all of 2026, for New York,
    Chicago, Houston, Los Angeles and Dearborn. All rows pass `row_in_text`.
  - The API prints only the coordinates the request sent, so these rows are calculator output at chosen points,
    not a published table for a named place (D-045). They are kept, but give no evidence that anyone uses them.
    Owner question 63.
  - Fit: Dhuhr +5 and Maghrib +3 reproduce. Fajr and Isha follow seasonal functions that no single angle fits:
    worst miss 11 min in sample, 24 min out of sample. So R4.
  - No US mosque or independent text says it follows a2.

- **D-113** (2026-12-18) **Germany.** Done by the local Qwen worker and reviewed by the coordinator. D to C
  expected.
  - a1 (Diyanet/DITIB, type community) gets table claims from Diyanet's own Berlin page and ditib.de, and two
    standing claims:
    - operational: the DITIB Yeni Camii mosque in Arnsberg says the current Diyanet calendar is authoritative;
    - usage: AlmancaX says most mosque associations publish a Diyanet-compatible calendar.
  - New table DE.a1.diyanet_yearly_2026: 156 rows for Berlin, Köln, Hamburg and München, on days 1, 10 and 20 of
    every month plus Ramadan 1448 days. All rows pass `row_in_text`.
  - Fit: from September to April, Fajr 18° and Isha 16° match within 1 min, with Diyanet's temkin offsets. From May
    to August, Fajr and Isha follow a fixed share of the night, about 0.218 and 0.195, a rule no source states.
    The worst miss is 24 min, so R4. The rows are kept and the pattern is not modelled (D-048).
  - This is a third observed or stated high-latitude rule, after DUM RT and TsDUM (D-090) and Wifaqul Ulama
    (D-111). It goes to owner question 62.

- **D-114** (2026-12-18) **Philippines.** Done by the local Qwen worker and reviewed by the coordinator.
  - a1 (Bangsamoro Darul Ifta) is typed state_religious, with one primary claim from its archived "Prayer Time
    Schedule for BARMM" page. That page embeds IslamicFinder widgets set to 18° / 17° for five provinces.
  - The coordinator moved the claim from computes to publishes: BDI shows a third party's times, it does not
    compute them. The widget angles are not recorded as BDI's method.
  - ncmf.gov.ph answered 403, which was reported, not bypassed. BDI's live site is under maintenance, and its 2019
    province time-interval PDF is gone.
  - No table, no change.

- **D-115** (2026-12-18) **Norway; another high-latitude rule.** Done by the local Qwen worker and reviewed by the
  coordinator.
  - a1 (Islamsk Råd Norge, felles bønnetid, type community) gets these claims:
    - sanction, primary: "all digital tables … printed material … and applications must follow the same master
      data". IRN is an umbrella council instructing its member mosques (cf. D-082).
    - operational, primary: the 2022 "Felles bønnetid" declaration PDF, in which signatories commit to follow the
      agreement. Whether the PDF is a signed pledge or a blank form is owner question 64.
    - usage, secondary: Utrop says the calendar is available at most mosques.
    - method, secondary (unrollapp.com): about 16° Fajr and 15° Isha, and in summer the times of the nearest
      place and date with normal nights.
  - IRN's "mosques that sign can get an API licence" is its own offer, so the coordinator cleared its
    evidence_kind.
  - New table NO.a1.bonnetid_2026: 40 rows for Oslo, Bergen, Trondheim and Tromsø from the bonnetid.no API, which
    prints date and kommune. All rows pass `row_in_text`.
  - Outside summer, the rows match 16° / 15°, Dhuhr +5 and Maghrib +5 within 2 min. Three things break a single
    model, so it stays R4:
    - Asr switches from shadow ×2 (October–March) to shadow ×1 (April–September);
    - May–August Fajr and Isha follow the nearest-place-and-date rule;
    - Tromsø follows yet another polar rule.
  - This is the fourth high-latitude rule recorded (after D-090, D-111 and D-113), and the first with a seasonal
    Asr switch. Expected S1, grade C (it was D).

- **D-116** (2026-12-18) **Sweden: R1 expected; MWL's high-latitude decisions quoted.** Done by the local Qwen
  worker and reviewed by the coordinator.
  - a1 (Islam.nu, type community) gets three primary method claims from its own 2020 e-book:
    - It follows the times of IslamicFinder, which are based on MWL's decisions and angles.
    - MWL's 1986 fatwa: in the period without the signs, follow the nearest place where they are seen; it suggests
      cities at latitude 45.
    - MWL's 2009 fatwa: estimate Fajr and Isha instead of going to the nearest city.
  - New table SE.a1.islam_nu_monthly_2026: 483 rows for Stockholm, Gothenburg and Umeå over six months, including
    June. All rows pass `row_in_text`.
  - Fit: Fajr 18°, Isha 17°, standard Asr, no offsets, worst miss 1 min, all out-of-sample tests within 1 min.
  - The June rows fit only under the fitter's default high-latitude rule, angle-based (praycalc). That is the
    IslamicFinder default, not the 45° rule or the 2009 estimation. So the data follows a calculator's default,
    while the stated text cites MWL's decisions.
  - The 45° of MWL's 1986 decision is the same latitude found in TsDUM's tables (D-090). This is the fifth
    high-latitude finding, and it goes to owner question 62. Expected S3 R1, grade B.

- **D-117** (2026-12-18) **Finland: a stated "1/5 of the night" summer rule.** Done by the local Qwen worker and
  reviewed by the coordinator.
  - a2 (Rukousaika.fi, type community) gets primary method claims from its own page:
    - Its table is computed by the International Astronomical Center following MWL guidelines.
    - Dawn angle 18°, night angle 17°.
    - Summer "is based on the 1/5 of the night principle".
    - Elevation 120 m, noon +2.
    - The summer windows are printed (Fajr 19 April–24 August, Isha 22 April–21 August, ECFR) without a formula.
      No seasonal entry was added.
  - New table FI.a2.rukousaika_helsinki_2026: 365 rows. Asr, Dhuhr, Maghrib and sunrise match within 1 min.
    Fajr misses by up to 38 min and Isha by up to 60 min, because the fitter has no 1/5-night rule, so R4.
  - a1 (Ahmadiyya, ansar.fi) gets table claims. New table FI.a1.amj_finland_2026 has 3 × 365 rows for Helsinki,
    Tampere and Oulu. It prints fixed summer values for Fajr, Maghrib and Isha, so R4.
  - Germany's unstated summer shares (about 0.218 and 0.195 of the night, D-113) are close to 1/5. They may follow
    the same rule.
  - Adding a "fraction of the night" rule to the fitter would let these tables be tested against the stated rule.
    That is a methodology change, kept for the owner (Q65). Expected S3 R4, grade C.

- **D-118** (2026-12-18) **Canada; the Moonsighting Committee's stated latitude bands.** Done by the local Qwen
  worker and reviewed by the coordinator.
  - a2 (Moonsighting Committee, type community) gets primary method claims from its own how-we.html:
    - Up to 55°: the more favourable of the 18° time and its latitude/season functions.
    - 55–60°: Sab'u Lail, 1/7 of the night.
    - Above 60°: "slide down to 60 degrees" and use 1/7 of the night in summer.
    - Dhuhr +5; Maghrib +3 (Sunni) or +17 (Shia); Asr factors.
  - New table CA.a2.moonsighting_praytable_2026: 1,460 calculator rows for Toronto, Montréal, Edmonton and
    Vancouver. As with the US (D-112), the API prints only coordinates; owner question 63.
  - New source s1, Al Rashid Mosque Edmonton (type community, city scope): its table CA.s1.alrashid_monthly_2026
    has 92 rows over 3 seasons, with iqamah columns kept as `_printed`. Winter fits 18° / 17° within 3 min; May
    follows a rule no source states. Worst miss 25 min, so R4.
  - Nothing found for Toronto, Montréal, Vancouver or Inuvik. FCNA answered 403, which was not bypassed.
  - This is the seventh high-latitude rule recorded, covering 1/7 of the night and latitude capping. It goes to
    owner questions 62 and 65. Expected grade C.

- **D-119** (2026-12-18) **France.** Done by the local Qwen worker and reviewed by the coordinator.
  - a1 (Grande Mosquée de Paris, type community) gets a table claim from its own page, and secondary method claims
    for 18° / 18° (Saphirnews 2012, Muslim Pro).
  - a2 (Musulmans de France): a secondary 12° method claim. Its own domain now serves a casino page.
  - a3 (CFCM): a self-description claim.
  - The worker filed two usage claims, and the coordinator cleared both evidence_kinds:
    - Saphirnews only says GMP and UOIF "establish" calendars, which is reputation;
    - Muslim Pro only states GMP's method.
  - No table: GMP publishes one image per season for Paris only, Lyon shows only today's times, and nothing was
    found for Marseille or Lille. France stays at its current grade. Sampling mosques directly (phase E) may be the
    only path.

- **D-120** (2026-12-18) **Netherlands; Diyanet's one-third-of-the-night limit.** Done by the local Qwen worker and
  reviewed by the coordinator.
  - a1 (Diyanet / ISN, type community) gets table claims from diyanet.nl and Diyanet's Amsterdam page. It also gets
    a secondary method claim from Hürriyet: Isha and Imsak are no later than one third of the shar'i night.
  - New table NL.a1.diyanet_yearly_2026: 156 rows for Amsterdam, Rotterdam, Den Haag and Utrecht, all seasons.
  - Fit: winter matches 18° / 16° plus temkin within 1 min. Summer Fajr and Isha shrink, with a worst miss of 25 min
    out of sample. This is the same pattern as Germany (D-113), and could match the 1/3 limit or a 1/5 share; the
    fitter cannot test either yet (Q65).
  - The Mevlana Moskee "operational" claim computes by Diyanet's method through Aladhan, which is not use of ISN's
    table. The coordinator cleared its evidence_kind.
  - Expected S3 R4, grade C (it was D).

- **D-121** (2026-12-18) **South Africa.** Done by the local Qwen worker and reviewed by the coordinator.
  - a3 (Jamiatul Ulama SA, type scholarly_or_madhhab) gets a primary method claim of Fajr 18° and Isha 17° from
    its salaah-times page, plus two table claims (its API declares "method": "MWL").
  - New table ZA.a3.jusa_api_2025_2026: 487 rows for Cape Town, Johannesburg and Durban over 6 months and 4
    seasons, from JUSA's own API. All rows pass `row_in_text`. The Shafi Asr is kept as `asr_shafi_printed`.
  - Fit: Fajr 18.1°, Isha 17°, Hanafi Asr, no offsets, worst miss 2 min. The stated 18° / 17° gives a worst miss of
    3 min. Out of sample, the worst miss is 4 min, so R3 or R2.
  - No usage or sanction evidence found. Expected grade C (it was D).

- **D-122** (2026-12-18) **Australia.** Done by the local Qwen worker and reviewed by the coordinator.
  - a1 (Darulfatwa, type community) gets a primary method claim (its definition of twilight) and two table claims.
  - New table AU.a1.darulfatwa_sydney_daily_2021_2026: 27 rows for Sydney, mostly from Wayback copies of its daily
    page, covering 26 months and 4 seasons. All rows pass `row_in_text`.
  - Fit: Fajr 18.9°, Isha 18.4°, worst miss 8 min, so R4. Dhuhr and Isha drift between 2024 and 2025, which no
    source explains.
  - Not used:
    - Darulfatwa's other cities need JavaScript.
    - The ICV API prints no year or city (D-045).
    - PDFs reported only: Darulfatwa's 2023 Ramadan PDF (2.93 MB) and the LMA's 2026–27 calendar (5.15 MB).
  - Expected grade C (it was D).

- **D-123** (2026-12-18) **Brazil.** Done by the local Qwen worker and reviewed by the coordinator.
  - a2 (Instituto Islâmico Brasileiro, type community) gets a method claim and two table claims.
  - New table BR.a2.institutoislamico_monthly_api: 366 rows for São Paulo, Rio de Janeiro and Curitiba over 4
    seasons. All rows pass `row_in_text`.
  - Fit: Fajr 18°, Isha 17°, standard Asr, Dhuhr +1, worst miss 2 min.
  - The coordinator found two problems:
    - The API's JSON is in Aladhan's format (timings, date.gregorian, meta.method "Muslim World League"). The
      institute very likely passes Aladhan's MWL calculation through, so the good fit shows that calculator, not
      the institute's own method.
    - The response prints no place; the city is only in the request URL. This is the calculator case of owner
      question 63, so the table is kept but its standing as the producer's own table is for the owner.
  - FAMBRAS, CDIAL, Mesquita Brasil and SBMRJ publish no dated table. Expected S3, with R1 if accepted. Grade C or B.

- **D-124** (2026-12-18) **Argentina.** Done by the local Qwen worker and reviewed by the coordinator.
  - a1 (CIRA, type community) gets a table claim.
  - New source s2, Centro Cultural Islámico Rey Fahd (type community), gets two table claims.
  - No table: both publish only PDFs or images. These were reported, not read: CIRA's November 2020 PDF (130 KB) and
    2020 Ramadan PDF (1.16 MB), and Rey Fahd's Horarios-del-Salat.pdf (2.65 MB). The old HTML calendars print no
    place or no year (D-045). No Córdoba table exists online.
  - No grade change expected beyond typing.

- **D-125** (2026-12-19) **Japan.** Done by the local Qwen worker and reviewed by the coordinator.
  - a1 (Tokyo Camii, Diyanet, type community) gets 3 method claims and 3 table claims.
  - New source s1, Kobe Muslim Mosque (community), gets a table claim. Its page prints no month or year (D-045).
  - New table JP.a1.tokyocamii_monthly_2024_2025: 92 rows for Tokyo in 3 seasons, from Wayback `id_` copies. All
    rows pass `row_in_text`.
  - On all 13 Fridays the Dhuhr cell prints 12:45, which the page's own note gives as the Jumu'ah time. The
    coordinator moved those cells to `jumuah_printed`, following D-084: kept, labelled by the source, and not fitted.
  - Fit: Fajr 18.1°, Isha 16.9°, Hanafi Asr, no offsets, worst miss 1 min. One city, so R2 expected.
  - Not read: Kobe's yearly PDF (6.7 MB) and Tokyo Camii's December 2026 PDF (479 KB). Sapporo needs a login;
    Kamata Mosque answered 403.
  - Expected S3 R2, grade B (it was D).

- **D-126** (2026-12-19) **South Korea.** Done by the local Qwen worker. a1 (Korea Muslim Federation, type community)
  gets a primary method claim, from a Wayback copy of its page: MWL, "no arbitrary corrections", Seoul 37.6° N /
  127° E. It also gets three table claims, including that other regions differ by a few minutes. No table: the KMF
  board answers 403, which was not bypassed, and its monthly posts are images.

- **D-127** (2026-12-19) **Why rounds 2–3 barely moved the city totals** (A 168, B 71, C 553, D 745).
  - In community_split countries the city answers record that several sources may be followed, with unmeasured
    shares. The grader caps those cities at S4, grade D, whatever each source's own grade (see the Stockholm
    city: "applies = community_split").
  - The country grade is its weakest national authority's grade.
  - So the improved sources show only at source level. Examples:
    - SE a1 is S3 R1 B, with 3 cities and out of sample.
    - NO a1 is S1.
    - ZA a3 is S3 R2 B.
    - DE a1 is S2, and KG a1 is R1.
  - Whether a community_split country can be graded by its best-evidenced source, or by measured mosque shares
    (phase E), is a methodology question for the owner (Q66).

- **D-128** (2026-12-20) **High latitudes: measure which rule each printed table follows.** New module `highlat.py`
  and `data/high_latitude_fit.json`. It tests six families of rules on every local table at or above 45° and scores
  them on rows not used to choose them. It changes no grade; the fitter keeps its angle-based default (answers Q65).
  The Fajr and Isha errors below are minutes on short nights (under 11 h), out of sample.

  | Source | Best rule | Mean / 95% within | Angle-based default |
  |---|---|---|---|
  | DE a1, NL a1 (Diyanet) | at most 0.215 (Fajr) and 0.195 (Isha) of the night, 18° / 16° | 2.4–2.6 / 10 | 21–27 / 37–44 |
  | CA a2 (Moonsighting Committee) | its seasonal function; red-twilight variant for Isha | 0.2–0.3 / 0 | 8–11 / 20–25 |
  | RU a3 Khabarovsk | night share at 48°, as a cap | 0.4 / 1 | 12–18 / 45–75 |
  | RU a3 Salekhard | night share at 45° | 0.4–0.7 / 1–2 | 37–39 / 77–83 |
  | RU a3 Moscow | night share at 45°, except about 20 days around each switch | 2 / 2–5 | 14–15 / 41–45 |
  | SE a1, KZ a1 | angle-based | 0.2–0.3 / 0–1 | the same |
  | GB a1 London | Fajr: night share at 45° as a cap, 16.5° + 3 min. Isha: no good rule | 1.3 / 3; Isha 3.3 / 8 | 13–34 / 27–53 |
  | CA s1 Alberta (15 test rows) | Fajr 0.25 of the night, Isha sunset + 75 | 2.0 / 11; 0.9 / 1 | 21–63 / 26–76 |
  | FI a2 Helsinki | Fajr 0.40 of the night; Isha night share at 45° | 3.6 / 10; 4.8 / 3 | 19–32 / 54–55 |

  - **No single rule fits every authority**, so an app must choose the rule by source, like the angles.
  - The Diyanet shares were fitted. The basis is the September 2021 Istanbul congress of Diyanet and the European
    Council for Fatwa and Research: a scheme "based on the Islamic definition of one third of the night", with a
    minimum night of five hours, in use in Europe from 2023 (Hürriyet, 15 Nov 2022). Its exact formula is not
    published on the pages read. The congress text gives Isha 17°; the tables fit 16°.
  - Khabarovsk, unexplained in D-090, is now explained.
  - Finland's stated "1/5 of the night" (D-117) does not match its own table.
  - The CA a2 rows are calculator output (Q63), so the exact match confirms the formula, not that mosques use it.
  - Not settled: Norway (40 rows; its June–July rows look like sunrise − 60 and Maghrib + 40), FI a1, Isha in London.

- **D-129** (2026-12-20) **The adhan can differ from the printed start.** The owner's goal (2026-12-20) is that an app
  notifies when the local mosque calls the adhan, or close to it, for ten years. So the event is the adhan as
  practised, shown by evidence. `data/adhan_rules.json` and `adhan.py` carry the exceptions; everywhere else the
  adhan is taken at the printed start. Provisional, reversible, and not a ruling on when a prayer is valid.
  - **Turkey.** Diyanet's circular, art. 11: the dawn adhan is called one hour before sunrise in all mosques; in
    Ramadan, at the printed imsak. Its FAQ says the same.
    - Provinces may call at imsak in winter, when sunrise falls after the start of work. Istanbul's mufti's office did so
      for 3 Nov 2025 – 19 Mar 2026 and 7 Nov 2026 – 12 Mar 2027. Bilecik and Osmaniye announced it too; Kocaeli,
      Sakarya and Denizli are reported, but their pages refuse scripts. The dates change yearly, so check each November.
  - **Tatarstan.** DUM RT prints the time the morning prayer "is performed in mosques": sunrise − 91 on all 365 days.
    Zuhr is 12:00 every day.
  - **Tajikistan.** Dhuhr 12:40 every day, Isha Maghrib + 90.
  - **Why fixed Dhuhr times are real adhan times:** each is just after the latest solar noon of the year (Dushanbe
    12:39 and 12:40; Kazan 11:58 and 12:00), so one clock time is valid all year. Ashgabat (13:21 and 13:30) fits too,
    but its only table is an image with no named issuer, so it gets no rule.
  - **Kazakhstan.** The Muftiate's public page prints one dawn time; for Astana on 2026-12-20 it is 06:32, which is the
    API's "fajr" (15°). The mapping was right, and the API's "imsak" is not used.

- **D-130** (2026-12-20) **Divided cities keep grade D and now show their best source.** `best_source` and
  `best_source_grade` are added to `data/city_certainty.csv`. The grade stays, because how many mosques follow the
  source is not measured (answers Q66).

- **D-131** (2026-12-20) **Rows lost to temporary failures.** The grader drops rows whose page is not cached. An
  outage of the web archive (HTTP 503) had dropped every row of Tokyo Camii, which is why it graded R4, and part of
  TJ a1, CA s1, AU a1 and US a2. `fetch --refetch-transient` retries only 429, 5xx and broken connections, never a
  refusal (401, 403). 11 of 17 pages were recovered; one Tokyo month, one Dushanbe month, one Sydney page and
  prayertimesnigeria.com still fail. India a3 had 230 more rows dropped because its column order was not declared.
  - After the regrade: Tokyo Camii is R3 (61 rows over 2 months; the third month would make it R2). No city grade
    changed: A 168, B 71, C 553, D 745. 581 of the D cities now show a better-graded source beside them.
  - `grade` now fits countries in parallel, with a test that the result equals the one-by-one run (2 min 43 s).

- **D-132** (2026-12-20) **Ten years ahead.**
  - With a fixed method, the same calendar day moves by at most 1.1 min at Mecca, Cairo and Istanbul over 2027–2036,
    2.3 at 52.5° N and 2.8 at 60° N (every third day, against 2026). At 69.6° N it can reach 17 min for sunrise.
  - London's printed 2026 and 2027 tables differ by at most 2 min, apart from 7 days of moved clock changes.
  - So the risk is a changed method, not astronomy. Examples: Diyanet in Europe (2023), and Dushanbe, whose printed
    Fajr and Asr moved by up to 15–18 min between 2025 and 2026. Apps need updatable rules with `valid_from`.
  - Target: within 2 min counts as matching; within 5 min is acceptable.

- **D-133** (2026-12-20) **Diyanet in Europe: the published formula replaces our fitted night share.**
  - D-128 fitted a constant share of the night (0.215 / 0.195). It was chosen on German and Dutch tables; on 11 cities
    not used to choose it, it was up to 24 min wrong in Lyon and 39 in Umeå.
  - The project's own site states the criteria (https://awqatsalah.com/sub/34/tespit-kriterleri, read in a browser
    because the page is written by a script). `eurotakvim.py` implements them; nothing in it is fitted.
  - Three points are our reading, because the page does not state them: the gradual change is linear in clock time, the
    night runs between the printed Maghrib and sunrise, and a short night is widened evenly on both sides.
  - Against Diyanet's printed year, worst case in minutes for any prayer: 3 or less in Vienna, Brussels, Stockholm,
    London, Aberdeen, Paris, Lyon, Zurich, Cologne, Hamburg, Munich, Amsterdam and Rotterdam.
  - Up to 6 in The Hague and 10 in Helsinki (Fajr and Isha, summer): the last day with a true Fajr is a near tie there,
    and coordinates slightly different from Diyanet's move it by a day. We keep our coordinates (D-048).
  - Berlin, Utrecht and Paris were near ties too. One margin fixes all three (now 2 or less): a day on which the sun
    passes 18° by less than 0.02° counts as having no true Fajr. Over 15 cities, 5 of the 6 rejected seasons lie under
    0.02° (The Hague's autumn is 0.039°) and no accepted one does. The margin is observed, not stated by the source.
  - Five other readings of which night the third is measured against were tried; none was better overall, so the plain
    one stays.
  - Oslo is up to 5 and Umeå up to 12, where nights are near or under five hours.
  - This shows that the printed times can be computed, not which mosques in each country use them.

- **D-134** (2026-12-20) **Sources may declare a published formula; the grader then fits nothing.**
  - `data/formulas.json` lists them, each with a quote that the source uses the formula: AT a1, BE a2, CH a2, DE a1,
    NL a1. A formula is never discovered by fitting. Only the rounding is chosen.
  - Austria is the strongest case: IGGÖ, the legally recognised body, states the same criteria itself and says it uses
    them throughout the country. Its own monthly tables for Vienna and Graz (490 days, 8 months) are all within 1 min.
  - The tolerance stays 1 min. Berlin misses it on 2 of 39 days and Brussels on 6 of 384, each by 2 min, so those
    sources do not reach R2. A published formula counts as a stated method (R3).
  - Result: AT a1 is R1 and Vienna goes from C to B; CH a2 is R2; DE a1 goes from C to B as a source, shown beside 15
    divided German cities. Totals: A 168, B 72, C 552, D 745.

- **D-135** (2026-12-20) **Mawaqit is not read.** It shows the times set by each mosque, the closest evidence to our goal.
  But its robots.txt shuts out Anthropic's crawlers by name, and its site forbids any commercial use. We do not fetch it
  by any route. Using it would need Mawaqit's permission, which only the owner can ask for.

- **D-136** (2026-12-20) **The dawn adhan in the Balkans is also set from sunrise.**
  - **Bosnia:** the Islamic Community's fatwa service says twice that it is called 30–40 min before sunrise "in most of our
    congregations", and that the other adhans are at the start of their time. Provisional rule: sunrise − 35.
  - **Kosovo:** 45 min before sunrise, from a Q&A site and from a Pristina mosque's own page, which shows calendar, adhan
    and congregation times side by side. Provisional rule: sunrise − 45.
  - Ramadan is not covered by either source, so the printed dawn is kept then.
  - Not shown, so no rule: Bulgaria (one unofficial note says 45 min), North Macedonia, Albania, Serbia, Montenegro,
    Northern Cyprus, Morocco, Kyrgyzstan. Uzbekistan: a regional office of the Muslim Board prints separate "mosque
    prayer times" (Dhuhr 13:00 against a printed 12:23), but it does not say when the adhan is called.

- **D-137** (2026-12-20) **Pakistan: a uniform adhan calendar exists on paper; no rule yet.**
  - In May 2015 the Ministry of Religious Affairs issued one adhan and prayer calendar for Islamabad
    (brecorder.com/news/4296135). Dhuhr's adhan is at a fixed clock time: 13:15 from 15 April to 14 October and 13:00
    otherwise, about an hour after the printed start. The other adhans follow the season.
  - In January 2026 the minister said a new joint calendar for Rawalpindi and Islamabad would come "soon", with a law
    (dailypakistan.com.pk/29-Jan-2026/1906194). We found no sign that it was issued.
  - So the printed start is kept and Pakistan's Dhuhr adhan is marked as probably later. Check again for the new calendar.

- **D-138** (2026-12-20) **`events.py` gives every listed city six adhan times on every date.**
  - Until now about 980 of the 1537 cities had no complete Fajr and Isha method for their best source, so an app would
    have been silent there. A missing time is a missing event.
  - Each answer names its basis. Cities: 523 `model` (the source's measured model), 15 `stated`, 393 `country` (another
    source of the country, `data/defaults.json`), 606 `convention` (a regional convention printed at
    praytimes.org/docs/methods: Karachi for South Asia, Egypt for Africa, Umm al-Qura for Yemen, MWL elsewhere).
  - **A convention is not evidence of local practice.** It exists so that no prayer is missed. It changes no grade.
  - The source's high-latitude rule (D-128, D-133) and the mosque's adhan habits (D-129, D-136) are applied on top.
    Without sunrise or sunset, the day is taken at 45° on the same meridian (Islamic Fiqh Council of the MWL, 1406 AH,
    decree 8, region 3).
  - Measured against the printed tables we hold, before the adhan habits: in 56 of 66 tables every prayer is within
    5 min on at least 95% of the days. Many of those tables also fitted the models, so this shows that the pieces are
    joined correctly; it is not an independent accuracy figure.
  - The other 10: Dushanbe (2 tables, no formula), Norway (no rule found), Salekhard in its polar weeks, Kazan (its
    Dhuhr is a fixed 12:00, set by the adhan rules), London, Helsinki, Astrakhan, Sydney's Isha and Kosovo's Isha.
  - Weakest assumptions: Sudan rests on one Ramadan table; France on one body's 12° angles, which Paris's main mosque
    does not state; Senegal, Fajr up to 5 min off.
  - Minutes for Russia's a3 are now taken as −2 (sunrise) and +2 (Dhuhr, Asr, Maghrib), the same in Moscow, Astrakhan and
    Khabarovsk. The pooled fit had been distorted by Salekhard's polar rows.
  - Bangladesh uses the Islamic Foundation's permanent Dhaka schedule. Its Maghrib for 24 June (17:53, neighbours imply
    18:53) is one hour off, so that single cell is left out of the fit. Libya rests on one official day, 2026-10-13; the
    site now answers scripts with 403, so it was not read again.

- **D-139** (2026-12-20) **India uses Dawat-e-Islami's tables; the export carries the event method.**
  - India, 163 cities: basis changes from `convention` to `country`. Source: Dawat-e-Islami's printed Fajr, sunrise, Dhuhr and
    Maghrib for eight cities, reproduced within 1 min on average. These tables print no Isha or Asr.
  - **Two parts are assumed, not measured in India:** Isha 18° comes from the same department's Pakistani tables (PK a5),
    Asr is Hanafi because Deoband states it. Other Indian bodies may differ; India stays divided (grade D). Kerala keeps
    its own source.
  - Cities by basis now: 523 `model`, 15 `stated`, 556 `country`, 443 `convention`. This replaces the counts in D-138.
  - `export.py` adds to every city `best_source`, `best_source_grade` and `event_method` (basis, source, parameters,
    high-latitude rule, adhan rules), and the CSV the matching `event_*` columns. No grade changes because of it.
  - Release 0.4.0 is built locally only. Publishing it is the owner's decision.

- **D-140** (2026-12-20) **Norway and London get their own seasonal rules.**
  - **Norway** (`norway.py`): the site bonnetid.no labels its dawn "Morgengry 16" and its dusk "Kveldsgry 15". The summer rule
    is not stated anywhere we found, so it is **our description of the printed pages of 2026**: Fajr is held at one clock
    time in spring and autumn and is at latest 60 minutes before sunrise; Isha follows a straight line and is at earliest
    40 minutes after Maghrib. Asr is two shadows in winter time and one in summer time.
  - Tromsø: around the midnight sun and polar night the printed day has Mecca's length around local noon, with gradual
    transitions.
  - The anchors per city were read from monthly pages. On the other days checked, Oslo, Bergen and Trondheim are within
    3 min and Tromsø within 8 min, worst in the transition weeks. Tromsø's "sunrise" is nominal while the sun does not
    set or rise. Oslo's 2027 pages, 12 days in six months, agree
    within 2 min except one Fajr (20 April, 4 min). The site's 2031 pages are empty, so later years are assumed alike.
  - Norway's grade does not change: a description of a table is not a stated method (D-038.2). The old API address in our
    rows now asks for a key (401). No key was taken from the site; the public pages were read instead.
  - **London**: the gaps before sunrise and after Maghrib are a yearly wave with 13 fitted numbers each (`seasonal_curve`).
    Fitted on 2026 only, it matches **every day of the printed 2027 table within 2 min**. The old rules were within
    5 min on 89% of days. If the timetable body changes its method, the curve becomes wrong: recheck each new year.
  - The same curve was tried and **rejected** for Dushanbe, Helsinki and Kazan: it misses unseen days by up to 14-60 min.
  - Cities by basis now: 528 `model`, 15 `stated`, 556 `country`, 438 `convention`.

- **D-141** (2026-12-20) **Five more countries rest on a local body's own printed times** (34 cities, `convention` to `country`).
  - **New Zealand** (FIANZ year table, 20 cities): 18/18 degrees in Auckland and Hamilton, but 16/15 in Wellington,
    Christchurch and Dunedin. Both within 1 min. Its Whangarei page shows winter times in December, so it was not used.
  - **Argentina** (Islamic Center, Buenos Aires): 17.7/18.1, Maghrib +5, within 1 min. Evidence is one month, November 2020.
  - **Hong Kong** (Islamic Community Fund): 18/18, Hanafi Asr, Maghrib +3, Dhuhr always 13:15. Two days read.
  - **Taiwan** (Taipei Grand Mosque): Fajr 18 degrees and Maghrib +4 are stated by the mosque. Its posted times move in 5-minute
    steps and are matched within 8 min on two days.
  - **Poland** (Muslim League, Warsaw): Ramadan 2026 only, within 3 min. **Summer is not covered**.
  - Assumed: the other cities of these countries follow the same body.
  - Looked for and not found: official timetables for Mexico, the Philippines, Burkina Faso (only on Facebook), Tanzania,
    Spain, Italy, Kenya, Zambia, Ghana, Gambia, Sierra Leone. Searches return calculator sites, which are not evidence.
  - Cities by basis now: 528 `model`, 15 `stated`, 590 `country`, 404 `convention`.

- **D-142** (2026-12-20) **Portugal, Venezuela, Kenya and Spain rest on a local mosque's printed times** (19 cities).
  - **Portugal** (Lisbon community, full year 2026): Fajr 17.9 degrees, Isha about 80 min after sunset. On 304 days not used
    for the fit the worst miss is 2 min. The table prints two Isha columns, "12º + 3 min" and "01:20"; we use the second,
    because the mosque's monthly table for December 2026 does. Choosing between them is the community's matter: provisional.
  - The same monthly table prints congregation times (Dhuhr 14:00, Asr 15:45, Isha 19:00 in December). They are iqama,
    not adhan, so they are not used.
  - **Venezuela** (Caracas mosque): states "Muslim World League" for the country; 30 printed days are within 1 min. The minutes
    it adds for Maracaibo, Valencia and Barquisimeto (+19, +5, +10) equal ours.
  - **Kenya** (Jamia Mosque Nairobi, Ramadan 2026): Fajr 18 degrees and Maghrib within 1 min in Nairobi and Mombasa. It prints
    no Asr or Isha; those are assumed (MWL).
  - **Spain** (Great Mosque of Granada): one day, every prayer within 1 min of 18/17. **Weak**: one mosque, one day.
  - These mosques are named in `data/defaults.json`; the country files do not list them yet, so no grade changes.
  - Cities by basis now: 528 `model`, 15 `stated`, 609 `country`, 385 `convention`.

- **D-143** (2026-12-20) **African countries without a source follow their measured neighbours, not a global list.**
  - D-138 gave all of them the Egyptian angles (19.5/17.5), because praytimes.org lists that method for "Africa". Our own
    tables disagree: Mali 18/17, Senegal 17.9, Kenya 18 and South Africa 18.1/17 against Nigeria and Mauritania 19.5.
  - Now 18/17 in West Africa west of Benin, East and Southern Africa (127 cities); 19.5/17.5 stays around Nigeria and next to
    Sudan. Fajr moves about 6 min later in those 127 cities.
  - This is still an inference from neighbours. These cities stay `convention`: no evidence of their own mosques.

- **D-144** (2026-12-20) **Kazan, Helsinki, Astrakhan, Kosovo and Sydney: rules measured from their own printed tables.**
  They describe what each body prints. They are not a view on which rule is right.
  - **Kazan** (DUM RT 2026): 18/15 degrees; from 6 May to 8 August Fajr is 2 h before sunrise and from 5 May to 7 August Isha
    is 1.5 h after sunset (the body's own words, see `timetable` in `adhan_rules.json`). Every day within 4 min; the old rule
    missed by 2.7 (Fajr) and 3.6 min (Isha) on average. One day differs on purpose: on 5 May the table prints Fajr 23:54, the
    evening before, where an app would fire on the wrong evening. We give 2 h before sunrise on that day.
  - **Helsinki** (Tatar congregation 2026): 18/17 degrees outside its summer window; inside, curves fitted on every second day;
    worst day 6 min (19 April, where the window opens), worst unseen day 4.7. Used only south of 60.8 N (Helsinki, Turku). Further north the curve would put Isha after
    midnight too close to Fajr, so Tampere, Lahti, Jyvaskyla and Oulu keep the older, rougher rule.
  - **Astrakhan** (DUM of Russia 2026): plain 18.3/17.3 degrees all year; used for its cities south of 48 N.
  - **Kosovo** (2026 calendar): Fajr 19 degrees - 1 min, Isha 16.5 degrees + 13 min; worst printed day 3 min. The "+13" is our
    description of the numbers; the body has not stated it.
  - **Sydney** (Darulfatwa): the method changed between 19 October 2024 and 18 March 2025 (Dhuhr from about 10 to 3 min after
    noon, Fajr later). Only the 7 days since then are used: 18.5/17.5 degrees. **Few days**; check again in 2027.
  - These summer windows use fixed dates from one year's table. Later years may shift by a day.

- **D-145** (2026-12-20) **Nine more cities follow their own official table: tables that were registered but never read.**
  - Checked by fitting on every sixth day and testing on the rest (Slovenia's Isha: every second day):

    | Place | Body | Days | Worst miss |
    |---|---|---|---|
    | Bangkok, Chiang Mai | Chularajmontri's office | 365 each | 1 min |
    | Sofia | Chief Mufti's office | 365 | 2 min |
    | Nicosia | Directorate of Religious Affairs (north) | 313 | 1 min |
    | Reykjavik | Icelandic Muslim Association | 365 | 1 min; Asr up to 11 min in December |
    | Luxembourg | Shoura | 358 | 4 min |
    | Ljubljana | Islamic Community; table of the Slovenian Muslim Community | 305 | about 3 min |
    | Port Louis | Jummah Masjid | 365 | 2 min (start), azaan as printed |
    | Zagreb | Islamic Community in Croatia | 3 months | Fajr 3 min, Isha 9 min |

  - **Port Louis prints the azaan itself**, apart from the start and the congregation: Dhuhr is called at 12:45 all year, up to
    45 min after its start; Asr, Isha and Fajr move in steps on fixed dates. The events use these azaan times.
    This is the first full-year proof that a South Asian style mosque calls well after the printed start.
  - **Iceland** states the rule for Isha in words: adhan 90 min after Maghrib, all year.
  - **Weak points.** Zagreb has no summer month, and its Isha changed between 2021 and 2026, so it stays `country`. Nicosia's
    table is the north's; on winter Fridays it prints Dhuhr 12:30, which the events do not follow. Luxembourg's table has five
    misprinted days (27-28 March, 18, 19 and 25 October), left out of the check. Bangkok's table is computed for Nong Khaem.
  - **Not used:** Denmark (wakf.com refuses automated requests, 403), New Caledonia (its table is on Mawaqit, D-135),
    vaktija.eu's API (needs a key that must be requested by email).
  - Cities by basis now: 536 `model`, 15 `stated`, 610 `country`, 376 `convention`. Grades are unchanged.

- **D-146** (2026-12-20) **Melbourne and Sydney follow their own main mosque body, not a national one.**
  - Both used Darulfatwa's rule. A city may now have its own entry (`city_sources` in `data/defaults.json`), which comes first.
  - **Melbourne:** the Islamic Council of Victoria's table fits plain 18/17 degrees within 1 min on all 365 days. The old rule
    missed by up to 5 min.
  - **Sydney:** Lakemba Mosque's 2026-27 calendar: Fajr 18.2 degrees, Isha 90 min after Maghrib; the old rule gave an Isha up to
    10 min different. Lakemba was chosen because it is described as the country's largest mosque
    ([Wikipedia](https://en.wikipedia.org/wiki/Lakemba_Mosque), a secondary source). **Provisional**: mosques that follow
    Darulfatwa differ, and Sydney's grade is unchanged.
  - Lakemba's printed **Asr** swings from 13 min early to 18 min late against the shadow rule, as if copied from another lunar year. We
    give the standard Asr. If the mosque really calls by that column, our Asr is wrong there this year.
  - Cities by basis now: 537 `model`, 15 `stated`, 609 `country`, 376 `convention`.

- **D-147** (2026-12-20) **South African Hanafi mosques: the event is the azaan, not the start of the time.**
  - salaahtimes.co.za offers a free, open API. 33 mosques enter their own azaan and congregation times there for the whole year.
    Medians (middle 80% in brackets), in minutes:

    | Prayer | Azaan | Spread |
    |---|---|---|
    | Dhuhr | fixed clock time: 13:00, in Johannesburg 12:45 | 12:30-13:05 |
    | Fajr | 55 before sunrise; May 64, June-July 76, August 62 | about 10 either way |
    | Asr | 20 after the Hanafi start | 5-45 after |
    | Isha | 10 after its start | 2-25 after |

  - Used for the cities that follow ZA.a3. Before, Fajr came up to about 30 min and Dhuhr up to about 55 min before the call.
    **Cape Town was wrong**: it had the northern Hanafi Asr. It now follows its own Muslim Judicial Council (18/17 degrees,
    standard Asr, checked on the 31 days of December 2026), whose Asr is about 75 min earlier. No azaan times were found there.
  - With Port Louis (D-145) this is the second proof of one habit in mosques of South Asian origin: Dhuhr by the clock.
  - **Delhi, provisional:** 20 mosque boards (jamaattime.com) print only the congregation: Dhuhr 13:15-14:00, median 13:30. We put
    the adhan 15 min earlier, at 13:15. That step is an inference. The other Indian, Pakistani and Bangladeshi
    cities keep the start of the time until evidence is found, although their Dhuhr is **probably 30-60 min early too**.
  - Cities by basis now: 538 `model`, 15 `stated`, 608 `country`, 376 `convention`.
  - Sunday (12:30) and Friday times are not modelled: the rules have no weekdays yet.

- **D-148** (2026-12-20) **In Ramadan the Fajr event is never later than dawn.** The rules for South Africa, Port Louis and Tatarstan
  moved Fajr to the mosque's later call all year. In Ramadan people stop eating at dawn, so these rules now give the start of the
  time then (Port Louis: the printed end of Sehri, 10 min before its Fajr start). A test checks this for every source.

- **D-149** (2026-12-20) **South Asia: Dhuhr by the clock; Friday and Sunday rules; two wrong Asr schools.**
  - **Pakistan** (32 cities). In 2015 the Ministry of Religious Affairs issued a calendar of azan times for Islamabad, agreed with clerics
    of four sects ([Business Recorder](https://www.brecorder.com/news/4296135), [Dawn](https://www.dawn.com/news/1399146)):

    | | Azan printed | Our start of the time |
    |---|---|---|
    | Dhuhr, 15 Oct to 14 Apr | 13:00 | 11:55-12:20 |
    | Dhuhr, 15 Apr to 14 Oct | 13:15 | about 12:10 |
    | Friday | 12:45 | |
    | Fajr on 15 Apr / 15 Oct | 4:10 / 4:49 | 4:11 / 4:49 |
    | Asr on the same days | 4:49 / 3:57 | 4:47 / 3:55 |
    | Isha on the same days | 8:15 / 7:21 | 8:06 / 6:57 |

    We take its Dhuhr and Friday times, and Isha 15 min after its start (between 9 and 24). Fajr and Asr need no change: a good check
    of our Pakistani method. How far it is obeyed is disputed: the minister counted 606 of 615 mosques in 2018, Dawn found imams keeping
    their own times in 2015. Its **Maghrib**, 5 min after sunset, is not used: it was a compromise, and people wait for it to break the fast.
    Other cities follow by analogy; one large Karachi mosque prays Dhuhr at 13:15, which fits an azan at 13:00.
  - **India** (except Kerala and Mangaluru) **and Bangladesh: low confidence.** Dhuhr 13:15 as in Delhi, 13:00 east of 84 E and in
    Bangladesh. No mosque table was found there. The choice weighs two errors: the old value was probably 45-60 min early, this one
    is probably within 15-20. To undo it, delete `IN.a2` or `BD.a1` from `data/adhan_rules.json`.
  - Not used: masjidbd.vercel.app shows the same times on pages that no mosque has claimed (defaults).
  - **Weekdays** now exist in the rules: South Africa Friday 12:25 and Sunday 12:30 (medians of 33 mosques), Pakistan Friday.
  - **A fixed Dhuhr never comes before the start of the time** (in western India the sun peaks as late as 13:04).
  - **Audit after Cape Town.** Of the cities that borrow another place's rule, five have a body of their own (Jerusalem twice, Houston,
    Srinagar, Xining); none has a readable table (Houston's PDF: 403). Two communities had the wrong Asr, by about 45-60 min:
    - **Mangaluru**: the Bearys are Shafi'i ([source](https://www.muslimsocieties.org/?p=1421)), so it now has the standard Asr.
    - **Myanmar**: most Muslims are Hanafi ([Crouch](https://melissacrouch.com/2014/11/04/myanmars-muslim-mosaic-and-the-politics-of-belonging/)), so its six
      cities move to the Karachi convention.
    - Open, same doubt, no source yet: Fiji, Guyana, Suriname, Trinidad, Zambia, Zimbabwe; Colachel; other Shafi'i coasts of India.
  - Cities by basis: 538 `model`, 15 `stated`, 608 `country`, 376 `convention`.

- **D-150** (2026-12-20) **Paris follows the Grand Mosque; Panama City has the Hanafi Asr.**
  - **Paris** had the 12 degree rule of Musulmans de France. The Grand Mosque prints its own monthly table "Paris et ses banlieues"
    ([page](https://www.grandemosqueedeparis.fr/horaire-des-prieres-paris)), read by eye from the images. Rule found: Fajr by the Moonsighting
    Committee's seasonal formula, Isha 90 min after sunset (87 after the printed Maghrib), Dhuhr +5, Maghrib +3 min.

    | 20 Dec 2026 | Printed | Before | Now |
    |---|---|---|---|
    | Fajr | 7:00 | 7:23 | 7:00 |
    | Isha | 18:26 | 18:13 | 18:26 |

    Ten days checked in November and December: every time within 1 minute. The gaps noted earlier for 1 May and the June solstice
    (Fajr 102 and 117 min before sunrise) agree too. Press and apps say the mosque uses 18 degrees; its own table does not.
  - **Provisional.** Paris is divided: other mosques use 12 or 15 degrees, and no count exists. We take the city's oldest mosque, which prints a
    table for the whole area (as in Sydney, D-146). The grade stays. The other five French cities keep 12 degrees: no local table was found.
  - **Panama City**: the Jama Mosque [prints](https://islamenpanama.com/mezquita-jama/) its times of the day. All six fit 18/17 degrees with the
    **Hanafi** Asr within a minute. Our Asr was 51 min early. One day only, so it rests on the fit of six times.
  - Not readable: Bahrain's Supreme Council (403), prayertimesnigeria.com (no answer), UMF (no table on the page).
    Ukraine's cities already follow the Mufti's 2026 calendars; the second body, Umma, uses 15 degrees.
  - Cities by basis: 540 `model`, 15 `stated`, 607 `country`, 375 `convention`.

- **D-151** (2026-12-20) **Botswana, Lesotho, Mozambique and Zimbabwe leave the regional convention.** salaahtimes.co.za names the publisher
  of their times: the Botswana Muslim Association, and the Jamiatul Ulama KZN for the other three. 15 days over 2026 in each capital fit
  18/18 degrees (Botswana's Isha 17) with Dhuhr 5 and Maghrib 3 min later, within about a minute. Each country's cities use it.
  - Its times for Zambia, Malawi, Tanzania, Angola and others name no publisher, so they are not used.
  - **Asr is open.** The site prints both the standard and the Hanafi time. We keep the standard one: no source says which mosques follow
    which school. In Malawi most Muslims are Shafi'i, those of Asian descent Hanafi (Wikipedia). If the Hanafi time is the right one, our Asr is
    50-75 min early there.
  - Searched without result: Mexico, Trinidad, Guyana, Suriname, Fiji, Italy (Rome), Tanzania (BAKWATA), South Korea. Only calculators.
  - Cities by basis: 540 `model`, 15 `stated`, 613 `country`, 369 `convention`.

- **D-152** (2026-12-20) **Ten-year check, and where the clock rule for Dhuhr stops.**
  - All listed cities were computed every 61 days from December 2026 to December 2036, some days also as Ramadan: 122,960 city-days. **No time is
    missing and nothing fails.** Oddities are known ones: Bosnia's dawn adhan 35 min before sunrise (its stated habit), Iran's Isha 44 min
    after Maghrib (its own rule), and Arctic Russia. In Salekhard, Dhuhr and Asr fall in the same minute around 22 December.
  - **Kazakhstan** keeps Dhuhr at the start of the time: its muftiate said in 2018 that even the Friday prayer is called when Dhuhr begins
    ([azan.kz](https://azan.kz/kz/ahbar/read/zhuma-namazyi-besin-namazyinyin-uaqyityi-kiruimen-oqyilatyin-boladyi-11272)). So the habit
    of South Asia is not carried over to other Hanafi countries. For China, Uzbekistan, Kyrgyzstan and Afghanistan nothing was found.
  - **North Macedonia** keeps the standard Asr: the Islamic Community's page ([bfi.mk](https://bfi.mk/)) prints Asr 15:03 and Maghrib 18:02.
    A Hanafi Asr would be about an hour closer. The page has no date, so its other times are not used.
  - Jerusalem: the Waqf's site answers 403 and no other table of its own was found. It keeps the Palestinian rule.
  - The 147 countries without local evidence are being searched by the local Qwen model, one question each: a page where a named mosque or
    body prints its own times. Only pages that we open and check ourselves will be used.

- **D-153** (2026-12-20) **Côte d'Ivoire from the imams' council's own calendar.**
  - The first 44 countries of the search of D-152 gave one usable page: [CODISS](https://codiss.org/horaires-prieres?city_id=1&calendar_id=1)
    publishes the calendar of the Académie Nationale des Oulémas. Abidjan, Muharram 1446, prints seven dated days (7 to 13 July 2024).
  - They fit Fajr 18 and Isha 17 degrees, standard Asr, sunrise 1 min earlier, Maghrib 1 min later, all within a minute. The convention was
    already the same but for that minute, so this confirms it. One week of one month: the rest of the year is inferred.
  - The same page gives the wait between adhan and prayer (iqama): Fajr 20 min, Dhuhr 25, Asr 20, Maghrib 10, Isha 20. The printed times
    are therefore the adhan's.
  - It is used for all three Ivorian cities. The council prints nothing yet for Bouaké and Yamoussoukro, and its 1447 table is empty.
  - Cities by basis: 540 `model`, 15 `stated`, 616 `country`, 366 `convention`.

- **D-154** (2026-12-21) **Lithuania and Martinique; what the rest of the search gave.**
  - The search of D-152 covered all 148 countries. Pages we checked ourselves are used. The rest are only leads.
  - **Vilnius:** the [muftiate](https://muftiate.lt/malda/vilnius/) (Council of Lithuanian Muslim Religious Communities, LT.a2) publishes
    all of 2026 for Vilnius, Kaunas and Klaipėda, marked "Šaltinis: Diyanet". The Diyanet model fitted to Germany's Diyanet calendar
    (formula "eurotakvim", D-134) matches all 1,095 days: mean error under a minute, worst 8 min for Fajr and Isha from April to June.
    Nothing was fitted to the Lithuanian table itself. Turkey's mosques call the dawn adhan before the printed time; nothing says
    Lithuania does the same, so the printed times are kept.
  - **Fort-de-France:** the [Centre Culturel Islamique de la Martinique](https://ccim.mq/?page_id=85) says it prays at the exact time by
    the Muslim World League's method, with the iqama 0 to 20 min later. That is the rule the city already had; now it has a source.
  - **Not used:**
    - Riga: its centre names its methods (12 degrees in summer, 15 in winter). At 57 N a 12-degree dawn does not happen in June, and the
      page does not say what is done then.
    - Guernsey: Umm al-Qura is named, but it has the same problem in summer.
    - Tallinn: only a 2018 Ramadan table.
    - Saint Thomas (US Virgin Islands): says Isha is prayed at 20:30, but no adhan times.
    - Cayenne, Nouméa and San José: no times, or the page did not open.
  - Cities by basis: 541 `model`, 15 `stated`, 617 `country`, 364 `convention`.

- **D-155** (2026-12-21) **Toulouse from its mosque's calendar. Still no mosque timetable for India or Bangladesh.**
  - Qwen searched named mosques' adhan and jamaat pages in 15 Indian cities, 5 Bangladeshi cities, 6 French cities and Jerusalem. It found
    pages only in Toulouse and Strasbourg. Strasbourg is not in the list.
  - **Toulouse:** the [Mosquée du Mirail](https://www.mosquee-mirail-toulouse.fr/horaires-de-prieres-toulouse-et-environs/) prints adhan
    times with the prayer 10 min later, and a [2026 calendar](https://www.mosquee-mirail-toulouse.fr/wp-content/uploads/calendrier-2026.pdf).
    - Only 10 full rows can be read from the PDF, about one per month. Their dates are found by matching sunrise and Dhuhr, so each may be a
      day off.
    - They fit Fajr and Isha at 15 degrees, Maghrib 4 min after sunset, Dhuhr and sunrise 1 min later, standard Asr. Error is within 2 min,
      and up to 5 min in June. The UOIF's 12 degrees, used until now, was about 16 min off for both.
    - The mosque prays Isha at 20:00 in winter. The adhan time is kept.
  - It applies to Toulouse only. Lyon, Marseille, Lille and Bordeaux keep the UOIF rule.
  - India and Bangladesh: no new evidence, so Dhuhr by the clock stays low confidence (D-149).
  - Cities by basis: 542 `model`, 15 `stated`, 616 `country`, 364 `convention`.

- **D-156** (2026-12-21) **Copenhagen and Cayenne from published tables.**
  - A second Qwen search asked for Ramadan timetables of named bodies, which are published more often than daily tables.
  - **Copenhagen:** [Dansk Islamisk Trossamfund](https://ditsamfund.dk/wp-content/uploads/2024/03/Koebenhavn_imsakiye_2024.pdf) (DK.a1)
    prints a Ramadan 2024 calendar "Kopenhag ve çevresi". It has 30 days, 11 March to 9 April, and is in Turkish and Danish. The Diyanet
    model fitted to Germany's calendar matches every time within a minute, with nothing refitted. The model and its high-latitude rule
    are the same as for Vilnius (D-154).
  - **Cayenne:** [A2CMGF](https://a2cmgf.com/horaires-priere?ville=cayenne&mois=12&annee=2026) (the association of the Assalam mosque)
    publishes monthly tables. All 365 days of 2026 are within a minute of Fajr and Isha at 15 degrees with the standard Asr.
  - Riga's 2024 Ramadan table was found too. Like its 2021 one (D-154), it is not used.
  - Cities by basis: 543 `model`, 15 `stated`, 617 `country`, 362 `convention`.

- **D-157** (2026-12-21) **Skopje from the Islamic Community's own page and its archived copies. A mislabelled city.**
  - [bfi.mk](https://bfi.mk/) shows "Kohët e namazit (Shkup)" with a countdown to the next prayer, so the times are the day's own. The undated
    times seen on 20 December (D-152) were a cached copy and are not used.
  - Eight dated days were collected: today's, and seven copies in the Internet Archive from 2024 to 2026. The September 2024 copy does not
    fit its own date (about 4 min) and is left out. The seven others fit within a minute:
    - Sabah at a sun angle of 10 degrees, which is 50 to 55 min before sunrise in autumn and winter;
    - Dhuhr 6 min and Maghrib 8 min after the astronomical times, standard Asr, Isha at 14.6 degrees, minutes rounded up.
  - Sabah is the dawn adhan of the Balkan habit, as in Bosnia (35 min, D-146) and Kosovo (45 min).
  - The copies cover only September to January. Summer is extrapolated: at 10 degrees Sabah falls 63 min before sunrise in June, against
    53 min for a fixed gap. Medium confidence.
  - "Cape Town, India" (`IN/cape-town`) is Cuttack, Odisha. This was already corrected in D-023: `city_corrections.json` renames it in
    the release and keeps the id, since ids are stable keys. Nothing to change.
  - Cities by basis: 543 `model`, 15 `stated`, 618 `country`, 361 `convention`.

- **D-158** (2026-12-21) **Bangladesh: the Islamic Foundation's own adhan times for Dhaka replace the guess of D-149.**
  - Asian TV reprints the Islamic Foundation's Dhaka schedule each day: the start, the adhan and the jamaat of each prayer
    ([20 December](https://www.asiantvonline.com/news/religion/77918/0334-20261220)). 37 days from 7 November to 20 December 2026 were read.
    The series begins in late October, so no summer or Ramadan day is known.
  - Our start times agree with the Foundation's within a minute. The adhan is:
    - Dhuhr at **12:45** every day, not 13:00 as guessed by analogy with Pakistan. Six days print 12:15 (27 November to 2 December),
      which looks like a copying slip;
    - Isha at 19:00 every day, 23 to 28 min after its start. Start plus 26 is used, so that summer, when Isha starts after 19:00, stays
      sensible;
    - Fajr 2 to 8 min after its start (6 used), Asr 6 to 18 min (8 used), Maghrib 1 to 2 min (1 used).
  - With these rules every printed adhan is within 3 min, except Asr when the Foundation rounds to the next quarter hour (up to 12 min)
    and one Isha at 19:15.
  - In Ramadan the dawn adhan stays at the start (D-148).
  - The same rule is used for all 17 Bangladeshi cities. It is medium confidence for Dhaka in winter and low elsewhere.
  - India keeps D-149 (low confidence). The same channel's search turned up no Indian equivalent.

- **D-159** (2026-12-21) **Searches with no usable result; nothing changed.**
  - **Pakistan:** the joint Islamabad-Rawalpindi adhan calendar was announced for 1 January 2026
    ([ProPakistani](https://propakistani.pk/2025/11/25/unified-azan-and-prayer-timings-approved-for-twin-cities/)), but no issued
    calendar was found in English or Urdu. D-149 (the 2015 calendar) stays.
  - **Bangladesh, summer and Ramadan:** news sites print only the start times outside the Asian TV series (October 2026 on), and
    Bangladesh Pratidin answers with a bot check, which we do not pass. The D-158 rule stays untested outside winter.
  - **Djibouti, Somalia, the Philippines (Bangsamoro Darul Ifta), Birmingham and Bradford:** only calculator sites; no body or
    mosque prints its adhan times. These cities keep their present basis.

- **D-160** (2026-12-21) **The owner allowed the large downloads and a browser's agent string.**
  - Downloaded and kept outside git (`methods/data/runs/claude/scratch/new/dl/`): Brunei's Taqwim 2026 (19.7 MB),
    Mauritania's 2023 (14.3 MB, text) and 2022 (47.5 MB, scanned images) imsakiyas from the Internet Archive, and Dar
    al-Ifta's riznama 2023 (11.8 MB) and 2026 (26.4 MB).
  - The manual downloads from mora.gov.bn and darifta.ps also sent a browser's agent string, though neither site had
    refused ours in this round; the approval was given about Bahrain. The riznama 2026 was not on the list the owner approved (2023 was).
  - **Bahrain:** islam.gov.bh refuses our agent and curl's. The owner allowed a browser's agent string this time, so
    `BROWSER_UA_URLS` in `methods.py` names that one URL (exact URL, not the domain; TLS checks unchanged, no bot check
    passed). The Supreme Council's calendar is now cached, its rows count, and its source moves from C to B (Fajr 18,
    Isha 91 min after Maghrib, within 1 min over 13 months). The city already used these values (D-060).
  - **Brunei:** the printed Taqwim equals the ministry's online table in 2,181 of the 2,190 cells compared (its rows
    come out of the PDF with the second half of each month first; they were matched by best fit per month). It
    settles owner question 35: the online Zohor 12.06 on 14 December is 12.16 in print, and the Syuruk 6.14 on
    11 August is 6.17. Both cells are now kept as `<field>_printed`, not compared. The 6 cells that were not clock times are
    confirmed as misprints too. The fit becomes Fajr 20.0, Isha 18.0, standard Asr, Dhuhr +1, worst 1 min, instead of a
    Dhuhr offset of -4 that the 12.06 alone had forced (mean Dhuhr error was 4.5 min all year). Both cities C -> B.
  - **Mauritania 2023:** the text rows are clean and dated, but the wilaya names are images, so the places are not
    printed in text (D-045). Not used yet; reading the 13 headers would add a second Ramadan to a model already within 1 min.
  - **Mawaqit (D-135):** at the owner's request its help center was read (help.mawaqit.net, whose robots.txt allows it; mawaqit.net itself was not fetched).
    It says the API is private and to write to support@mawaqit.net. No data licence is published. A permission
    request is drafted in the owner's mailbox for the owner to send.

- **D-161** (2026-12-21) **Jerusalem follows the al-Aqsa perpetual timing.**
  - Dar al-Ifta's riznama 2026 prints "توقيت الصلاة الدهري «الشتوي» حسب توقيت المسجد الأقصى المبارك" for every day.
    Its 3,074 numbers equal those of the 2012 table (D-106) except page labels, so the perpetual table is still in
    force. Dar al-Ifta's 2024 notice approves it (D-106).
  - The PDF text runs column by column. Each half-month block prints the minutes of the six prayers in order; the hour
    digits are scattered, so each hour is the one nearest the sun's time (all 365 days within 25 min; minutes checked
    to change by at most 2 a day). Script: `scratch/new/ps/parse.py`.
  - The fit at al-Aqsa on the printed clock (UTC+2): Fajr 18.1, Isha 18.0, standard Asr, sunrise -3, Maghrib +6
    (sunset + 6), worst 2 min. Local summer time adds the hour, as the table's "winter" title says.
  - Registered as a city source for PS/jerusalem, PS/al-quds-east-jerusalem and IL/jerusalem, whose Muslims hear
    al-Aqsa's adhan. Before: the Awqaf model (19.4/17.4). Against it Fajr is
    now 6 to 9 min later, Maghrib and Isha 3 to 4 min later and sunrise 3 min earlier (checked on four dates of 2026); IL/jerusalem had the regional convention.
  - The table prints no other city and no correction for one, so the other Palestinian cities keep the Awqaf model.
  - Owner question 60 (whether such rows count as Dar al-Ifta's own table) stays open: the grade is unchanged and
    only the event method uses the fit.
  - Cities by basis now: 546 `model`, 15 `stated`, 616 `country`, 360 `convention`.

- **D-162** (2026-12-22) **Release 0.4.0 is published.** The owner approved it on 2026-12-22.
  - 360 cities still use a regional convention with no local evidence; the release notes say so.
  - It still cites Mawaqit pages read on 2026-11-29, before D-135: links and review notes only, no timetables.

- **D-163** (2026-12-22) **No blanks: every city gets a dawn angle, a night rule and an Asr school.**
  - The owner's rule: a city without a source follows the known cities of its country; a country without any source gets
    a reasonable standard for its location; the same for each single value. All of this is provisional and reversible.
  - **Test.** Each of 78 countries with evidence (below 48 degrees) was hidden and predicted, on 12 days of 2027. Mean error in minutes:
    18/17 everywhere: Fajr 4.3, Isha 5.6, Asr 11.7; 19.5/17.5: 9.2, 5.8, 11.7; the nearest country: 7.4, 5.9, 6.7;
    the three nearest within 3,000 km, weighted by grade: 4.9, 5.3, 3.8. With 18/17, 8 countries miss Fajr by more than
    10 min and 16 miss Isha. So copying neighbours helps for Asr, not for the angles, except where a region agrees.
    Repeated after D-171, against the full method of 83 countries: 18/17 misses Fajr by 4.0 and Isha by 5.4 min on average, by more
    than 10 min in 10 and 16 countries. On angles alone it still beats 19.5/17.5 and the nearest country, so it stays.
  - **Southeast Asia** (Philippines, Viet Nam, Cambodia, Laos, Timor-Leste; 22 cities): 19.8/18.1, the median of Thailand,
    Malaysia, Singapore, Indonesia and Brunei. Same test inside the region: Fajr 2.7 instead of 6.0 min, Isha 0.8 instead
    of 5.0. Malaysia alone uses 18 at dawn, so Fajr may be about 8 min early if a place follows Malaysia.
  - **Mongolia and North Korea:** Hanafi Asr, as all four measured East Asian neighbours. **Eritrea and South Sudan:** 18/17
    instead of 19.5/17.5; Nigeria is not their nearest measured country, and the test favours 18/17.
  - **South Korea** (10 cities) is no longer unknown: the Korea Muslim Federation states the Muslim World League method
    "without arbitrary corrections". The quote was already on file. The angles 18/17 are the League's usual ones, not in the quote.
  - **Tel Aviv** follows Jerusalem's angles without its horizon minutes (basis `country`).
  - **Named models** (`like` in `defaults.json`, basis stays `convention`): United States territories follow the United States (15/15);
    Jersey, Guernsey and the Isle of Man follow Great Britain; Tokelau, the Cook Islands and Niue follow New Zealand; Macau
    follows Hong Kong; the Maldives follow Sri Lanka; Armenia follows Iran, because its only active mosque is recorded as
    Iranian-run (secondary source).
  - Tried and rejected: Copenhagen's method for the Faroe Islands and Greenland. It puts Maghrib before the real sunset
    in June (Torshavn 22:59 against 23:22). They keep 18/17; a test now forbids this for every assumed method.
  - **Asr** was blank in 61 cities outside conventions and was computed as standard. It now says so. For the US, Canada and France another
    source of the country uses standard Asr. In Britain the sources print both times, and many mosques are Hanafi, so this
    is the weakest of them. South Korea's is an assumption too.
  - Every method has an `assumed` list (`fajr`, `isha`, `asr_school`, `high_latitude`) of values no source states.
    `high_latitude` marks cities from 48 degrees where the angle-based rule is only our default.
  - Grades are unchanged: an assumption is not evidence. Script: `methods/loo_defaults.py`.
  - Cities by basis now: 546 `model`, 15 `stated`, 627 `country`, 349 `convention`.
- **D-164** (2026-12-22) **Search round for local timetables, part 1.** Searchers looked for tables in places that rest on an estimate;
  every table used below was recomputed. All provisional.
  - **Georgia** (was 18/17 without minutes): three regional Ramadan 2019 calendars of the Administration of Muslims of All Georgia are
    Diyanet's method. Batumi and Akhaltsikhe fit within 1 min, the first column (imsak) within 3. Kvemo Kartli, the region next
    to Tbilisi, is mostly Adjara's table minus 10 min, so it is up to 5 min off. The calendars are old and no calendar for Tbilisi was found.
  - **Burkina Faso** (was 18/17): the federation FAIB prints only imsak and iftar. Over 330 printed days (6 years of Ouagadougou, 5 other
    towns of our list) imsak fits 16.5 degrees: median 0, mean error 3 min, extremes about 10, because the tables move in blocks of days
    and differ between years. Maghrib is sunset + 2 in the median. FAIB prints that the dawn prayer is 15 min after imsak. So the event
    is the end of eating in Ramadan (nobody should eat past it) and 15 min later otherwise. When the adhan is called within these
    15 min is not printed. Isha and Asr are assumed.
  - **Trinidad and Tobago** (was 18/17, standard Asr): the Darul Uloom's table for 2026 is 18/18, noon + 5, sunset + 3; 28 days fit
    within 1 min. Its congregation prays Asr at the second shadow length, 50 to 75 min later than before. It is one Hanafi
    institute; tables of the other bodies were unreachable.
  - **Maldives** (was Sri Lanka's method): 19/19, noon + 4, sunset + 2, from a copy of a local app's table. The basis stays `convention`:
    the link to the ministry is unconfirmed and its site refuses automated reading.
  - **Mexico** unchanged: a mosque site in Guadalajara states 18/17 with standard Asr, a small centre in Mexico City uses 15/15.
  - Not used: salaahtimes.co.za (publisher unnamed, looks like calculator output), single times from news items, tables made abroad.
  - `sources` entries in `defaults.json` may name `assumed` values.
  - **Hyderabad:** Safa Baitul Maal's perpetual chart, printed for mosques and homes, puts Fajr 11 min after dawn and Maghrib 5 min after
    sunset. The city now follows it (dawn + 13 of our dawn, which is 2 min earlier than theirs; Maghrib + 5): 24 days within 1 min for
    both. In Ramadan Fajr stays at dawn. Dhuhr stays 13:15 as in the rest of India; the chart prints only the start of its time.
    Tables of Melvisharam, Azamgarh and Srinagar agree with India's method: medians within 4 min, single days up to 5.
  - **China** unchanged (15/15). Forum tables for Linxia and Lanzhou state 18/17, but name no compiler, and a posted list of the Fajr prayer
    in Xining is 11 to 29 min later than 15 degrees, not earlier.
  - **Nigeria** is open: a newspaper's list for 30 towns (one day, no compiler named) has Fajr 69 min before sunrise nearly everywhere, about 18 degrees
    where its sunrise is right, against 19.5 at the Abuja National Mosque.
- **D-165** (2026-12-22) **Search round, part 2: Europe, and summer rules nobody had checked.** All provisional.
  - **Czech Republic** (was 18/17): islamweb.cz prints one table for the country, agreed by its Muslim organisations in 2004, and since the talks of 2013-2014
    with the Union of Islamic Organisations of France's 12 degrees for Fajr and Isha all year. Prague and Brno, 12 days each in March, June, September and
    December, fit within 2 min. In June the plain 12-degree angle holds, without a cap. Slovakia's own foundation was already measured at 12.
  - **French cities on the same 12 degrees** (`FR.a2`): the cap was our default, not theirs. It is replaced by the plain angle, as in the Czech table that copies
    the method. It changes only Lille in June (Fajr 25 min earlier, Isha 25 min later). No French summer table was seen.
  - **Greece** (was 18/17 without minutes): the Turkish muftis' calendars of Xanthi and Komotini (2022, 2025, 2026) are Diyanet's method within 2 min.
    Athens and Thessaloniki follow them because no table of their own was found; most Muslims in Athens are not from Thrace, so this is weak.
  - **Serbia** (was an estimate of the same 18/17): the Rijaset's Ramadan 2026 table for Belgrade confirms it within 2 min. Its 2025 table had Fajr 9 min earlier.
  - **Liechtenstein and Switzerland:** the community in Vaduz prints Diyanet's European formula (one day, all six prayers). The Swiss federation's seven
    printed days in Bern fit it within 1 min too, so `CH.a1` takes the formula (D-133) for summer instead of our untested cap: in June Fajr is
    about 27 min later and Isha about 23 min earlier. No Swiss summer table of the federation was seen; `CH.a2`, Diyanet's own year, has it.
  - Still on our default cap in summer, without a summer table: Hungary, Ukraine, Poland, Moldova, parts of Canada, northern Italy and a few others
    (`assumed` names `high_latitude` from 48 degrees).
  - **Ethiopia:** a Muslim TV station's table for a year equals our estimate within 1 min; no place or method is printed, so the basis stays `convention`.
    **Tanzania:** only the Shia Khoja community's table was found; not used for the country.
- **D-166** (2026-12-22) **Search round, part 3: Canada, Japan, Senegal; a mosque's own table outranks a council's statement in its city.** All provisional.
  - `city_sources` now also comes before values a national body states without a table. The goal is the local mosque's time, and the Fiqh Council's 13 degrees for
    Canada was not what either Canadian mosque with a year table prints.
  - **Montreal:** the Islamic Centre of Quebec's 2026 calendar (scanned; read for 8 months): Fajr 18 all year, Isha 18 on winter time, 15 on summer time. 21 days within 3 min.
    Fajr is 27 to 59 min earlier than before. One mosque; another in the city may differ.
  - **Winnipeg:** the Manitoba Islamic Association's table for all of 2026: 15/15, Fajr at most 0.235 of the night, Isha never after 23:00. Of 365 days, 2 are more than 4 min off
    (5 min, Fajr).
  - **Japan:** Nagoya's year table and Sapporo's Ramadan table confirm Tokyo Camii's angles within 2 min, but not its Hanafi Asr. Japanese cities other than Tokyo now
    use standard Asr (39 to 75 min earlier in Nagoya).
  - **Senegal:** weekly cards in the press print Tisbar at 14:15 and Takussan at 16:45 or 17:00 all year, for the whole country; Dhuhr was up to 80 min too early.
    Maghrib is sunset + 7, Isha 60 min after it. The cards do not name their maker.
  - **Confirmed, no change:** Mauritania (the ministry's Ramadan 2026 imsak for 7 of our cities: imsak + 5 is our Fajr within 1 min), Baghdad (two mosque
    calendars, within 1 min), New Zealand (Hamilton, 1 min; its summer Isha is 15 min earlier than ours), Dallas and Boston (15/15, within 1 min).
  - **Not used:** Yemen 2022 (unnamed maker, Umm al-Qura's values), New York's Islamic Cultural Center (its sunrise is 8 to 10 min off for the city), Chicago's
    Islamic Foundation (18/15 with Hanafi Asr against 15/15 already measured; the city is divided).
  - **Clocks:** British Columbia, Alberta and Manitoba kept summer time in winter 2026. The tables of Edmonton and Winnipeg show it. Anything that uses this
    dataset needs time-zone data of late 2026 (tzdata 2026.5 has it); older data is 1 hour wrong there in winter.
- **D-167** (2026-12-22) **Nigeria, its neighbours and Côte d'Ivoire.** All provisional.
  - **Nigeria** outside Abuja: 18/17 instead of 19.5/17.5. Only Abuja's National Mosque prints a table that fits 19.5, and that is one mosque. Three weaker sources agree on 18: a list for 30 towns in the
    Daily Trust (one day, no compiler named), the 2022 homepage of the Supreme Council for Islamic Affairs, and prayertimesnigeria.com. Fajr moves about 6 min later.
  - **Niger, Benin, Chad, Cameroon, Central African Republic, Gabon, Congo, Equatorial Guinea, São Tomé** stood on Nigeria's 19.5 and follow it to 18/17. Still estimates: a search of
    scanned newspapers and radio found no timetable for them.
  - **Côte d'Ivoire:** Dhuhr 13:00 and Asr 16:00, the clock times the weekly Islam Info printed for 15 years; the start times stay CODISS's.
- **D-168** (2026-12-22) **Ukraine, summer nights.** Provisional.
  - The Mufti's (DUMU) Kyiv calendar for 2026 has Fajr exactly 100 min before its sunrise on all 365 days; Isha is 90 min after Maghrib, rising to 100 from late May to early September.
    We had fitted 17.9 degrees on two March days, up to 43 min too early in summer. The new rule: all of Kyiv's year within 3 min, except Isha on the changeover days (up to 7).
    Lviv's own calendar: within 9 min (its winter sunrise is earlier than ours). The calendars of Odesa, Kharkiv and Dnipro exist but the site now shows a bot check, so they were not read.
  - The second body, Umma, prints about 15 degrees without a limit. The cities stay with DUMU, as before.
  - **Hungary** unchanged: the only monthly tables found are from 2008-2009 and their publisher calls them its older calculation. **Crimea** (Simferopol) is not in our list.
  - Nothing printed was found for the summers of northern Italy, Moldova, Mongolia, Harbin, Urumqi, Punta Arenas, Ushuaia, or US cities at 45 degrees and north of it.
- **D-169** (2026-12-22) **Canada's large cities follow their own mosques.** All provisional. None of the timetables found uses the 13/13 the Fiqh Council of North America suggests, which these cities had.
  - **Toronto:** Islamic Foundation's yearly sheet, 15/13.5 with Hanafi Asr, 35 days within 1 min (its 1 March is printed in summer time and is left out). Two other mosques print Hanafi Asr.
  - **Ottawa:** Jami Omar, 15/15 standard, 24 days within 2 min, midsummer included.
  - **Edmonton:** MAC Rahma, 18/17 standard with its own summer rules, 365 days within 4 min. The Al Rashid Mosque agrees except for Isha in April and from August to mid-September, where it is
    14 to 70 min earlier (its pages for those months are from 2020 to 2025).
  - **Calgary** is divided: two bodies use 90 min for both Fajr and Isha with standard Asr (chosen: a full year of 2026, within 2 min except 13 days of Isha in March), the
    Islamic Centre in the south west 15/15 with Hanafi Asr (2025).
  - **Vancouver:** the BC Muslim Association's Vancouver Branch, 18/15 with Hanafi Asr, 11 days within 3 min and one Isha 6. The data behind its page is from 2022; the Richmond branch prints 18/17
    and standard Asr for December 2026.
  - **Montreal** is divided too: the MAC Centre Laurentien uses 15/15 all year. The Islamic Centre of Quebec stays (D-166), so Fajr is 18 to 40 min earlier than at the other mosque.
  - **Senegal:** 99 weekly cards of 2024 to 2026 fix the change between Takussan 16:45 and 17:00 to 20 October and 20 February; the other times fit within 6 min, except one evident misprint.
  - **Japan:** nothing new; Yokohama's prayer times allow either Asr school.
- **D-170** (2026-12-22) **Russia: eight cities follow their regional muftiate.** All provisional. They had the Central Spiritual Administration's 18/17 with Hanafi Asr, but each regional body prints its own rule:
  - **Moscow** (DUM RF, 2026): 18/15, both at most 0.30 of the night, standard Asr. 77 days in 11 months within 4 min. Asr is 27 to 77 min earlier than we had.
  - **Samara** (2026): 18/15 Hanafi; from 14 May to 28 July Fajr 120 min before sunrise, Isha 90 after Maghrib. The jump at both ends is in the table. 365 days within 5 min.
  - **Rostov** (perpetual): 100 min on both sides all year, 365 days within 4 min. **Krasnoyarsk** (2025, May 2026): 110 and 90 min, Dhuhr 13:10, Asr a sixth of the day before sunset; within 4 min.
  - **Nizhny Novgorod** (2026): 85 to 111 min on both sides, no angle fits, so it is stored as a yearly wave; Dhuhr 12:30. Within 9 min; one misprinted Dhuhr on 28 February.
  - **Saint Petersburg** (each month from another year, 2019 to 2026): Fajr about 2 h before sunrise, Isha 2 h after Maghrib and 90 min in summer, Dhuhr 13:20 all year. Within 8 min but for a few days
    (14 at most) and one evident slip.
  - **Saratov** (months of 2019 to 2026): Fajr 15 and at most 0.256 of the night, Isha 100 min after Maghrib, Hanafi. The 2022 Ramadan month prints Isha up to 21 min later.
  - **Krasnodar**: the regional body's booklet of 2014, computed for Maykop, with the 4 to 5 min it prints for Krasnodar. Within 8 min. The oldest of these sources.
  - Asr in St Petersburg, Nizhny Novgorod, Rostov, Krasnoyarsk and Krasnodar follows no school's shadow rule; it is stored as minutes after the computed time per part of the month.
  - The other Russian cities keep the Central Spiritual Administration's method: no table of their muftiates was found. Vladikavkaz is not in our list.
- **D-171** (2026-12-22) **Great Britain: nine cities follow their own mosques.** All provisional. Most of them had 18/15 from a national statement; none of eleven mosques with a year table prints it.
  London keeps its unified timetable. One mosque stands for a city, and other mosques there may differ.
  - **Bristol** (Greenbank, 2027, 365 days within 2 min): 15/15, Isha at most a seventh of the night, as printed on it; Hanafi. **Leicester** (Islamic Centre, 2026, 365 days within 8 min): 14.5, much the same summer
    Isha; Hanafi. **Birmingham** (Central Mosque, 2026, 365 days within 6 min): Hanafi, both gaps stored as yearly waves; chosen over Green Lane Mosque (standard Asr, Fajr about 15) because
    its table is complete and most of the city's Muslims come from Hanafi countries (our inference, not a count).
  - **Liverpool** (Abdullah Quilliam, 10 months of 2026, within 5 min), **Newcastle** (Central Mosque, 365 days within 5 min), **Leeds** (Grand Mosque, 72 days of 2027 within 6 min): standard Asr, no single angle fits, yearly waves.
  - **Glasgow** (Central Mosque, 2026): 17.5/18, Fajr never before 01:33; within 7 min except Fajr on a few days in early May and August (12). **Edinburgh** (2026): 18/17, a third of the night in summer; within 9 min.
  - **Manchester** (Central Mosque): only 5 months were found; within 9 min on those, the others are filled in from the same pattern.
  - Not followed: three days in March when Glasgow's page and one in October when Leeds's page change the clocks early.
  - **Nottingham and Sheffield:** no table found; they take Leicester's method, as an estimate from the same country. Guernsey and Jersey now follow London, the Isle of Man Liverpool.
  - Cardiff's timetable was found too, but the city is not in our list.
  - `highlat.py`'s `window` can now hold a season's own angle, a limit in minutes, or a clock time that Isha may not pass and Fajr not precede (`until`).
- **D-172** (2026-12-23) **Final checks: Indonesia's heights, and the order of prayers in the Arctic.**
  - `events.py` left out the height of the city, though Indonesia's model was fitted with it (D-043). Against the ministry's 25 printed days for Bandung, sunrise was 4 to 5 min
    late and Maghrib 4 to 5 min early. With the height both are within 1 min. `methods/data/elevations.json` holds the height of the 41 Indonesian cities: the cited one of the fit
    for five, else GeoNames' terrain height of the town. In the seven cities with a table, GeoNames' heights also give every time within 1 min. Cipanas takes Cianjur's
    height, the nearest town in the list and, as we understand it, the seat of the regency the ministry's table is made for.
  - The old ten-year check (D-152) looked only for missing times, every 61 days. The new one, `methods/ten_year_check.py`, looks every 3 days and also at the order. It found single days
    in Apatity, Murmansk, Vorkuta, Norilsk and Talnakh where a margin of some minutes put Asr, Maghrib or Isha before the prayer it follows. Such a prayer now gets the time of the one before it.
    This is a technical guard and no ruling. Result for 2027 to 2036: 1,872,066 city-days, every fourth one as Ramadan, nothing missing, nothing out of order.
  - All stored tables with listed cities were compared with the final output: 124 pairs, 108 with a mean gap of at most 2 min for every prayer. The other 16 were looked at: Ramadan Isha
    (Saudi Arabia), a table without summer time (Jerusalem 2012), habits that come in a later step (Dushanbe, Kazan), polar sunrise (Troms), newer cards preferred (Dakar, D-166), and up to 3.3 min in
    Kuching and in Bangladeshi districts.
- **D-173** (2026-12-23) **Release 1.0.0 closes the planned work.** The owner asked for a final version. "Final" means complete and documented, not certain: 332 cities still rest on a convention, and the
  release says so. All choices on religious questions stay provisional and can be changed. Upkeep and open leads are in ROADMAP.md.
- **D-174** (2026-12-23) **Polar days: the Muslim World League's rule by default, five others to choose from, and user settings.** *Owner:* "use the Muslim World League ruling as the
  default", implement the other methods as well, and let the user change the default where it is wrong.
  - `methods/data/polar_rules.json` holds the rules with their sources and notes; `events.py` applies them. `event_method.polar` names a city's rule and `meta.event_method.polar_rules`
    of a release carries them all. Rules: `mwl` (default), `mwl_all_year`, `short_days`, `nearest`, `egypt`, `diyanet`.
  - **How the League is read (provisional, the owner can change it).** Its 9th session takes every time from latitude 45 above 66 degrees and gives no dates. We apply it on days without sunrise or
    sunset and keep local times on the others. Reasons: the 5th session keeps the real dawn and sunset for fasting where day and night both occur, the 19th estimates only a missing sign (for 48 to 66
    degrees), and Salekhard's printed table follows the local sun on ordinary days. We read these decisions in secondary copies, not on the League's own site. The other reading is `mwl_all_year`. "Proportional
    to latitude 45" is applied as the decree's own example does it: the same clock times.
  - So **no default time changes** from 1.0.0 (187,514 city-days compared, none different), and two prayers can still share a minute on a few days a year in the Arctic (D-172).
  - **Where the default probably misses the mosque:** Murmansk's Islamic centre printed latitude 45 times for all of November 2023, though the sun still rose. On five days checked, `short_days` is within
    4 min of its sheet from about 6 November; the default differs by up to 3 h 52 min. `short_days` joins two bodies' rules and is no ruling itself, so it is an option and not the default.
  - Tromsø keeps its own council's table (`polar: source`, D-140), because a local source outranks a general rule. The user can choose another rule there too.
  - `diyanet` was compared with Diyanet's own Tromsø calendar, 374 days: mean difference 0.5 to 2.0 min per prayer, at most 12 (dawn in May), 5 for Asr. For this `eurotakvim.py` now centres a
    five-hour day on the printed Dhuhr and puts Asr at Dhuhr in the polar night, as printed. No city's default is affected.
  - **User settings** (`events.customise`, `--polar`, `--set`): another rule or its numbers, any parameter, the high-latitude rule, the adhan habits, and minutes per prayer. A changed Fajr, Isha or Asr value
    replaces the city's special rules for that prayer, which would otherwise hide the change.
  - Checked: 320 tests; 26 northern cities x 6 rules x 731 days, nothing missing or out of order; the ten-year check, 1,872,066 city-days, the same.
- **D-175** (2026-12-23) **The all-year reading of the League's rule is removed.** *Owner:* remove `mwl_all_year`. This settles the point left open in D-174: the League's rule applies on days without
  sunrise or sunset, and local times stay on the others. Five rules remain. No default time changes.
- **D-176** (2026-12-23) **A user's change touches only the prayer it names.** `events.customise` dropped the whole-day calendar, the `below_lat` rules and the Ramadan Isha as soon as any one of Fajr, Isha or Asr was
  changed, so Hanafi Asr in Berlin also moved the summer Fajr and Isha. Found in the design review of the Unity port. Now only the named prayer leaves its rule; in a whole-day calendar its time is computed
  from the angles and the others stay. A high-latitude rule set by the user replaces a whole-day calendar. No default time and no release data change.
- **D-177** (2026-12-23) **Norway's Isha stays 40 minutes after Maghrib when the sun sets after midnight.** `norway.py` read such a sunset as one early on the same day, so the 40 minutes of D-140 were lost.
  Found in the review of the Unity port. In the listed cities it touches three days a year in Tromsø (17 May, 26 and 27 July 2027), and only when the user picks another polar rule than the council's own.
  No default time changes.
- **D-178** (2026-12-23) **A fixed Dhuhr adhan is not used once Asr has begun.** Mosques that call Dhuhr at one clock time chose it for their local day. When a user picks Egypt's polar rule, St Petersburg's
  summer day is moved to the morning (5 June 2028: Dhuhr 09:40, Asr 12:58), and the mosques' 13:20 fell in the time of Asr. On such a day Dhuhr is called at its computed start. Checked for all 298 cities
  with adhan habits on every day of 2028: only St Petersburg with Egypt's rule, 52 days; never with default settings. Found in the review of the Unity port.
- **D-179** (2026-12-23) **The first and last real sunsets next to the polar days are kept.** Some Russian methods take the sun's position once a day (`sun_epoch` day_start). Next to the midnight sun and the polar
  night that rougher sun can miss a sunrise and sunset that do take place. `events.start_times` then left both empty and `compute` filled them from latitude 45, beside a local Fajr (Novy Urengoy, 1 July 2028:
  Maghrib 19:46, sunset 23:43). Now such a day takes the sun's position at each event. The polar rule of D-174 is unchanged. Checked for the 38 cities from 60 degrees over ten years: 32 of 138,700 city-days
  change, in Apatity, Murmansk, Norilsk, Novy Urengoy, Salekhard, Talnakh and Vorkuta. Release data are unchanged. Found in the review of the Unity port.
- **D-180** (2026-12-23) **Paris: Isha interval 90, not 87.** The Grand Mosque's Isha is 90 minutes after sunset (D-150). The data held 87, counted from the printed Maghrib, but `isha_interval_min` counts from
  sunset, before the +3 of Maghrib. The night rule (90 minutes) hid this, so no default time changes; a user who replaced that rule got Isha 3 minutes early. Found in the review of the Unity port.
- **D-181** (2026-12-23) **Four points from the review of the Unity port.**
  - **City minutes stay with a user's night rule.** A rule set by the user without `offset_min` dropped the city's own Fajr and Isha minutes, even on nights it did not limit (Taipei 10 min, Belgrade 1 min). It now
    keeps them. Rules in the data carry their own `offset_min` and do not change.
  - **Diyanet's calendar near longitude 180.** Noon there crosses midnight UTC, which made the calendar jump between days. Noon is now counted from the longitude's mean noon. No listed city is affected.
  - **A fixed adhan stays inside its prayer's time.** The guard of D-178 now holds for every prayer, not Dhuhr alone: not before its start, nor once the next prayer has begun. By default only Dakar's Asr changes,
    by one minute on about 11 days a year. It matters when a user takes the method of a far-away city.
  - **Moonsighting Committee above 60 degrees: correction to D-118.** The committee's page says to "slide down to 60degrees" in summer. Our code does not do that: it uses 1/7 of the local night everywhere above 55.
    With the night of latitude 60, Isha would fall after the next Fajr near 66 degrees, and the page does not say what then. No listed city using this rule lies above 49 degrees. *Provisional.*
- **D-182** (2026-12-23) **Montreal's method no longer fails far from Montreal.** Its seasons hold an angle and no gap. Where the sun does not reach the angle outside the seasons (from about 50 degrees south),
  `highlat.gap` stopped with an error; the angle/60 limit now decides, as in the Unity port. A test runs every method with a night rule or calendar at six latitudes. No listed city's time changes.
- **D-183** (2026-12-23) **Norway's calendar no longer fails far north of Tromsø.** From about 78 degrees (Longyearbyen, not a listed city) the sun does not rise or set on days that Tromsø's calendar treats as
  ordinary, and `norway.times` stopped with an error. A missing time now stays missing and `events.compute` fills it from latitude 45, as in the Unity port. No listed city's time changes.
- **D-184** (2026-12-23) **Diyanet's polar rule keeps the user's own values.** Diyanet's rule holds all year from latitude 66 and gave its own six times, so a user's angles, Asr school or night rule had no effect
  there. The owner wants users to be able to correct every default (D-174), and D-176 already works that way for the cities with a whole-day calendar. Now the prayers the user changed are computed from the
  user's values on days on which the sun rises and sets; the rule keeps the other prayers, and all six on the other days. Without user changes nothing changes.
- **D-185** (2026-12-23) **Advice to apps: a city's fixed clock times stay in its country.** Owner's decision for the Unity package: when a user picks the method of a city in another country, that city's fixed
  adhan clock times are left out and those prayers are called when their time begins. Rules counted from a prayer or from sunrise stay. The clock limits inside night rules (`until`) were not part of the
  question and stay. README says so; `events.py` computes listed cities in their own place, so no code, data or time changes.
  - Noted for Moscow, reported by the Unity work and not checked here: the Muslim Administration of the Moscow Region's 2020 timetable (dummo.ru/files/praytime2020.pdf) states 16 and 15 degrees, and from
    26 April to 17 August two hours before sunrise and after sunset. Moscow keeps the newer 2026 source of D-170.
