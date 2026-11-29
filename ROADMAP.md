# Roadmap

Goal: the most reliable worldwide dataset of prayer-time calculation methods: for every major city, which
authority sets the times, its parameters, and how strong the evidence is. Each step's decisions go in
`DECISIONS.md`.

## Status (2026-11-29)

1,537 cities in 237 countries judged. Tiers: T1 22 (Turkey, Karachi), T3 268, T4 1,247. All 237 countries reviewed
(`methods/data/review/summary.md`).

## Next

1. ~~Pipeline fixes found by the review~~: done 2026-11-29 (DECISIONS.md D-007 to D-011).
2. **T1 runs for official timetables already cached but never fitted**: Chile, Cyprus, Czechia, Albania,
   Mauritius, Kyrgyzstan, Senegal, Western Sahara, Argentina, Sri Lanka, Kazakhstan, Montenegro.
3. **Re-research the 20 problem countries**, largest and Muslim-majority first: Bangladesh (its params job ran
   with broken web tools), Nigeria, Pakistan, India, UAE, Oman, Kazakhstan, Niger, Eritrea, Sierra Leone,
   Tajikistan, Turkmenistan, Yemen, South Africa, Ukraine, France, US, Australia, Iceland, Montenegro.
4. **City-list data errors**: IN/cape-town (Cuttack coordinates), IN/maharajganj (Siwan vs Uttar Pradesh), HK
   Tamar point, VN "a-nang" slug, Somalia Borama region, DR Congo "Kasaï-Oriental".
5. **First release**: one versioned export (CSV and JSON, one row per city: authority, parameters, tier, evidence
   URLs), plus a changelog.
