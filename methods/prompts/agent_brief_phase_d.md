# Brief: phase D, divided countries (after 0.3.0)

You are a research subagent. Repo: `F:\Projects\world-prayer-methods` (work in `methods`). You get one country
`XX` where cities follow several timetable producers. The goal is not to choose one. Name every producer that
large numbers of mosques follow, and grade each one on its own: its standing (S) and its reproduction (R).

## Read first
- `methods/prompts/agent_brief_tables.md`. Its rules, file formats, tools, budget and final reply all apply,
  except where this brief differs.
- `methods/README.md`, the "Grades" section. Note `schedule_of` and the `timing_sources` grading of sources that
  research adds.
- `methods/data/review/plan_0.3.0.md`, "Later", phase D.
- Your country's records: `data/countries/XX.json`, `data/sources_timing/XX.json` and the city answers in
  `data/cities/XX/`.

## Differences from the tables brief
1. **Map the producers.** Search in the community's own languages, such as Urdu, Hindi, Arabic, Hausa or
   French: naqsha, nizam-ul-awqat, jantri, taqwim, imsakiya, lokaci. For each producer, record:
   - who computes the schedule;
   - which community or school follows it (Barelvi, Deobandi, Ahl-e-Hadith, Shia; Sunni or Shia endowment;
     Tijaniyya and so on);
   - its geographic reach.

   Record this as facts with quotes. Never rank the producers, and never say which one is correct.
2. **Sources.** Add each producer to `data/sources_timing/XX.json`. Use `imported_from: "research"`, a new id
   `sN`, a `type` (usually `scholarly_or_madhhab` or `community`), and a scope (`level` with `regions`,
   `cities` or `community`). Use the existing `aN` source when the city answers already name that producer.
3. **Evidence of following.** Find evidence that mosques follow a producer: a federation instructing its member
   mosques, a large mosque network that publishes the producer's times, or a news report on which timetable
   mosques use. These are `operational` or `usage` claims. A producer describing itself is not evidence.
4. **Tables.** Get each producer's own table, for its main city plus one far city where one exists, over 3 or
   more seasons. Get one table per producer before getting a second for any of them.
5. **Cities stay S4.** Do not edit city files. Shares of mosques are measured in phase E, not here.
6. **Budget.** About 30 searches and 45 fetches. Stop when the budget is spent and report what remains.

## Final reply (short)
- each producer: id, type, community, reach, the roles and kinds of its claims, and its table (cities, months,
  rows, fit, worst residual);
- the expected S and R for each producer;
- up to 4 open points.

- **AZ a1 (added 2026-12-10, D-052):** OCR, needing two readings, of qafqazislam.com teqvim/2026/Baki/11.jpg,
  Baki/12.jpg, Gence/11.jpg and Naxcivan/11.jpg, plus earlier months (the same path with other months and years).
  Each file is under 1 MB.

- **TN a2 (added 2026-12-10, D-053):** the Ministry of Religious Affairs (affaires-religieuses.tn) widget or API, and
  the imsakiya announcement actualites/282737257 (Google Drive PDFs; ask before downloading). The aim is to link a2
  to INM's tables, with schedule_of only if the Ministry's page says it publishes INM's times.

- **LY (added 2026-12-10, D-055):** awqaf.gov.ly's 22-city widget (Cloudflare; needs a browser fetch with the owner's
  OK). ifta.ly: a page that prints the year and city next to the API times. Benghazi Awqaf imsakiya images: OCR
  with two readings.

- **SD (added 2026-12-10):** no producer page was reachable from here. ministryawqaf.org has expired; meteosudan.sd
  has no prayer section; suna-sd.net returns 403; the Fiqh Academy has no site. A source page would need to come
  from the owner or a browser fetch. Qwen's notes are in the 2026-12-10 coordinator log.

- **SG (added 2026-12-11, D-059):** the MUIS islamic-calendar PDFs: a stated method, and any text saying mosques
  use the timetable. Find out why Asr runs 2 min early on 10 days in March 2026.
- **TM a5 (added 2026-12-11, D-063):** OCR, needing two readings, of the Ramadan suhoor/iftar images on
  turkmenportal.com/images/uploads/images/news/2023/03/15/ (Ashgabat, 732 KB; Dasoguz and three other velayats in
  the same folder). Also Wayback copies of the 404 atavatan-turkmenistan.com 2022 PDFs
  (wp-content/uploads/2022/03/ASGABAT-WE-AHAL-WELAYATY.pdf). The images do not name the issuer.
- **MK a1 (added 2026-12-11, D-064; D-094: the imsakije.jpg is done, but next fetch the Skopje Muftiate 2023 diary PDF myftiniashkup.mk/wp-content/uploads/2023/03/Ditari-im-i-Ramazanit.pdf, 2.0 MB):** OCR, needing two readings, of the BFI 2025 Imsakija image
  bfi.mk/wp-content/uploads/2025/03/imsakije.jpg (394 KB). Also look for the printed Takvim (2023 onward) and any
  public endpoint behind BFI's "Takvimi" app.
- **BN a1 (added 2026-12-11, D-062):** MORA's Taqwim 2026 PDF (19.7 MB; needs the owner's download approval):
  mora.gov.bn/wp-content/uploads/2026/11/TAQWIM-2026-%C2%A9PDI2025.pdf. It may state the method and its role.
- **AF a1 (added 2026-12-11, D-065):** OCR, needing two readings, of the ministry's permanent Kabul tables
  mohia.gov.af inline-images/1_2.jpg (Dari, 1.0 MB) and 2_2.jpg (Pashto, 0.7 MB). They are permanent tables for Kabul
  and its districts; the dates in them need a printed calendar key. A Ja'fari sehri/iftar page also exists
  (dr/اوقات-افطاری-و-سحری-جعفری).
- **SO a2 (added 2026-12-11, D-072):** the Somaliland ministry's 2025-03-04 gallery photos
  (govsomaliland.org/uploads/files/2025/03/2025-03-04-05-47-2*.jpg, 15 images, sizes unknown). They may show the
  Ramadan 2025 Hargeisa timetable; check the size first, then do two-reader OCR.
