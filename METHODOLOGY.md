# Reference Data Gathering for the Salah Events Accuracy Test: Methodology and Results to Date

**Project:** Game Pause, module *Salah Events – Accurate Prayer Times for Unity*
**Scope of this document:** the data-gathering work from the first accuracy dataset up to the full-year, 1,537-city dataset, as completed on 2026-10-11. Pending work is deliberately excluded.
**Status:** living document; numbers refer to the state of the data on 2026-10-12.

---

## Abstract

The accuracy of a prayer-time calculator can only be judged against reference times of known provenance. This document describes how such reference data were gathered for the Salah Events module, in three phases. Phase I produced a baseline of 4,048 reference records from one provider (AlAdhan) for 21 cities. A critical review of that baseline identified coverage gaps (no latitude above 64.1° N, one high-latitude rule, confounding of method and latitude, a single non-independent reference source), which Phase II addressed with 3,492 further AlAdhan records and 1,272 records computed directly from the NASA/JPL DE421 planetary ephemeris, an independent reference. Phase III extended coverage from 21 cities to a systematically defined set of 1,537 "major cities", sampling every day of 2026 for two Asr conventions (1,122,010 records) with per-record provenance, automated validation and an independent review. The document states the definitions, sources, procedures, integrity controls, observed results and known limitations, so that the data can be reproduced and critically assessed.

---

## 1. Objectives and requirements

The module under test must produce all six daily times (Fajr, Sunrise, Dhuhr, Asr, Maghrib, Isha) at any latitude, because a missing time is a missing in-game event. The gathering effort therefore pursued four requirements:

| ID | Requirement |
|---|---|
| R1 | Reference times must carry verifiable provenance (source, request, retrieval time, content hash). |
| R2 | Coverage must span latitude, longitude, time-zone and daylight-saving variety, not only populous cities. |
| R3 | At least one reference must be independent of the provider whose algorithm family the module resembles. |
| R4 | Method choices that are religious or juristic in nature must not be made by the researcher; they are sourced, cited and decided by the project owner. |

## 2. Reference sources

| Source | Used for | Notes |
|---|---|---|
| AlAdhan API v1 (Islamic Network), `api.aladhan.com` | Reference prayer times (Phases I–III) and, in Phase III, the default calculation method per location | Engine of the PrayTimes.org family. Publishes a rate limit of 12 requests per second in its response headers. |
| NASA/JPL DE421 ephemeris (Folkner et al., 2009) read with Skyfield (Rhodes, 2019) | Independent astronomical reference (Phase II) | Shares no code or approximation with AlAdhan or with the module. |
| UN World Urbanization Prospects 2025 (UN DESA Population Division, 2025), files F20 (capitals) and F21 (cities, 1975–2050) | City list, populations, coordinates (Phase III) | Cities follow the satellite-based "Degree of Urbanisation" definition; values are mid-2025, in thousands. |
| GeoNames `cities15000` (CC BY 4.0) | IANA time zone per city (nearest GeoNames city of the same country) and a coordinate sanity check | |
| IANA tz database (via Python `zoneinfo`) | UTC offsets | |

## 3. Phase I: baseline dataset

**Design.** 22 (city, method) pairs in 21 cities, each with two Asr conventions (Standard, Hanafi) and 92 dates in 2026 at four-day spacing (4,048 records, 24,288 prayer-time comparisons). Each method implemented by the module appears in the country that uses it; the Muslim World League method, the provider's common default, appears in 11 cities. Latitudes range from 36.9° S (Auckland) to 64.1° N (Reykjavik).

**Conventions** (established empirically against the API and encoded in the dataset):
the reference's local time follows the UTC offset at local noon of the record date, so daylight-saving transition days are reproduced; every time is rounded by adding 30 s and truncating to the minute; the high-latitude rule is the provider's default (angle-based); the Umm al-Qura method sets Isha to 120 minutes after Maghrib in Ramadan (32 records flagged).

**Baseline result** (module versus AlAdhan): 93.56% of comparisons within ±1 min, 98.56% within ±2 min, mean absolute error 0.431 min, maximum 11 min. The 33 deviations above ±5 min were all winter Asr or Isha at 60° N or higher.

**Critical review of the baseline.** Five weaknesses were identified: (i) nothing above 64.1° N, so polar handling had no accuracy coverage; (ii) one high-latitude rule only; (iii) each method tested in one or two cities, confounding method with latitude; (iv) the reference is a single provider and is not ground truth, and afternoon prayers deviated more than morning prayers, which suggested a reference artefact; (v) four-day sampling can miss solstices and the days on which a high-latitude clamp starts or stops.

## 4. Phase II: extended and independent datasets

### 4.1 Extended AlAdhan dataset (3,492 records, retrieved 2026-10-11)

All records use the Muslim World League method so that latitude is the only varying factor.

| Component | Records | Design |
|---|---:|---|
| Latitude ladder | 1,104 | Madrid 40.4° N, Milan 45.5° N, Frankfurt 50.1° N, Copenhagen 55.7° N, Bergen 60.4° N, Trondheim 63.4° N; both Asr conventions; every fourth day |
| Non-default high-latitude rules | 736 | AlAdhan `latitudeAdjustmentMethod` 1 (middle of the night) and 2 (one-seventh of the night) in Frankfurt, Oslo, Bergen and Reykjavik; Standard Asr |
| Solstice and clamp windows | 1,652 | Daily sampling 1 May–15 Aug and 1 Dec–10 Jan for cities above 50° N |

Each record carries its `source` and `high_lat_rule`.

**Methodological finding.** While rebuilding the generator, the API was found to read an ISO date (`YYYY-MM-DD`) as the year 2011 without error; correct requests use `DD-MM-YYYY`. The generator now sends that form and verifies the Gregorian date in every response. The Phase I dataset was found to be correct (its Hijri months match 2026), but the earlier script would not have reproduced it.

### 4.2 Independent dataset from the JPL ephemeris (1,272 records)

Times were computed from DE421 for the six ladder cities plus Cairo and Sydney, both Asr conventions, 92 dates. Dhuhr is the solar transit; sunrise and sunset use the sun's centre at −0.833°; Fajr and Isha use −18° and −17°; Asr uses the declination at transit. Days on which the Fajr or Isha angle is never reached (200 city-date combinations) are omitted, because no astronomical value exists and a high-latitude rule is a ruling, not an astronomical quantity. The implementation reproduced the AlAdhan value for a London control day to the minute.

### 4.3 Results

Module versus extended AlAdhan data (20,952 comparisons): 85.6% within ±1 min, 95.7% within ±2 min, 99.2% within ±5 min, mean absolute error 0.72 min. With the method fixed, agreement falls monotonically with latitude (within ±1 min: 97.6% at 40° N, 76.8% at 63.4° N, 79.4% at 64.1° N), indicating that the lower baseline scores of mid-latitude methods are mainly a latitude effect.

Both candidates compared with JPL (same city, school and date):

| Prayer | AlAdhan within ±1 min | Module within ±1 min |
|---|---:|---:|
| Fajr / Isha | 92.5% / 94.2% (nearly all misses are days on which its night-fraction clamp replaces a reachable angle) | 100% / 69.5% |
| Sunrise, Dhuhr | 100% | 99.8–100% |
| Asr | 57.1% | 91.6% |
| Maghrib | 100% | 77.5% |

Interpretation, as qualified by the independent review in Section 8: for Maghrib and Isha the reference agrees with the astronomical computation and the module drifts with latitude; for Asr the module agrees better with JPL, but the two differ in convention (JPL takes the declination at transit, PrayTimes at the Asr time), so this is a convention difference and not demonstrated reference error.

## 5. Phase III: the major-city dataset

### 5.1 Operational definition of "major city"

The definition was fixed with the project owner. A city is included if it satisfies at least one rule:

| Rule | Criterion | Cities satisfying |
|---|---|---:|
| A | Urban agglomeration of at least 500,000 inhabitants (UN WUP 2025, mid-2025) | 1,103 |
| B | National capital (UN file F20) | 257 |
| C | Holy centre: Mecca, Medina, Jerusalem | 3 |
| D | Among the ten most populous cities of a Muslim-majority country; an additional acceptance rule for cities failing the other rules | 451 |
| E | Latitude above 60° N or below 45° S (UN cities of 50,000 or more) | 45 |
| F | One of the five largest UN cities in an IANA zone whose offset is not a whole hour or is at least +13 h or at most −11 h | 39 |
| G | Already present in the accuracy datasets | 27 |

Counts overlap. Duplicate entries within 5 km in the same country were merged (Macao), giving 1,537 distinct cities. Population is that of the urban agglomeration, as decided by the owner. Where a choice was open, the owner's standing instruction was to prefer the option that adds more cities (for example, borderline near-majority countries were treated as Muslim-majority, and odd-offset zones contribute their five largest cities).

**Provenance of the Muslim-majority country list.** The list was compiled from recollection of Pew Research Center country estimates and has not been verified against the source; it is a documented assumption (`MUSLIM_COUNTRIES` in `build_city_list.py`).

### 5.2 Construction and data-quality corrections

The list is built by `build_city_list.py` from the UN and GeoNames files, which are retained unaltered in `CityData/raw/`. Time zones are taken from the nearest GeoNames city of the same country (falling back to the nearest city overall for micro-states).

A coordinate sanity check (distance to the nearest GeoNames city of the same country) revealed errors in the UN capitals file: latitude and longitude are swapped for Gustavia, Marigot, The Bottom, Cetinje and Sejong, and Oranjestad (Sint Eustatius) repeats the coordinates of Aruba. AlAdhan accepted the invalid coordinates and returned plausible-looking data, so the error was not detectable from the responses. The six cities were corrected by documented overrides, their data discarded and re-requested, and a range guard was added to the sampler.

### 5.3 Calculation method per city

The calculation method was not chosen by the researcher. One request per city was sent without a `method` parameter, and the method reported by AlAdhan in `meta.method` was recorded with its parameters and the raw response. The provider's documentation advises using the method of the issuing authority nearest to the user; the observed assignments are consistent with a nearest-home-point rule and not with local practice (for example, Brazilian cities receive the Moroccan method and Almaty receives the Russian one). The recorded method is therefore *the provider's default for the location* and must not be read as the locally authoritative method.

Twenty-two distinct methods were returned. The module implements ten of them; roughly 710 cities (46%) were assigned one of the other twelve (among them JAKIM, Morocco, Kemenag, Tunisia, Jordan, Diyanet, Dubai, Algeria, Kuwait, Qatar, Lisbon and Gulf Region). These cities were sampled nonetheless and are flagged by the method name `AlAdhan:<id>`.

### 5.4 Sampling procedure

For each city and each Asr convention one request to the annual calendar endpoint (`/v1/calendar/2026?annual=true`) was sent with the city's coordinates, IANA time zone, the resolved method id and the school. This yields all 365 days per request, giving 730 records per city and 1,122,010 records in total. About 4,600 requests were required for the whole dataset (method resolution, sampling and the re-requests after correction).

**Politeness.** Requests were issued at about one per second in total (the published limit is twelve per second), with an identifying User-Agent, honouring `Retry-After` and `RateLimit-Remaining`, and aborting the run after five consecutive failures. No throttling or blocking occurred.

**Choice of endpoint.** The calendar endpoint was preferred because it provides daily coverage with a 7.7-fold smaller request count than the per-day endpoint. It is not identical to the per-day endpoint used in Phases I and II: for London (Standard school, 92 days) 10 days differed by one minute, all in Asr. The endpoint is recorded in every record's source.

### 5.5 Integrity controls

| Control | Mechanism |
|---|---|
| Response validation before record creation | The date of each entry equals the expected day, entries are consecutive and complete (365), the method id, Asr school and time zone echoed by the provider equal the request, and all six times are well formed; otherwise the response produces no record and the event is logged. |
| Provenance | Each shard stores, per Asr school, the exact request URL, retrieval time (UTC), HTTP status, raw file path and SHA-256 of the raw response. Each record carries `source` and a `source_id` that indexes it. |
| Raw retention | Every response is kept (gzip) with a sidecar file; cached responses are re-hashed on reuse and validated before being cached. |
| Atomicity and resumability | Files are written through a temporary name and renamed; finished cities are never requested again. |
| Verification | A manifest stores each shard's SHA-256 and record count; a verification command recomputes them. |
| Quality flag | A day is flagged `degenerate` when the provider returns collapsed or impossible times (Fajr = Sunrise, Maghrib = Isha, Sunrise = Maghrib, Asr = Dhuhr, Asr at or after Maghrib, daylight under 60 minutes, or Hanafi Asr not later than Standard Asr). Flagged days are kept but are not valid references. |
| UTC offset | Where the provider's time-zone abbreviation implies a different offset from the local tz database (America/Winnipeg from 1 November 2026), the abbreviation is used and the record carries a note. |

A test suite of 31 unit tests covers the validators.

## 6. Independent review

An independent reviewer, working read-only and without network access, verified the data against the raw responses and examined the code. It confirmed: all 1,538 shard hashes against the manifest, 730 records per city in date order, agreement of every record's six times and Hijri month with its raw response, agreement of request parameters with the stored method and time zone, correct handling of midnight wraps, and the Ramadan rule (Isha = Maghrib + 120 min on all 3,990 flagged records, +90 otherwise).

It also found defects, all since corrected: 541 near-degenerate polar records marked as valid; 122 records with an incorrect UTC offset (Winnipeg); an empty identifier for a city with a Cyrillic-only name; a duplicate city (Macao); a bad response being cached before validation; and an unsafe state save when a run stops. It further observed that the Asr comparison with JPL is a convention difference, and that the calendar-versus-per-day comparison rests on one city. The first point was incorporated into the Phase II conclusions; the second is recorded as a limitation (Section 7).

After corrections the dataset contains 1,825 records flagged `degenerate` in 11 high-latitude cities (for example Tromsø, Murmansk, Norilsk, Oulu), 122 records with an offset note, and no failures.

## 7. Limitations and threats to validity

1. **Single provider.** All city data come from AlAdhan; the JPL set is independent but covers only eight cities and a fixed Asr convention.
2. **Methods are provider defaults, not local practice.** The method for each city is certain only as AlAdhan's assignment; its correspondence to the local authority's method has not been established.
3. **Convention differences.** Asr (declination at transit versus at the Asr time) and the high-latitude rules are convention or ruling questions that this dataset does not decide.
4. **Endpoint difference.** The annual calendar and per-day endpoints differ slightly; only London, Standard school, was compared.
5. **Assumed Muslim-majority list** (Section 5.1) is unverified.
6. **Source-data errors.** The UN capitals file contained wrong coordinates; others may exist. Cities more than 150 km from every GeoNames city of the same country were reviewed (two false alarms: Timerein, Smara), but cities near a GeoNames city with an erroneous position cannot be detected this way. Cities with a UN population of zero for 2025 (for example Darwin, Jacksonville) are absent, and the northernmost city is at 69.7° N, so higher latitudes are not represented.
7. **Duplicates and borderline political entities.** Jerusalem appears under two countries with different IANA zones whose daylight-saving dates differ; no choice has been made.
8. **Time-zone assignment** is by nearest GeoNames city and may be wrong for a few territories (the offsets are correct for the cases found).
9. **Single year.** Only 2026 is sampled.
10. **Polar days.** Where the provider returns collapsed times no reference exists; these records cannot validate polar behaviour.

## 8. Reproducibility

All scripts are in `CityData/` (city list) and `CityData/sampling/` (sampling); Phase I and II generators are in `Assets/GamePause/SalahEvents/PrayerTimes/AccuracyTest/Tools/`. Raw inputs and responses are kept locally and are excluded from version control.

```
python CityData/build_city_list.py                       # city list from raw/ (UN, GeoNames)
python CityData/sampling/sampler.py resolve --go         # method per city (≈1,540 requests)
python CityData/sampling/sampler.py sample  --go         # full-year records (≈3,080 requests)
python CityData/sampling/sampler.py verify               # hashes and record counts
python CityData/sampling/sampler.py report               # methods, unsupported methods, degenerate days
python -m unittest discover -s CityData/sampling/tests   # 31 tests
```

Because the provider's service is not versioned, a repetition may return different values; the retained raw responses and hashes are the authoritative record of what was observed on 2026-10-11.

## 9. Data layout (summary)

```
CityData/
  raw/                              UN WUP xlsx (F20, F21), GeoNames cities15000 (as downloaded)
  major_cities.csv | .json          city list: coordinates, population, time zone, inclusion rules
  coverage.html                     map and tables of sampled cities
  sampling/
    raw/method/, raw/year/          gzip responses + .meta.json sidecars (URL, time, SHA-256)
    data/city_methods.json          method per city as reported by the provider, with source
    data/shards/<ISO2>/<city>.json  730 records per city + header with provenance
    data/manifest.json              per-shard SHA-256, counts, degenerate-day counts
    data/failures.jsonl             rejected or failed requests (no record created)
```

Record fields: city, country, coordinates, IANA time zone, date, method (name and id), Asr school, Hijri day and month, UTC offset at local noon, the six times (`HH:MM`), `ramadan`, `high_lat_rule`, `quality`, `source`, `source_id`, and an optional `tz_note`.

## References

- Folkner, W. M., Williams, J. G., & Boggs, D. H. (2009). *The Planetary and Lunar Ephemeris DE 421*. JPL Interplanetary Network Progress Report 42-178.
- Rhodes, B. (2019). *Skyfield: High precision research-grade positions for planets and Earth satellites generator* (Astrophysics Source Code Library, ascl:1907.024).
- United Nations, Department of Economic and Social Affairs, Population Division (2025). *World Urbanization Prospects: The 2025 Revision*. Files F20 and F21. Licence CC BY 3.0 IGO.
- GeoNames. *cities15000 gazetteer extract*. https://www.geonames.org (CC BY 4.0).
- Islamic Network. *AlAdhan Prayer Times API*. https://aladhan.com/prayer-times-api and https://aladhan.com/calculation-methods.
- PrayTimes.org. *Prayer Times Calculation*. http://praytimes.org.
- IANA. *Time Zone Database*. https://www.iana.org/time-zones.
