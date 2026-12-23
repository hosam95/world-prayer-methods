# World Prayer Methods

A sourced dataset of the prayer-time calculation method used in every major city of the world: which authority
sets the times, its parameters (Fajr/Isha angles, Asr school, offsets, high-latitude rule) and how strong the
evidence is. Every claim has a URL and a verbatim quote. The tooling records practice; it never issues religious
rulings.

From 0.3.0, each city has a grade from A to D, built on two axes:
- **standing (S1-S4):** do people follow this schedule?
- **reproduction (R1-R4):** can an app regenerate it from a fitted or stated model?

The older evidence tiers (T1-T4) remain as a column.

## Using the data

Download the JSON file of the [latest release](https://github.com/hosam95/world-prayer-methods/releases/latest). Each city has an `event_method`: how to
compute its six adhan times.

1. Find the nearest city in the same country (`lat`, `lon`, `iso2`). A place far from every listed city gets its country's method only as an estimate.
2. Compute the times from `event_method`. `meta.event_method.fields` and `.high_latitude` in the file explain every field and the order of the steps.
   The reference code is `methods/events.py`; compare your own code with it:
   `python methods/events.py ID/bandung 2027-01-15 --release world-prayer-methods-1.0.1.json`
3. Tell the user how sure it is. By `event_method.basis`: 569 cities `model` and 1 `stated` (the city's own best source), 635 `country` (another source of the
   country), 332 `convention` (**no local evidence**). `grade` runs from A to D; D means a divided city or no known source.
4. Let users correct each prayer by some minutes and choose another method. Mosques in one city can differ. `meta.event_method.user_settings` says what can be changed; for example
   `--set '{"parameters": {"asr_school": "hanafi"}, "minutes": {"isha": 5}}'`.
   In the far north (about 58 degrees and up) also offer the rules of `meta.event_method.polar_rules` for very short and very long days (`--polar egypt`). Religious bodies differ here; the default is
   the Muslim World League's. In Murmansk `short_days` fits the only mosque timetable we have better.
   When a user picks the method of a city in another country, leave out that city's fixed clock times (`event_method.adhan`) and call those prayers when
   their time begins; the clock time was chosen for the local day. Keep the rules counted from a prayer or from sunrise (D-185).
5. Ramadan is announced in each country, so the app must say when it is Ramadan (`--ramadan`).
6. Ship recent time-zone data (see below), and look for a new release every year: Turkey's winter dawn dates change each November.

## What is here

- `methods/`: the method validation pipeline and its results (start with [methods/README.md](methods/README.md);
  per-city results in `methods/data/city_certainty.csv`, review in `methods/data/review/`).
- **Releases**: download the dataset (JSON and CSV, one record per city) from the GitHub releases page; see
  [CHANGELOG.md](CHANGELOG.md) for what each field means and what changed. Built by `methods/export.py`.
- [DECISIONS.md](DECISIONS.md): every decision with its reason and sources. [ROADMAP.md](ROADMAP.md): what is next.
- [LICENSE](LICENSE): code MIT, our data CC BY 4.0, third-party material keeps its own terms.
- The rest of this file covers the city list and the AlAdhan reference sampling. The project started as
  `CityData/` inside the Game Pause Unity package, so older text says `CityData/`; read it as this repository's root.
  Cached web pages and raw downloads are not in the repository (DECISIONS.md D-003); rebuild them with
  `python methods/methods.py fetch --go` and `python sampling/sampler.py`.

## City list and reference sampling

An academic-style account of the whole data-gathering process (design, sources, validation, review, limitations) is in [METHODOLOGY.md](METHODOLOGY.md).

Goal: one year of prayer-time reference data for every major city in the world.

## Definition of "major city"

A city is in `major_cities.csv` / `.json` if any of these hold (the `rules` column lists which):

| Code | Rule |
|---|---|
| A | Urban agglomeration of at least 500,000 people (UN WUP 2025, mid-2025) |
| B | National capital (UN WUP 2025 file F20) |
| C | Holy centre: Mecca, Medina, Jerusalem |
| D | Top 10 cities by population in a Muslim-majority country (list compiled from Pew Research Center estimates, to be verified) |
| E | UN city (50k or more) above 60°N or below 45°S |
| F | One of the 5 largest UN cities in an IANA time zone with a non-whole-hour offset, or an offset of +13 h or more, or -11 h or less |
| G | Already present in the accuracy datasets |

Built by `build_city_list.py` from `raw/` (UN WUP files F20 and F21, GeoNames `cities15000.txt` for time zones).
`build_coverage_html.py` renders `coverage.html`.

## Layout

```
CityData/
├── raw/                      sources kept as downloaded (UN WUP xlsx, GeoNames)
├── major_cities.csv|json     the city list with rules, time zone and sample flags
├── coverage.html             map and tables of sampled vs missing cities
└── sampling/
    ├── sampler.py            plan | resolve | sample | verify | report
    ├── validators.py         every response is checked here before it becomes records
    ├── tests/                26 unit tests (python -m unittest discover -s CityData/sampling/tests)
    ├── raw/method/           AlAdhan response used to find each city's method (+ .meta.json)
    ├── raw/year/             AlAdhan annual calendar responses, 2 per city (+ .meta.json)
    └── data/
        ├── city_methods.json   per city: the method AlAdhan chose for that location, its parameters, source
        ├── shards/<ISO2>/<city>.json   365 days x 2 Asr schools per city (730 records)
        ├── manifest.json       per shard: sha256, record count, raw files, degenerate-day count
        ├── failures.jsonl      every rejected or failed request (no record is created for these)
        └── run.log
```

`raw/` and `data/` are git-ignored (they are large and fully re-derivable from the API).

## How each record is sourced and verified

* **Method.** Not chosen by us, and not necessarily local practice. The method is resolved with one request that has
  no `method` parameter; AlAdhan picks the method whose home point is nearest to the location and reports it in
  `meta.method` (so Brazilian cities get Morocco, Australian cities get Indonesia, Almaty gets Russia). Treat it as
  "AlAdhan's default for this location", never as the city's official method; deciding which methods are
  authoritative is the owner's call. That response is stored and
  referenced from the shard (`method_resolution`). Cities whose method the module does not support
  (`method` is `AlAdhan:<id>`) are still sampled; `python sampler.py report` lists them.
* **Shard header.** Each shard lists, per Asr school, the exact request URL, UTC retrieval time, HTTP status,
  the raw file path and the SHA-256 of the raw response (`sources`).
* **Record.** Each record carries `source` (endpoint, retrieval time, hash prefix) and `source_id`
  (`<city_id>#<school>`, the key into `sources`).
* **Checks before a record exists.** Exactly 365 days in order; the Gregorian date of each entry; the method
  id, Asr school and time zone echoed by AlAdhan equal the request; all six times well formed.
* **Verification.** `python sampler.py verify` re-hashes every shard against `manifest.json` and re-counts
  the records. Raw responses can be re-hashed against `raw_sha256` in their `.meta.json`.
* **Quality flag.** `quality: "degenerate"` marks days where AlAdhan returned collapsed or impossible times
  (polar day or night): Fajr = Sunrise, Maghrib = Isha, Sunrise = Maghrib, Asr = Dhuhr, Asr at or after Maghrib,
  daylight under 60 minutes, or Hanafi Asr not later than Standard Asr. They are kept for completeness but are not valid references.

## Polite use of the AlAdhan API

AlAdhan publishes a limit of 12 requests per second. The sampler sends about 1 request per second in total,
identifies itself in the User-Agent, waits as instructed on HTTP 429 (`Retry-After`) or when `RateLimit-Remaining`
is 0, and stops the whole run after 5 consecutive failures instead of retrying a possible block.
A full run is about 4,600 requests. Finished cities are never requested again.

## Time-zone data must be recent

The dataset gives a time zone per city, not a clock offset. In 2026 British Columbia, Alberta and Manitoba stopped changing their
clocks and stay on summer time (UTC-7, -6 and -5 all year). A device whose time-zone data is older shows every prayer there one hour
early from November to March. Use tzdata 2026.5 or later, or ship your own copy with the app (D-166).

## Known caveat: calendar vs per-day endpoint

The annual calendar endpoint (used here, one request per city and school) differs from the per-day
`/timings/{date}` endpoint (used for the AccuracyTest baseline) by 1 minute in Asr on about 11% of days
(London, 92 days compared: 10 days, all Asr). Both are AlAdhan; datasets from different endpoints must not be mixed
without noting it. The endpoint is part of every record's `source`.

## Known source errors found and fixed

UN WUP 2025 file F20 (capitals) has swapped latitude/longitude for Gustavia, Marigot, The Bottom, Cetinje and
Sejong, and repeated Aruba's coordinates for Oranjestad (Sint Eustatius). They are corrected in
`COORD_OVERRIDES` in `build_city_list.py`; the six affected cities were re-requested. `build_city_list.py`
prints a sanity warning for any city more than 150 km from every GeoNames city of its country, and `sampler.py`
refuses coordinates outside valid ranges. (Timerein and Smara are flagged but correct.)

## Review findings fixed (independent Opus review, 2026-10-11)

* Near-degenerate polar days (for example Asr = Dhuhr) were marked `ok`; the checks above were added.
* `utc_offset`: AlAdhan's time-zone abbreviation is authoritative. The local tzdata disagreed for Winnipeg from
  1 November, so the offset is now taken from the abbreviation and the record gets a `tz_note`.
* A Cyrillic-only city name produced an empty id; ids now fall back to `unnamed-<sha1 of the name>`.
* A response is validated before it is cached, the manifest is saved when a run stops, and `Retry-After` dates parse.

## Open points for the owner

The current list of religious questions and approvals is
[methods/data/review/owner_questions_2026-12-07.md](methods/data/review/owner_questions_2026-12-07.md) (and the
earlier `owner_questions_2026-11-30.md`). Two older points:

* Jerusalem appears under Israel and Palestine with different time zones (Asia/Jerusalem vs Asia/Hebron, whose
  DST dates differ). Which zone applies is a decision, not a data question.
* The calendar-vs-per-day endpoint difference rests on London, Standard school only; a wider spot check is needed
  before the two datasets are mixed.
