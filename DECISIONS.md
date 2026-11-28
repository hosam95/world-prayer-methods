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
