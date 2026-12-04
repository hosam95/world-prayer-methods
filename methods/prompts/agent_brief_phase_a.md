# Brief: 0.3.0 phase A, standing x reproduction in code (D-038, D-039)

You are a careful Python engineer. Repo: `F:\Projects\world-prayer-methods` (work in `methods`).

Read first:
- `DECISIONS.md`, D-037 to D-039;
- `methods/data/review/plan_0.3.0.md`, phase A (your task);
- section 3 of `methods/data/review/methodology_review_2026-11-30.md` (the design);
- the code: `methods.py`, especially `fit_timetable`, `run_t1` and `timetable_check`; `checks.py`, especially
  `authority_tier` and `independent_domain`; `export.py`; `praycalc.py`;
- the data shapes in `data/countries/XX.json`, `data/timetables/*.json` and `data/cities/`.

## Do
Implement phase A steps 1-7 of the plan.
- Keep it minimal and in the existing style: stdlib only, small functions, plain docstrings.
- New grading functions go in `checks.py`. Fitting goes in `methods.py`, or in a new `fit.py` if that is
  cleaner.
- Add a `methods.py grade` subcommand that writes standing, reproduction and grade into each country's and city's
  judgment, next to the existing tier. Do not change the existing tier logic.
- The multi-row fit must:
  - accept rows from several cities;
  - fit one model (angles or an Isha interval, Asr school, small offsets, `seasonal[]` rules with date windows);
  - report residuals per prayer and month;
  - validate out of sample when two or more cities exist.

  Existing single-city timetable records must still load.
- Standing needs evidence types: sanction, operational, usage claim. Existing claims carry no such type. Add an
  optional claim field `evidence_kind` (`sanction`, `operational`, `usage`, `method`, `table`) and a fallback that
  infers nothing; missing evidence means a lower grade. Document the field in `prompts/params.md` for future
  agents.
- `export.py` adds `standing`, `reproduction`, `grade`, `model` and `timing_sources` (JSON), plus the matching CSV
  columns, and keeps every current field. Update the meta text.
- Tests: unit tests for each S, R and grade rule, for the multi-city fit (synthetic rows from `praycalc` with
  known angles must be recovered), and for a seasonal rule. Every existing test must still pass
  (`python -m unittest discover -s tests -q` from `methods`).
- Run `methods.py grade` on the current data and report the grade counts. Expect most cities at D or C, since
  no research has added sanction or operational evidence yet. Every current T1 city should be at least C.
  Explain any T1 city below B.
- Add a short README section on the grades. Write a DECISIONS.md entry D-040 that records any design choice you
  had to make beyond the plan.

## Rules
- Shell: Git Bash, `PYTHONIOENCODING=utf-8`, Python `/c/Python314/python`.
- No network fetches.
- Do not run `archive.py`; another job is writing `data/sources/archive/` now. Do not touch that folder.
- No git commands; the coordinator commits.
- Do not run scripts other agents wrote, except the repo's own pipeline (`methods.py`, `review.py`,
  `export.py`) and tests.
- Never decide religious points. Column-to-event mapping and printed precautions stay provisional and are
  marked so.

## Final reply (short)
- the files changed;
- the test count;
- grade counts before and after;
- at most 5 lines of design choices or problems.
