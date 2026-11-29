# Brief for Claude research subagents: re-research of one problem country (ROADMAP step 3)

The phase F review found problems in this country's record. You redo jobs 1 (authority) and 2 (parameters) with a
deeper search, and replace the old answers. Repo root: `F:\Projects\world-prayer-methods`; work in `methods`.

First read `methods\prompts\agent_brief.md` completely: its rules, inputs, schemas and checks all apply, except
the budget and the output rules changed below.

## What to read before searching
- `methods\data\review\spot\<ISO2>.json`: the reviewer's issues and owner points. Fix every issue you can with
  evidence; an issue you cannot fix goes into `doubts`.
- `methods\data\countries\<ISO2>.json`: the current answer (`qwen`), and in `script_judgment.claims` the status of
  every claim (`verified`, `rejected` = quote not found in the page, `unreadable`). Do not repeat rejected quotes.
- The old answer files: `methods\data\runs\claude\authority\<ISO2>.json` and `...\params\<ISO2>.*.json`.

## Search
- Deep search: up to about 15 searches and 25 page fetches. Search in the country's own languages (Arabic,
  Bengali, Urdu, Hindi, French, Russian, Persian, Turkish, Kazakh, ... as fits), not only English.
- Goal, in order: (1) who actually publishes the official or most-followed daily prayer timetable; (2) the Fajr
  and Isha parameters that body states, and its Asr school, offsets (precaution minutes) and high-latitude rule,
  each with a verbatim quote from the body's own page or document; (3) a cached-friendly copy of its timetable
  (server-rendered page or PDF with dated rows and a place name), for the timetable comparison.
- A national body that publishes no method is still the authority: record it with null parameters and quote what
  it does publish. Never fill a value from an app, AlAdhan or PrayTimes as if it were the authority's.

## Ids (important: city answers refer to these ids)
- Keep the existing id for every body that is already in the answer (same organisation = same id), even if you
  change its scope, name or parameters.
- A new body gets the next unused id (if a1-a3 exist, the first new one is a4). Never give an old id to a
  different organisation. A body that turns out not to matter may be kept with a note in `doubts`.
- Scope: `national` when the body's own text (or an official source) says it serves the whole country.

## Outputs
Overwrite `methods\data\runs\claude\authority\<ISO2>.json` and write one
`methods\data\runs\claude\params\<ISO2>.<id>.json` for every authority in your new answer. Each must pass
`python methods\agent_check.py <file>`. Scratch files only under `methods\data\runs\claude\scratch\<your name>\`;
never run scripts you did not write.

## Final reply (short)
`ISO2 | authorities (id: short name, scope) | Fajr/Isha per authority | timetable URL found? | confidence | contested?`
then at most 4 lines: which review issues you fixed and which remain.
