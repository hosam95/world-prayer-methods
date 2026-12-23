# CityData/methods: layer-1 validation of calculation methods (issue #9)

Which calculation method does each country's, and then each city's, official authority actually use?
`../sampling/data/city_methods.json` only says what AlAdhan *defaults* to (the method whose home point is nearest),
which is not evidence of local practice. Layer 1 gathers sourced evidence, checks it mechanically and sorts cities
into "solid" and "the owner must look". **It decides nothing**: methods are approved by the owner in layer 2
(religious technicalities are never decided by Claude or Qwen).

## Layout

```
CityData/methods/
├── methods.py               CLI: run [--no-qwen] | batches | worklist | split | fetch | validate | grade | report | status | import-agents
├── checks.py                pure rules: schemas, quote-in-page check, tiers, judgments, city flags, T1 rules, S/R grades
├── praycalc.py              prayer times from a method's parameters (PrayTimes algorithm), for the T1 check
├── fit.py                   one timetable model fitted across rows of several cities (0.3.0 grades)
├── tests/                   python -m unittest discover -s CityData/methods/tests (calculator also vs the shards)
├── prompts/authority.md     Qwen job 1, per country: who publishes the official times (scope, exceptions)
├── prompts/params.md        Qwen job 2, per authority: its parameters, with quotes
├── prompts/timetable.md     Qwen job 3, per authority: copy dated rows out of the cached official timetable page
├── prompts/citygroup.md     Qwen job 4, up to 8 cities of one country: does the country result hold, or is a city an edge case?
├── prompts/city.md          Qwen job 5, deep check of one city that its grouped check flagged
├── prompts/agent_brief*.md  briefs for Claude subagents doing the same jobs (same schemas, same checks)
├── agent_check.py           schema check a subagent runs on each answer file before handing it back
├── secondary/global_tables.json   the global method tables (PrayTimes, ITL, Adhan, Mawaqit, AlAdhan): hints only
└── data/                    everything generated (whether to commit it is decided after the gathering)
    ├── work/*.jsonl                             batch inputs, one per job type
    ├── work/batches/<stage>.txt                 pending records split into subagent batches (`batches`)
    ├── runs/<job>/                              batch-runner output: results.jsonl, raw/<id>.txt, run.log
    ├── countries/<ISO2>.json                    parts.authority, parts.params.<id>, parts.timetable.<id> (each
    │                                            with its run, schema errors and earlier_claims), the merged
    │                                            `qwen` view, script and overall judgments
    ├── cities/<ISO2>/<slug>.json                the same per city (ids as in the sampled shards)
    ├── timetables/<ISO2>.<authority>.json       T1 comparison: rows verified, differences, suggested offsets
    ├── timetables/tables/<ISO2>.<source>.*.json multi-city tables (rows, transcription); local only, gitignored (D-038.4)
    ├── sources_timing/<ISO2>.json               timing sources: roles with claims, type, scope, validity, seasonal rules
    ├── sources/meta/<key>.json                  per cited URL: final URL, HTTP status, sha256, retrieval time
    ├── sources/raw/<key>.<html|pdf>.gz          page exactly as downloaded (kept)
    ├── sources/text/<key>.txt                   extracted text (incl. title and description meta tags)
    ├── sources/fetch_log.jsonl                  every request with its domain
    ├── findings.jsonl                           side findings from Qwen, with their quote status
    ├── city_certainty.csv                       one row per city: authority, parameters, tier, judgment, flags
    └── summary.json                             counts
```

## The three judgments

Every country and city file holds them side by side:

* `qwen` and its `qwen_judgment`: Qwen's answer, its confidence (high/medium/low), reasoning, doubts, and whether it
  thinks the case is contested. A country's confidence is the lowest of its authority job and the parameter jobs of
  its national authorities.
* `script_judgment`: fixed rules in `checks.py`, from checkable evidence only.
  * Each claim's source page is downloaded and the verbatim quote must occur in it (Unicode, Arabic diacritics,
    Eastern digits, whitespace, punctuation at the ends and wiki citation markers are normalised, and a quote of 30+
    characters may also match with whitespace ignored (D-007); `...` marks an omission). Every number a
    claim says it supports must be in its quote. Status: `verified`, `rejected` (not in the page; discarded),
    `unreadable` (scanned PDF, script-only page, blocked, unreachable; kept for manual review, never counted),
    `pending` (not fetched yet). A quote that is not in the visible text but is in the page's own HTML source
    (for example settings in an inline script, as on Kazakhstan's QMDb settings page) counts as verified and says so.
  * A primary claim on a known secondary domain (AlAdhan, PrayTimes, GitHub, Wikipedia, apps) is downgraded to secondary.
  * Runs vary (the Turkey dry run found Diyanet's press release with 18°/17° once, then missed it), so verified
    claims of earlier runs of a record are kept (`earlier_claims`, marked `from_earlier_run`); the parameters always
    come from the latest run.
  * Tiers per authority:
    **T1** a verified primary claim *and* the official timetable reproduced (see below);
    **T2** every Fajr/Isha value of the authority is stated by a verified primary claim *and* on two domains
    (offsets or the Asr school alone do not qualify);
    **T3** anything weaker (secondary only, unverified, AlAdhan default);
    **T4** verified claims disagree on a value, or there are no Fajr/Isha parameters.
    The country tier is that of its weakest national authority (an authority listing every major city of the
    country counts as national); no national authority means T4.
  * Claims made in city answers about a country authority count for it, and fill parameters it left null when
    every verified primary claim agrees (`parameters_filled`); values no verified claim states are listed as
    `parameters_unsupported` (DECISIONS.md D-008, D-011).
  * Cities inherit the tier of the authority that applies (capped at the country tier when that authority's
    record does not cover the city, D-009), unless a city-specific authority is found (own tier)
    or city claims contradict the country. Script flags (need a human): |lat| ≥ 48.5° with no stated high-latitude
    rule, polar latitude, no authority, sectarian split, disputed territory, city timetable, regional authority,
    a rejected city claim.
* `overall_judgment`: `agree_strong` (Qwen high/medium and T1/T2), `agree_weak` (Qwen low and T3), `disagree`
  (the rest), `contested` (T4). Certainty is high for T1 and medium for T2 when they agree, low otherwise.
  `needs_human` is true for anything but `agree_strong`, when a city flag is raised, or when Qwen calls the case
  contested. Qwen's "contested" is its opinion, so it raises a flag quoting the doubts of the contested part
  (for example a rival calendar's objection) but never changes the tier.

The uncertain set handed to the owner is every city with `needs_human = yes` in `city_certainty.csv`.

## T1: reproducing the official timetable

1. Job 3 gives Qwen a 7,000-character excerpt of the cached official timetable page (the window with the most
   times) and asks it to copy up to 7 dated rows and name the place, matched to one of the country's cities.
2. A row counts only if its six times occur in the page in prayer order, close together, i.e. as a printed row
   (`HH.MM`, unpadded and 12-hour times accepted). Invented rows fail this check.
3. `praycalc.py` computes the times for that city and date with the authority's parameters, for both Asr schools.
4. T1 passes with at least 5 verified rows, every prayer within ±2 minutes, and a stated Asr school that is the one
   the timetable follows. Systematic differences are reported as `suggested_offsets` for the owner.

`praycalc.py` is the PrayTimes algorithm (the engine behind AlAdhan). Against the 1.1 million sampled AlAdhan times,
Fajr, Sunrise, Dhuhr, Maghrib and Isha match to the minute once AlAdhan's built-in method offsets are applied
(measured with it: Diyanet sunrise −7, Dhuhr +5, Asr ≈+4, Maghrib +7; Morocco Dhuhr and Maghrib +5; Dubai ±3;
Lisbon Dhuhr +5). AlAdhan's Asr differs by ±1 minute on about half of all days for every method, which is noise on
AlAdhan's side (its two endpoints also disagree on Asr); the ±2 tolerance covers it.
Dry run: Diyanet's official Ankara table (403 days) is reproduced within ±2 minutes with Fajr 18°, Isha 17°, temkin
−7/+5/+4/+7 and the standard Asr; the Hanafi Asr misses by 37-75 minutes, and a wrongly signed sunrise offset
(+7) fails with a suggested −14.

### Fit: what an official timetable implies

Many authorities publish a timetable but no method, so T1 cannot run. For every official timetable with at least 3
verified rows for one of the major cities, `fit_timetable` (in `methods.py`) also reports which parameters
reproduce it: the Fajr and Isha angles (or the Isha interval after Maghrib), the sunrise, Dhuhr and Maghrib minute
offsets and the Asr school, each with the worst remaining difference. It is stored as `fit` in
`data/timetables/<ISO2>.<authority>.json`. A fit is evidence for the owner ("the official timetable fits Fajr
18.0°, Isha 15.8°, sunrise -7"), never a parameter and never a tier, because no source states those values.

## Grades: standing x reproduction (0.3.0)

From 0.3.0 the headline of each city is a grade with two axes (D-038, D-039; design in
`data/review/methodology_review_2026-11-30.md` section 3). `python methods.py grade` (after `validate`; `run
--no-qwen` does both) writes `standing`, `reproduction` and `grade`, with their reasons, next to the tier in every
country and city `script_judgment`, and a `model` per authority. Tiers are not changed.

* **Timing sources** (`data/sources_timing/<ISO2>.json`) are the bodies that compute, sanction, publish or are
  followed for a schedule. `grade` imports each country authority once, keeping its id; research then fills
  `type`, `roles` (claims under `computes`, `sanctions`, `publishes`, `followed_by`), `valid_from`/`valid_to`/
  `superseded_by` and `seasonal` rules. A claim's `evidence_kind` (`sanction`, `operational`, `usage`, `method`,
  `table`; see `prompts/params.md`) says what it proves. Claims without it prove nothing about standing. A
  source that publishes another body's schedule sets `schedule_of: "<id>"` (with a claim saying so in its roles):
  it is graded on both sources' claims and on that body's tables (D-042). Sources added by research and not named
  by any city answer are graded too, under `script_judgment.timing_sources`, for the record; cities do not use
  them.
* **Elevation** (D-043): a table may give cited heights per place (`elevations`); the fit then also tries
  sunrise and Maghrib at those heights (`horizon: elevation`), preferring sea level on ties.
* **Standing** (`checks.standing_grade`): **S1** a sanction (verified primary claim) and operational evidence;
  **S2** one of them plus a usage claim from an independent domain (not the source's own, not an app); **S3** any
  other verified claim (self-description or reputation); **S4** no source, no verified claim, a superseded source,
  or a divided city (`applies` = `unknown` or `community_split`; every candidate source is listed). A city
  inherits its source's standing with its own claims added, capped at the country's when the source's scope does
  not list it.
* **Reproduction** (`checks.reproduction_grade`): `fit.fit_model` fits one model to every usable row of the
  source's tables: the Fajr and Isha angles or an Isha interval, the Asr school, whole-minute offsets (at most 10)
  on sunrise, Dhuhr, Asr and Maghrib, the rounding, and the source's `seasonal[]` rules (date windows, never
  discovered by the fit). Residuals are kept per prayer, month and city; with two or more cities it is also fitted
  on each city alone and tested on the others. **R1** every residual within 1 min (2 where the table says
  `rounds: true`) at 2+ cities x 3+ seasons of the source's own table, the seasonal windows covered and every
  out-of-sample test within tolerance; **R2** the same at one city over 3+ months (5+ rows); **R3** a shorter fit,
  a fit of a copy, or a complete method stated by the source's own claims but not checked; **R4** nothing usable.
* **Grade**: **A** S1-S2 and R1-R2; **B** S1-S2 and R3, or S3 and R1-R2; **C** S3 and R3, or R4; **D** S4.
* **Model provenance**: a stated value replaces the fitted one only when the table is still reproduced with it;
  it is then `stated_by_computer`, `stated_by_sanctioner` or `stated_secondary`, otherwise `fitted`. A stated value
  that misses the table is flagged in `model.flags`, never downgraded. Column-to-event mapping and printed
  precautions are recorded as printed and marked provisional.
* **Tables**: the legacy single-city rows (`parts.timetable`) still load. New tables go in
  `data/timetables/tables/<ISO2>.<source>.<name>.json`: `{"source_id", "source_url", "rounds",
  "transcription": "text" | {"method": "ocr", "transcribers": [id1, id2]}, "rows": [{"date", "city_id" (or
  "lat", "lon", "tz"), "fajr", ..., "isha", "source_url"?}]}`; an OCR row holds `"ocr": [{times by id1}, {times
  by id2}]` and is used only when both agree. Text rows must be found in the cached page, as for T1.

## City checks: grouped, then deep

Cities are checked in groups of up to 8 (same country, sorted by time zone and latitude), one answer per city, so
neighbours share searches (about 50 s per city instead of 70-140 s for single checks). A city then gets its own
deep check when its grouped answer reports a difference, an edge case, `unknown`/split/city-specific, or contested,
when it is at |lat| ≥ 48.5°, when the country research named it as an exception, or when its grouped answer is
missing or invalid. Low confidence alone triggers a deep check only in a country that is itself well evidenced:
where the whole country lacks evidence, the city inherits that gap and the country goes to the owner as a whole.
A deep (single-city) answer is never replaced by a grouped one.

## Claude subagents

Jobs the local Qwen worker could not finish, and since 2026-11-22 all jobs (Qwen is paused), are done by Claude
subagents following `prompts/agent_brief.md`
(jobs 1-2 per country) and `prompts/agent_brief_jobs.md` (single params, timetable, citygroup and deep-check
records). They write the same schemas to `data/runs/claude/<job>/<id>.json` (city files `XX__slug.json`);
`python methods.py import-agents` turns them into `data/runs/claude-<job>/results.jsonl` and splits them like any
batch run, so their quotes, tiers and judgments go through exactly the same checks. Each part's `run.dir` shows
who produced it. `run` skips records that already have a valid answer from any run.

## Review (phase F)

Every country was spot-checked offline, not just the 10-20% sample plus T1 and T4 countries that the issue asks
for, because T4 alone is 218 of 237 countries. Claude subagents followed `prompts/spot_check.md`, in the batches of
`data/work/batches/spot.txt`, and wrote `data/review/spot/<ISO2>.json`. They checked the authority, whether the
quotes mean what they are used for, the tier and the cities. The main session reviewed the two T1 passes (Diyanet
Ankara, Banuri Town Karachi) against the cached tables. `python review.py` writes `data/review/summary.md` (the
uncertain set with counts, tier disagreements, every high and medium issue) and `data/review/owner_points.md`.
Reviews change no judgment: fixes go through the normal jobs, and religious questions go to the owner.

## Findings

Every prompt starts with a short brief of the overall goal, and Qwen may report up to 3 side findings it came across
while doing its job (it never searches for them): another country's official timetable, a high-latitude ruling, an
authority elsewhere, an edge case, an error in AlAdhan or the hints. Each needs a URL and a verbatim quote, is
fetched and quote-checked like a claim, and is listed in `data/findings.jsonl`. Findings never change the record's
answer or tier; useful ones become claims in a proper job or Backlog cards.

## Secondary sources

No credible global country-to-method table exists (search of 2026-10-12). PrayTimes, ITL, the Adhan library and
AlAdhan publish method tables without sources; ITL calls its own attributions "tentative", and they contradict each
other (Egyptian 19.5/17.5 vs 20/18, Morocco 18/17 vs 19/17). They copy one another, so they never count as
independent sources and never lift a country above T3 on their own. They are listed in `secondary/global_tables.json`
and shown to Qwen as unverified hints.

## Running it

**Qwen is paused (2026-11-22).** Until it is back, Claude subagents answer every job, one round at a time:

```
python methods.py run --wave 2 --no-qwen          # import subagent answers, fetch, rebuild worklists, judge, report
python methods.py batches --stage citygroup --wave 2   # data/work/batches/citygroup.txt: one line `bNN: ids` per subagent
```

`run --no-qwen` never calls the batch runner. It ends with the pending count per stage and the `batches` command
for each stage that has work. Stages with pending records belong to different countries, so they can run in the
same round. Each subagent gets one batch line plus its brief (`prompts/agent_brief.md` for `authority`, which does
jobs 1 and 2 together; `prompts/agent_brief_jobs.md` for the other stages) and writes one file per record, so a
round cut short by a usage limit loses at most the record in progress. After a round, `run --no-qwen` again: later
stages (parameters after authorities, grouped checks after complete countries, deep checks after grouped checks)
appear in the worklists only once the earlier answers are imported. Default batch sizes: 7 countries, 6 parameter
records, 12 timetables, 8 city groups or 6 deep checks; `--size N` overrides. New city groups are numbered after
every group id already used for the country, so a rebuilt worklist never overwrites an earlier group's answer.

### With Qwen

Qwen's work is split into small jobs, because one job per country (authorities, parameters and exceptions at once)
was too big for the local model. Each job runs through the batch runner (a fresh Qwen per record, web tools only,
no file access; resumable). Start the search backend first:
`powershell -File C:\dev\agent-setup\searxng.ps1 -Start` (needs WSL). Then, from this folder:

```
python methods.py run --wave 1          # authority -> params -> timetable -> city, then fetch, validate, report
python methods.py run --wave 2
python methods.py status
```

`run` builds each worklist, runs the batch runner on the wave's records, splits the answers into the country and
city files, fetches the cited pages (each once, ~1 request/s) and judges everything. `--stages params,timetable`
runs only some stages; `--retry-failed` re-runs failed records. The single steps are also available:
`worklist --stage S`, `split --stage S`, `fetch --go [--refetch-failed]`, `validate`, `report`, `status`; a stage can
also be run by hand with `node C:\dev\agent-setup\batch\batch-run.mjs --input data/work/<S>.jsonl --prompt
prompts/<S>.md --out data/runs/<S> --id-field id [--only TR,MA | --only TR.a1]`.

**Resume** after an interruption by repeating the same command: the batch runner skips records with an ok result,
`fetch` skips pages already cached, `split` leaves unchanged answers and their judgments alone, and `validate`
recomputes all judgments (and re-merges countries, so rule changes reach existing files).

Waves: wave 1 is 55 countries (the Muslim-majority countries of rule D, plus Portugal and Singapore, the remaining
home countries of methods the module lacks; about 70 authorities and 580 cities); wave 2 is the other 182.
Pages that fail Python's certificate check are fetched again through Windows `curl` (Schannel), which still
verifies the certificate but also fetches intermediate certificates that many government sites leave out.

## Downloads

Approved by the owner once for the whole run (2026-10-12): Qwen may search and fetch any domain (about 4-5 searches
and 6-8 fetches per job); `methods.py fetch` downloads each cited page once at about one request
per second with an identifying User-Agent, keeps every page (`sources/raw/`) and logs every request
(`sources/fetch_log.jsonl`). Page content is untrusted data: it is only stored and string-matched, never executed.

## When does the mosque call?

`python events.py TR/istanbul 2027-01-15 [--ramadan] [--polar NAME] [--set JSON]` prints the six adhan times of any listed city on any date, with the
basis they rest on (D-138). It joins the source's model, its high-latitude rule (`highlat.py`, `eurotakvim.py`) and the
places where mosques call at another time than the printed one (`data/adhan_rules.json`).
