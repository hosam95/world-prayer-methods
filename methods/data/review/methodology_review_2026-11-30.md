# Methodology review: who sets the times people actually pray by (2026-11-30)

Brief: `methods/prompts/agent_brief_methodology_review.md`. Reviewer: Claude subagent, independent of the
pipeline runs. Read: README.md, METHODOLOGY.md, DECISIONS.md (D-000 to D-037), ROADMAP.md,
`review_2026-11-30.md`, `owner_questions_2026-11-30.md`, `methods/README.md`, `checks.authority_tier`, the
agent briefs, and `city_certainty.csv` / `countries/PS.json` (read-only). About 45 web searches and 25 page reads
in Arabic, Turkish, Urdu, Malay/Indonesian, Bosnian and English. No project file other than this report was
changed. No scripts were run and git was not used.

Web pages are quoted briefly. Where a fact comes only from a search-engine summary and I did not read the page,
it is marked *(search summary, not read)*. Nothing in this report is a religious ruling. Where a question is fiqh
(which angle, which school, whether precaution minutes belong to the time), I only say what evidence would show
**what people follow**.

---

## 1. Findings from research

### 1.1 The pre-modern institution: the muwaqqit and his tables

- Prayer times were set by a mosque timekeeper. Wikipedia's *Dar al-Muwaqqit* article, which cites David A. King
  (EI2 "Mīḳāt", 1993; *Isis* 1983; King 1996 and 1998), says: "The main duty of the muwaqqit was timekeeping and
  the regulation of daily prayer times in mosques". It also says muwaqqit work is recorded in Syria and Egypt
  "up to the nineteenth century". https://en.wikipedia.org/wiki/Dar_al-Muwaqqit
- The muwaqqit's product was a **table**, often for one latitude, and it was used for a long time. Al-Khalili,
  muwaqqit of the Umayyad Mosque in Damascus around 1365, compiled timekeeping tables that, per King's studies,
  stayed in use in Damascus into the 19th century.
  https://muslimheritage.com/al-khalili-astronomy/ ; https://islamsci.mcgill.ca/RASI/BEA/Khalili_BEA.htm
- King's main study is *In Synchrony with the Heavens* (Brill, 2004-05). It covers the muezzin and the muwaqqit
  and draws on more than 500 manuscripts.
  https://blackwells.co.uk/bookshop/product/In-Synchrony-With-the-Heavens-by-David-A-King/9789004122338
- Morocco had the most visible version of the institution: *dar al-muwaqqit* rooms beside the Qarawiyyin (a
  water clock of 1317, a 14th-century observation tower).
  https://en.wikipedia.org/wiki/Dar_al-Muwaqqit
- In the Ottoman empire, muvakkithanes were run by the waqf of each mosque complex. Some muvakkits also prepared
  the yearly calendar and the Ramadan imsakiye. Their practical role declined with mechanical clocks in the 19th
  century. https://dergipark.org.tr/en/download/article-file/757725 ;
  https://www.milligazete.com.tr/saat-ve-takvimlerin-hesaplandigi-muvakkithaneler-kitap-oldu *(search summary)*
- **I found no evidence that any great-mosque muwaqqit office (al-Azhar, the Umayyad Mosque, al-Aqsa, the
  Qarawiyyin, the Zaytuna) issues the times a city follows today.** Searches in Arabic for current Moroccan and
  Tunisian muwaqqit posts found only heritage material (for example arrabita.ma on *'ilm al-tawqit*). Today the
  Zaytuna's Eid prayer time is listed beside other mosques in Tunis, and the daily times come from the INM
  (see 1.3). This is an absence of evidence, not proof. It is an open lead (section 5).

### 1.2 How the modern tables were made: the tradition was mostly absorbed into 20th-century bodies

| Country | Who produced the operative table, and since when | Source |
|---|---|---|
| Egypt | The Survey department, founded 1898 as مصلحة عموم المساحة. Its letter to Dar al-Ifta of 20 Dec 1935 already cites 19.5° for dawn. A 1981 committee of the Academy of Scientific Research (Survey, Helwan institute, Cairo University, al-Azhar's survey/astronomy department, Dar al-Ifta) checked the times. A sharia delegate made naked-eye observations Aug 1984 to Mar 1985. Fatwas of 1987 and 1997 upheld the Survey's times. Dar al-Ifta fatwa 4021 (20 Mar 2017) calls the Survey "the official Egyptian body responsible for issuing astronomical calendars" and says the current Fajr is "صحيحٌ قطعًا ويَجبُ الأخذُ به" (certainly correct and must be followed). | https://www.dar-alifta.org/ar/fatwa/details/13816 |
| Egypt (practice) | Awqaf's unified adhan (from 2019): one broadcast per governorate, received in mosques by a receiver. About 3,538 Greater Cairo mosques by Oct 2021 and about 4,352 later *(search summary)*. Dar al-Ifta fatwa 8777 allows it. | https://www.dar-alifta.org/ar/fatwa/details/24180/ ; https://m.akhbarelyom.com/news/newdetails/3533796/1/ |
| Turkey | Turkish calendars, Diyanet's included, carried the Ottoman 19° and temkin until 1982. From 1 Jan 1983 Diyanet uses 18° with smaller temkin. A Diyanet circular quoted by critics says: "1983 öncesi takvim ile yeni uygulama arasında sadece temkin farkı bulunmaktadır" (the only difference is temkin). The private Fazilet Takvimi still prints the older temkin times. | https://www.istiklal.com.tr/islam/namaz-vakitleriyle-34-yil-once-oynandi-873653h ; https://www.istiklal.com.tr/islam/namaz-vakitlerinde-temkin-nedir-fikhi-olcunun-onemi-1078437h (partisan sources; the change itself is not disputed) |
| Bosnia | The Islamic Community's Takvim, first issued for 1352-53 AH (1934). Publishers changed over time (Supreme Office, a bookshop 1943-48, the Ilmija association from 1951). The Rijaset has been the sole publisher since 1997. Times for other places are Sarajevo's plus a fixed local difference ("mjesna vremenska razlika"). | https://english.islamskazajednica.ba/9-documents/141-the-takvim ; https://islamskazajednica.ba/images/download/Takvim_2025.pdf |
| Kuwait | The Al-Ojairi (Al-Ajeery) calendar, made yearly by astronomer Saleh al-Ojairi since 1952. Wikipedia says a 2006 Cabinet decision made it the official calendar "with regard to calculating times" (its source is the publisher's own site). In 2022 the Al-Ojairi Observatory launched "the new electronic version of the official calendar of Kuwait", with prayer times per area. | https://en.wikipedia.org/wiki/Al_Ajeery_calendar ; https://kuwaittimes.com/al-aujairy-observatory-launches-kuwaiti-official-electronic-calendar |
| Qatar | The Qatari Calendar of Sheikh Abdullah bin Ibrahim al-Ansari (1951), now the Qatar Calendar House (a non-profit) and its 2026 Gulf Calendar app. The Awqaf ministry's research department issues the yearly Qatari desk calendar (72nd edition for 1448 AH), "prepared according to the solar timing of Doha". | https://qna.org.qa/en/News-Area/News/2026-9/21/qatar-calendar-house-launches-gulf-calendar-app-marking-its-75th-anniversary ; https://thepeninsulaqatar.com/article/17/05/2026/awqaf-ministry-issues-qatari-desk-calendar-for-1448-ah *(search summary)* |
| Saudi Arabia | Umm al-Qura: earlier date rules came from a Dhahran institute; KACST computes the calendar now. Its rules changed in 1392, 1420 and 1423 AH. PrayTimes says the Fajr angle was 19° before Dec 2008 and 18.5° after. | https://webspace.science.uu.nl/~gent0113/islam/ummalqura_rules.htm ; https://praytimes.org/wiki/Calculation_Methods |
| Indonesia | The 20° Subuh criterion goes back to scholars (Saadoeddin Djambek, after Syaikh Muhammad Thahir Jalaluddin) and was adopted by the ministry. One study says the value was carried over from earlier works rather than measured. Kemenag reaffirmed it on 1 Dec 2025, saying it was not decided unilaterally but by deliberation among falak experts. | https://www.detik.com/hikmah/khazanah/d-8239095/penjelasan-kemenag-soal-penetapan-waktu-subuh-di-indonesia ; journals listed in the search, e.g. https://journal3.uin-alauddin.ac.id/index.php/hisabuna/article/download/36971/18617 *(search summary)* |
| Palestine | A 1981 question from the Khatib of al-Aqsa to Egypt's Dar al-Ifta speaks of reviewing "التوقيت الدهري لمواقيت الصلاة المعمول به" (the perpetual timing in use) in Jerusalem, and asks whether Cairo's times plus a fixed difference could serve. Fatwa 8078 (3 Jan 1982) says no: Jerusalem's times must be computed for its own location. The Survey supplied Jerusalem tables for 1402 AH. Today the Grand Mufti, quoted by An-Najah, says the muezzins' calendar is approved by Dar al-Ifta and the Ministry and was drawn up by sharia committees with experts (in `countries/PS.json`). | https://www.dar-alifta.org/ar/fatwa/details/19755/ |
| Jordan | Iftaa' Board resolution 250 (28 Jan 2018): the Awqaf ministry issues a detailed yearly calendar for every part of the Kingdom, muezzins follow it, and it rests on committee studies. Whoever follows it "is on the safe side". | https://aliftaa.jo/decision-en/566/Resolution-No250-Performing-Obligatory-Prayers-According-to |
| Syria | 28 Feb 2025: the Awqaf ministry adopted the Muslim World League miqat after consulting the chief sharia judge and astronomers. It also checked calendar printers: "راجعنا مطابع التقويم لضمان دقة التواريخ المنشورة". On 6 Mar 2025 it made its own calendar the reference for prayer times. | https://sana.sy/uncategorized/2194359/ ; https://sana.sy/governorates/damascus/2195816/ |
| Pakistan | The federal Nizam-e-Salaat calendar for Islamabad (May 2015): Shia, Deobandi, Barelvi and Ahl-e-Hadith mosques pray at uniform times. In 2025 there were reports of unified azan for Islamabad-Rawalpindi and planned national legislation *(search summary)*. Dawat-e-Islami's Auqat-us-Salat department in Karachi prints per-city **26-year** naqshas with built-in margins: earliest Subh Sadiq and sunrise, latest Zuhr, Asr, Maghrib and Isha, plus allowances for city size, terrain and buildings. | https://thenews.com.pk/print/38412-govt-issues-nizam-e-salaat-calendar ; https://dawateislami.net/magazine/ur/al-ilm-noor/namaz-k-auqat-mein-farq ; https://dailyausaf.com/en/wp-json/wp/v2/posts/99054 |
| Malaysia | The national Muzakarah (MKI) adopted 18° for Subuh at its 116th meeting (Nov 2019). Each **state** fatwa committee implements it: Kedah accepted it on 27 Jan 2020, added 8 minutes to Subuh and Imsak, and applied it from 1 Rajab 1441 (25 Feb 2020). State mufti offices publish the zone tables (WP, Perak, Selangor, ...). | https://ifatwa.kedah.gov.my/wp-content/uploads/2022/08/1-PENENTUAN-AWAL-WAKTU-SOLAT-SUBUH-DI-NEGERI-KEDAH.pdf ; https://www.muftiwp.gov.my/images/falak/takwim/jadual-waktu-solat/Labuan/JADUAL-WAKTU-SOLAT-LBN-2025.pdf |
| Tunisia | The National Institute of Meteorology publishes the official Ramadan imsakiyas per governorate *(search summary)*. | https://www.tuniscope.com/ar/categorie/155/quotdien/157/horaire-priere |

**What this shows.** The owner's hypothesis holds in part:

- **True:** the operative table often comes from a body that is *not* the religious state authority, and it
  often predates it: a survey department (Egypt, since 1898), a calendar house (Kuwait 1952, Qatar 1951), the
  Islamic Community's Takvim (Bosnia, 1934), a scholar's criterion (Indonesia), a perpetual "dahri" table
  (Palestine). The religious authority then *sanctions* it by fatwa (Egypt 2017, Jordan 2018, Palestine), by
  cabinet decision (Kuwait 2006) or by administrative adoption (Syria 2025). It rarely states the angles.
- **Not quite:** in nearly every country examined, the living producer today is a 20th-century body (state,
  state-chartered, or endorsed by the state), not a mosque muwaqqit. The continuity with the old tradition lies
  in the *values* the tables carry (19°/19.5°, temkin, per-city fixed differences, perpetual tables), not in the
  institutions.
- **Methods change.** Turkey 1983, Saudi Arabia 2008, Malaysia 2019/2020, Indonesia (Muhammadiyah) Dec 2020,
  Syria 2025, Bangladesh 2025 (D-033). A record without validity dates will silently go stale.

### 1.3 Non-state producers that people follow today

- **Madhhab and organisational tables.** Dawat-e-Islami's naqshas (Barelvi, Pakistan and South Asia). Banuri
  Town (Deobandi, Karachi). Sistani's office per-city tables (Shia, Iraq; D-036). Muhammadiyah in Indonesia:
  its Tarjih council moved Subuh from -20° to -18° (Munas XXXI, Dec 2020). It told every level of the
  organisation to follow, and a 2025 study of Gowa mosques found most Muhammadiyah mosques apply it. It
  launched a multi-year "jadwal waktu salat abadi" (perpetual schedule) on 20 Dec 2021, while Kemenag keeps
  -20° and urges the public to use its schedule.
  https://kumparan.com/kumparannews/muhammadiyah-koreksi-waktu-subuh-18-derajat-kemenag-tak-ada-perubahan-1upAzcWNjTC ;
  https://web.suaramuhammadiyah.id/2021/12/20/peluncuran-jadwal-waktu-salat-abadi *(search summary)* ;
  https://garuda.kemdiktisaintek.go.id/documents/detail/5075283 *(search summary)*
- **Private almanacs.** Turkey's Fazilet Takvimi keeps the pre-1983 temkin times. Its readership is a minority,
  but a known one.
- **Mosque-level timetables (minority countries).** Mawaqit shows each mosque's times "as set by the imam",
  either computed or from an annual calendar the mosque uploads, for thousands of mosques.
  https://apps.apple.com/us/app/id1460522683 . Single centres publish their own monthly tables (e.g. OXCIS
  Oxford, https://www.oxcis.ac.uk/sites/default/files/inline-files/Ramadan.pdf). Moonsighting.com's seasonal
  method is a curve fit to observations, not an angle.
  https://moonsighting.com/how-we.html
- **Precaution minutes are part of the printed product.** Dawat-e-Islami's tables print the earliest or latest
  time over 26 years plus margins. Banuri says a few minutes of precaution are needed (review I5). Kedah
  adds 8 minutes. Indonesia's Depag used 2 minutes of ihtiyat (journal sources, search summary). None of these
  is "an angle".

### 1.4 The science does not pin the angle down

- NRIAG naked-eye campaigns put dawn at about 14.7° in Egypt (range 12.0-15.1°). Later studies found 14.61° in
  Sinai, 13.67° in Assiut (2016) and about 13.5° in Tobruk (2021). Semeida and Hassan (2018) argue that the
  angle in use marks pseudo-dawn (zodiacal light). https://nriag.journals.ekb.eg/article_453025.html ;
  https://doaj.org/article/e5dd3ac5f92241bc955b3165708315bd
- Dar al-Ifta's 2017 fatwa rejects 14.7° as an anomaly that breaks with long-standing practice and holds
  18-19.5° as valid (fatwa 13816 above).
- Malaysian DSLR work proposes about -17.0° (individual values -14.5 to -18.5).
  https://www.ukm.my/jsm/english_journals/vol47num11_2018/vol47num11_2018pg2877-2885.htm ; dark-sky
  photometry gives about -19.7° (https://ejournal.uinmybatusangkar.ac.id/ojs/index.php/jisrah/article/view/13701/4375,
  search summary). Indonesia's Kemenag cites -19° to -20° from its own camera and photometry campaigns.
- Saudi observation programmes (Burmah 1426 AH, supported by KACST; Qassim 1431-33 AH) question Umm al-Qura's
  Fajr. https://astronomycenter.net/pdf/almisnid_2012.pdf *(search summary)*. ICOP (Odeh) ran a global Fajr/Isha
  campaign in 2009. https://www.aljazeera.net/misc/2009/7/27/حملة-عالمية-لتحري-الفجر-والعشاء
- Consequence for the method: **the angle is a contested convention**. What is not contested, at least for a
  given place and year, is the table the mosques use. The dataset should record which table that is, not who
  is right about the angle. This also keeps the project out of fiqh.

### 1.5 Fatwas say people follow the calendar, not the angle

- Islamqa (Urdu, 71367) says printed calendars and charts make prayer times easy, and the mosque adhan signals
  the time. It warns that calendars can be wrong, especially for Fajr. https://islamqa.info/ur/answers/71367
- Dawat-e-Islami says praying or fasting by either their app or their printed naqsha is valid. Its naqshas
  are the reference that Madani Channel follows (link above).
- Jordan's Iftaa' Board (2018), Egypt's Dar al-Ifta (2017) and the Palestinian Grand Mufti all authorise **a
  calendar**, not an angle.

---

## 2. Assessment of the current method

### What holds

- **Provenance discipline.** URL, verbatim quote, machine check, archive, hashes, decisions log. This is
  rare and worth keeping unchanged.
- **Separating fiqh from evidence** (D-000a, the standing limit). Section 1.4 shows how necessary this is.
- **D-037's honesty fix.** Values that only apps state must never be shown as "stated by the authority". The
  split `stated_primary / stated_secondary / filled / unsourced` is right and should stay.
- **D-032's direction.** An authority's own timetable outranks secondary claims. This rule is the seed of the
  revision proposed below.
- **Fits as evidence** (`fit_timetable`, `timetable_fits.md`). This is the right tool, applied too timidly.

### What does not hold

1. **The gold standard measures the wrong thing.** T1/T2 need the authority to *state* Fajr/Isha values in
   text. Section 1 shows that authorities almost never do: they publish and sanction a **table**. Egypt's
   Survey, Jordan's ministry, Palestine's calendar, Syria's calendar, Kuwait's Ojairi, Qatar's calendar, Bangladesh,
   Oman, the UAE and Pakistan's naqshas all state no angle or state it only in passing. So the tier rewards the
   rare authority that writes a press release (Diyanet, Rijaset, Banuri) and punishes the common case. 1,326 of
   1,537 cities (86%) are T4, and in the Arab world many of them are T4 *with a well-known, sanctioned, followed
   table*. For an app that must fire an event when the adhan sounds, a reproduced official table is better
   evidence than a sentence stating an angle. Diyanet's own sentence (18°/17°) does not reproduce its table
   without the temkin minutes, so the sentence alone was never enough.
2. **D-037 demoted the best cases for the app's purpose.** Indonesia, Saudi Arabia and Morocco (59 cities)
   have the authority's own data file reproduced within 2 minutes. D-037 was right that the *numbers* are not
   the authority's words. It was wrong to make that the tier gate. The table is the authority's words, in the
   form the authority chose. The angles are only our model of it.
3. **D-014/D-000c ("fits are never parameters") conflates two claims.** "The authority states 19°" is one
   claim. "19° plus these offsets regenerates the authority's table to ±1 min over a year" is another. The
   second can be checked mechanically and does not need the authority to say it. It should be a first-class
   field (a *reproduction model*) that is never labelled "stated".
4. **The authority model has one slot.** "Who sets the times" is really four roles that can belong to different
   bodies:
   - *sanctioning*: Dar al-Ifta, Jordan's Iftaa' Board, the Kuwaiti Cabinet;
   - *computing*: the Survey, KACST, INM, the Geophysics Institute, Ojairi;
   - *publishing*: the Awqaf website, the desk calendar, an app;
   - *followed in practice*: the unified adhan, the muezzins' calendar, mosque boards.

   The pipeline scores whichever body the agent named, so Egypt's evidence ended up split between a1 (Survey)
   and a2 (Dar al-Ifta) (review I7).
5. **"Most followed" has no evidence type.** The schema records usage claims, but the tier never asks for
   them. Operational evidence (unified adhan systems, muezzin instructions, state TV/radio, mosque boards)
   is stronger than any statement of angles and is not collected systematically.
6. **T4 is one bucket for very different states.** It holds "nobody publishes anything", "the authority is
   clear but its table is a PDF or image", "the table exists and is reproduced but nobody states an angle",
   "divided city" and "contested value". These need different next steps, and the app needs different fallbacks.
7. **Validation is thin and undated.** One city, one month (review I6). There is no `valid_from`, though
   methods change (1.2). There is no seasonal dimension (Ramadan Isha; Muhammadiyah-style multi-year tables).
8. **The event set is assumed.** Six events with fixed names. Real tables have Imsak and Fajr columns (Kosovo,
   Mauritius), Shia tables with Maghrib at about 4° and midnight but no Asr or Isha (Iran, Sistani), and
   latest-time margins (Dawat-e-Islami). The column-to-event mapping is an owner rule, never an extraction
   detail.
9. **Independence is judged by domain, not by lineage.** Two domains that copy one table are one source. An app
   that ships the official table (KW, BD) is a copy of primary data, not "secondary evidence of an angle".
   Independence should follow where the times came from.

---

## 3. Proposed methodology

### 3.1 The unit of record: a *timing source*, with roles

A **timing source** is one schedule that someone publishes for a place: a yearly table, a perpetual table, a data
file or API, a unified-adhan broadcast, or a printed naqsha. Each city record lists one or more timing sources,
and each source names bodies by role:

| Role | Meaning | Examples |
|---|---|---|
| `sanctions` | declares the table binding or correct | Dar al-Ifta (EG), Iftaa' Board (JO), Grand Mufti and Ministry (PS), Kuwaiti Cabinet 2006, MKI and state fatwa committees (MY) |
| `computes` | produces the times | Egyptian Survey, KACST, INM (TN), Univ. of Tehran Geophysics Institute, Al-Ojairi Observatory, Qatar Calendar House, Dawat-e-Islami Auqat-us-Salat, Muhammadiyah Tarjih |
| `publishes` | distributes the table | Awqaf sites and apps, desk calendars, newspapers' imsakiyas, Mawaqit |
| `followed_by` | whose adhan or iqama uses it | Awqaf unified adhan (Cairo), all Diyanet mosques, KRG centralised adhan, Muhammadiyah mosques, a sampled set of mosques |

**Authority types** (`computes` and `sanctions` bodies are typed): `state_religious`, `state_technical`
(survey, met office, observatory, university institute under mandate), `chartered_traditional` (a calendar
house or Islamic Community with official or customary standing: Ojairi, Qatar Calendar House, Bosnia's
Rijaset), `scholarly_or_madhhab` (marja office, Dar al-Ulum, Tarjih council, Barelvi or Deobandi
department), `community` (mosque federation, single centre), `convention` (a named method with no body: MWL,
ISNA, Leva).

### 3.2 What to record per timing source

- **The table itself**, as evidence: dated rows with every printed column and its own label (Imsak, Fajr,
  Shuruq, Dhuhr, Asr I or II, Maghrib, Isha, midnight...), the place printed, the year, and the source URL and
  hash. Store it locally like the cached pages (D-003). Publish it only if the owner decides licensing allows
  (section 5). A perpetual or dahri table gets the flag `perpetual: true` and the stated cycle (for example
  Dawat-e-Islami: 26 years; Muhammadiyah: a 4-year cycle).
- **The column-to-event map**: which printed column is each app event. This is an owner rule per tradition, and
  it is recorded, never inferred.
- **The reproduction model**: the parameters that regenerate the table:
  - angles or intervals, Asr rule, per-prayer offsets (temkin, ihtiyat), elevation, rounding;
  - seasonal rules (`seasonal[]`: Ramadan Isha +120, summer rules), with **validity windows**;
  - the high-latitude rule (or none);
  - for Bosnia-style tables, per-place fixed differences from a base city.

  Each value carries provenance `stated_by_computer | stated_by_sanctioner | stated_secondary | fitted`. A fitted
  value is never shown as stated (the D-037 honesty rule stays), but it is a legitimate value.
- **Residuals**: worst and mean difference per prayer and per month, at each validated city.
- **Stated method** (optional): what the computing or sanctioning body says in words, with quotes, kept apart
  from the model. When the stated method and the fit disagree beyond tolerance, raise a flag. Do not tier it down.
- **Practice evidence** (`followed_by`), with its type (3.4).
- **Validity**: `valid_from`, `valid_to`, `superseded_by`. Examples: Diyanet before and after 1983, Umm al-Qura
  Fajr before and after Dec 2008, Kedah from 25 Feb 2020, Syria from Feb/Mar 2025.

### 3.3 Two axes instead of one tier

Report two grades per city, and a combined label for convenience.

**Standing (S): is this the schedule people in this city follow?**

| | Rule |
|---|---|
| S1 | The source is sanctioned by a `state_religious` or recognised body for the city (decree, cabinet decision, fatwa or resolution naming the calendar) **and** there is operational practice evidence (unified adhan, an instruction to muezzins, state-run mosques, or a mosque sample that matches) |
| S2 | Either sanction or operational evidence, plus a usage claim from an independent source |
| S3 | A plausible producer with only self-description or reputation (one usage claim) |
| S4 | No identified source, or several sources followed with no measure of their shares (a divided city, recorded with each source and any evidence of shares) |

**Reproduction (R): can we regenerate that schedule for any date?**

| | Rule |
|---|---|
| R1 | The model regenerates the source's own table within ±1 min (±2 where the table rounds or truncates) at ≥2 cities × ≥3 seasons, Ramadan included where a seasonal rule exists, with residuals explained |
| R2 | Same, at one city, over several months |
| R3 | A stated method only, not checked against the table; or a one-month fit |
| R4 | No usable model; the table exists only as images or PDF (record that it exists, and where) |

Combined label for the release (example): **A** = S1-S2 and R1-R2; **B** = S1-S2 and R3, or S3 and R1-R2;
**C** = S3 and R3, or S1-S3 and R4; **D** = S4. The old T1-T4 and D-037's `stated_primary` stay as columns for
continuity, but the release's headline is S/R.

Why: the app's error has two independent causes. One is the wrong schedule (standing). The other is the right
schedule computed wrongly (reproduction). One tier hid both.

### 3.4 Evidence of "most followed"

Ranked, strongest first:

1. **Operational**: a unified-adhan system (Cairo since 2019, the KRG, Islamabad), state employment of
   imams and muezzins with an instruction to follow the calendar (Diyanet, Jordan's 2018 resolution), state
   TV/radio adhan.
2. **Mosque sample**: for each city, the times shown by N mosques (Mawaqit pages, mosque websites, photos of
   printed boards from the mosque's own site), matched to candidate sources by residuals. N = 5 is a practical
   minimum for large cities. Share = matches / N. This is the only evidence that works in minority countries and
   divided cities.
3. **Sanction**: a fatwa, decree or cabinet decision naming the calendar.
4. **Testimony**: a fatwa or news report saying muezzins follow X (Palestine).
5. **Reputation**: academic or news description.

A body's own claim to be "official" counts as 4 at most. Never use download counts or app popularity.

### 3.5 Source types: what counts as primary

- **Primary** = the `computes` body's own publication (Survey almanac, KACST data, Takvim PDF, Ojairi app/API,
  Qatar Calendar House, Dawat-e-Islami naqsha, a mosque's own board for that mosque) **or** the `sanctions`
  body's own text. A state ministry republishing a calendar house's table is primary for *sanction and
  publication*, not for *computation*.
- **A faithful copy** (an app or newspaper that reproduces the official table) is a *copy*, not secondary
  evidence. It is usable for reproduction when it matches a primary row sample at ≥5 dates. It is never
  independent corroboration.
- **Independence** is judged by **lineage** (which `computes` body the times come from), not by domain. Two
  sources are independent only if they do not derive from the same computation. An observation study, a
  different producer or a mosque sample are independent; a second domain of the same body is not (this
  supersedes D-034's "body's second domain").

### 3.6 Research steps per country

1. **Map producers.** List every `computes` body, active and historical, with dates (calendar houses, survey or
   met institutes, Islamic Community, madhhab departments, mosque timetables abroad). Search in the local
   languages for: تقويم, إمساكية, رزنامة, التوقيت الدهري, naqsha/jantri/nizam-ul-auqat, takvim/imsakiye,
   jadwal salat, vaktija, horaires. The **Ramadan imsakiya** is the most widely published official table in
   Muslim-majority countries and should be searched first.
2. **Map sanctions.** Find the fatwas, resolutions and decrees that name a calendar.
3. **Get the table.** Use plain HTTP first, then archived copies. If the only copy is a PDF or image, OCR it,
   keep the image, and have two independent agents transcribe ≥14 dated rows. Accept them only where they agree
   (this replaces "plain HTTP or nothing" for tables only).
4. **Fit and validate**: two cities (largest plus one far in latitude or longitude) × three seasons, Ramadan
   included. Record the residuals.
5. **Practice.** Collect operational evidence. Otherwise sample N mosques per large city and match them to
   sources.
6. **Stated method.** Quote it where it exists (as now). Flag a mismatch with the fit.
7. **Validity.** Record when the source last changed and what it replaced.
8. **Owner items.** Column mapping, precautions in the table versus stated separately, the seasonal rules, and
   the divided cities go to `OWNER_QUESTIONS.md`.

### 3.7 Trade-offs

- **Gains:** most Muslim-majority countries can reach a usable grade without a sentence of angles. The grade
  measures what the app needs. Seasonal rules and precautions become data, not doubts. Divided cities get
  shares instead of one name.
- **Costs:** storing tables raises licensing questions. OCR and double transcription cost more agent time than
  quote checks. Fits can overfit (more parameters than the data constrain), so the model should be minimal and
  validated out of sample, and offsets should stay small. A mosque sample is labour-intensive and goes stale.
- **Risk:** fitting a model can look like deciding the method. It is not, as long as the model is labelled a
  description of the table and the table, chosen by standing evidence, stays the reference. That keeps D-000a
  intact.
- **Compatibility:** all current claims, quotes and tiers stay as columns. D-037's provenance split carries
  over to the `stated_*` vs `fitted` provenance.

### 3.8 Coverage strategy for the 1,326 T4 cities

Countries are ordered by how many cities a realistic source would move:

- **Sanctioned table known, not yet read:**
  - Palestine (11, the approved perpetual calendar);
  - Syria (10, the ministry calendar of 2025);
  - Jordan (10 now T3, the 17.9 MB PDF: ask the owner to fetch it);
  - Qatar (6, the Calendar House or Awqaf desk calendar);
  - Kuwait (4, Ojairi);
  - UAE (10, the Awqaf data the app serves);
  - Bangladesh (17, Islamic Foundation district schedules);
  - Oman (10, its own tables already fit);
  - Algeria (10, a CRAAG/ministry table);
  - Iraq-Kurdistan (KRG centralised adhan).

  This is about 100 cities, mostly by step 3 (OCR allowed) plus step 4.
- **Organisational tables in divided countries:**
  - Pakistan (31): Nizam-e-Salaat Islamabad, Dawat-e-Islami per-city naqshas, Banuri and Deobandi tables,
    Shia jantris. Each becomes a timing source with practice shares.
  - India (172): the same producers (Dawat-e-Islami, Deoband-affiliated, Samastha, Imarat Shariah, Jama Masjid
    Srinagar).
  - Iraq federal (16): Sistani tables and the Sunni Endowment.
  - Nigeria (38): Abuja National Mosque, NSCIA.
  - Indonesia: Kemenag versus Muhammadiyah.

  These reach S4 with named sources and shares, or S2 where one source dominates. They are more honest than a
  single T4 or T3.
- **Minority countries** (Europe, the Americas, Australia, East Asia: the bulk of T4): a Mawaqit and
  mosque-website sample per city. Many cities will show one dominant convention or federation (Diyanet
  mosques, Moroccan ministry-aligned mosques, Wifaqul Ulama in the UK). This is the only route that moves them,
  and it measures practice directly.
- **Truly silent countries**: record S4 R4 with the AlAdhan default labelled as a fallback. Whether to use it is
  an owner policy (existing question 7).

---

## 4. Impact by country (current to expected under the proposal)

| Country | Now | Under the proposal | What it takes |
|---|---|---|---|
| **Egypt** | T3 (21), Survey 19.5/17.5 resting on secondary text; Dar al-Ifta split off as a2 | One timing source: computes = Survey, sanctions = Dar al-Ifta (fatwas 4021/2017 and earlier), followed_by = Awqaf unified adhan. **S1**, R2 already (Cairo table fit 19.5/17.5, 0 offsets) → **A** after a second city and season | A Survey or Dar al-Ifta table for Alexandria or Aswan in another season; unified-adhan citation |
| **Syria** | T4 (10), no stated method | computes/sanctions = Awqaf (2025 MWL adoption, calendar made the reference). **S1-S2**; R once the calendar is read. `valid_from` 2025-02/03; earlier calendars recorded as superseded | The ministry calendar (Telegram/PDF); check whether it really is 18/17 or adds minutes |
| **Palestine** | T4 (11) | sanctions = Dar al-Ifta and the Ministry (the An-Najah quote), computes = the "dahri" calendar's committees. **S2**, R4 until a copy is found. Jerusalem: two candidate sources (Palestinian calendar, Jordanian Waqf), divided → S4 with both | One printed copy of the perpetual calendar (mosque boards, Ramadan imsakiyas of pal-wakf.ps, the archive); the 1982 fatwa shows Jerusalem tables once came from Egypt's Survey |
| **Jordan** | T3 (10), 18/18 from apps | sanctions = Iftaa' Board res. 250/2018, computes and publishes = the ministry, followed_by = muezzins (same resolution). **S1**; R from the annual PDF | Owner approval for the 17.9 MB fetch |
| **Iraq** | T4 (16), split | KRG cities: centralised adhan → S1. Federal cities: Sistani tables (Shia mosques) and Sunni Endowment (unknown), divided → S4 with sources; a Sistani table can be R1 for its events once the owner sets the column map (no Asr/Isha columns) | Owner: the event map for Shia tables; Sunni Endowment table |
| **Morocco** | T3 (10), ministry data file reproduced | computes and publishes = Habous ministry. **S1** (ministry-run mosques; need the operational citation), **R2 → R1** with a second city and season. → **A**. The bladi.net offsets become `fitted`, which removes the circularity of review C1 | A second city and season from the same `horaires-YYYY-MM.js` |
| **Saudi Arabia** | T3 (8) + split T4 (2) | computes = KACST (Umm al-Qura), followed by Ministry of Islamic Affairs mosques. **S1**, R2 → R1 with a Ramadan month (the +120 seasonal rule recorded as data). Fajr `valid_from` Dec 2008. Dammam and Al-Ahsa: divided (Shia), S4 with sources | A Ramadan month of KACST data; the ministry's adhan instruction |
| **Turkey** | T1 (21) | Unchanged in substance: **A** (S1 via state-run mosques, R1 already). Add Fazilet Takvimi as a recorded alternative source (temkin, pre-1983 lineage) with no share claim | Nothing urgent; owner may want the Fazilet alternative listed |
| **Pakistan** | T1 Karachi, T4 31 | Several sources per city: Nizam-e-Salaat (Islamabad, federal, S1 there), Dawat-e-Islami naqshas (per city, 26-year, with built-in margins), Deobandi tables (Banuri), Shia jantris. Most cities S4 with shares from a mosque sample. Islamabad and Rawalpindi may reach S1 | Fetch the naqshas; sample mosques; owner: whether built-in margins are part of the time |
| **Indonesia** | T3 (41), Kemenag data reproduced | Two sources: Kemenag (-20°, sanctioned, S1 for the state) and Muhammadiyah (-18°, its own perpetual schedule, followed by its mosques). Kemenag **R1** after a second city and season (elevation corrections). The city record shows both. Which to default is an owner choice | Kemenag SIHAT for Bandung or Surabaya; Muhammadiyah's schedule; evidence of mosque shares |
| **Malaysia** | T3 (11), JAKIM 18/18 | computes and sanctions per **state** (fatwa committees, state mufti zone tables: Kedah +8 min from 2020). City records point at the state table, not JAKIM. S1, R from the state PDFs | State zone PDFs (WP, Selangor, Perak, Kedah, Johor...) |
| **Kuwait / Qatar** | T3 (4) / T4 (6) | Kuwait: computes = Ojairi, official status (2006 cabinet decision; a primary text is still needed). Qatar: Qatar Calendar House or the Awqaf desk calendar. Both S1-S2 once read | The Ojairi API or app data; the Qatar desk calendar |

Expected effect: about 110-140 cities in sanctioned-table countries move from T4 (or a weak T3) to A/B. Divided
countries (PK, IN, IQ, NG, LB) gain named sources and evidence of shares instead of a single T4. Minority countries
move only through mosque sampling, which is the largest and slowest part.

---

## 5. Open questions for the owner

Evidence policy (approval, not fiqh):

1. Adopt **standing × reproduction** (S/R) as the headline grade, keeping T1-T4 and `stated_*` as columns?
2. May a **fitted reproduction model** (labelled `fitted`, never "stated") be the values the app uses where the
   followed table is reproduced within tolerance? This supersedes D-000c/D-014 for that field only.
3. May tables that exist only as **PDF or images** enter by OCR plus two independent transcriptions?
4. **Licensing**: keep official tables local only (like cached pages), or publish them (as facts) where the
   terms allow? Database rights differ by jurisdiction.
5. **Mosque sampling**: approve Mawaqit and mosque-website sampling (N mosques per city) as practice evidence,
   with a politeness budget like the AlAdhan sampler?
6. **Tolerance**: ±1 min (±2 where tables round) at ≥2 cities × ≥3 seasons for R1?
7. **Validity dates**: record superseded sources (pre-1983 Turkey, pre-2008 Umm al-Qura, pre-2020 Kedah,
   pre-2025 Syria) as history only, or also as alternatives?
8. Jordan's 17.9 MB PDF and similar large official files: fetch?

Religious rulings (the owner decides; the dataset only records):

9. **Column-to-event mapping** per tradition: Imsak versus Fajr (Kosovo, Mauritius, Indonesia), Shia tables
   (Maghrib at about 4°, midnight, no Asr/Isha columns), "latest-time" margins in Dawat-e-Islami naqshas.
10. **Precautions printed in the table** (Dawat-e-Islami margins, Kedah +8, Indonesia +2, temkin): are they the
    event time? The proposal records the table as printed and keeps stated-but-unapplied precautions apart.
11. **Default source in divided cities** (Indonesia Kemenag or Muhammadiyah; Pakistan by sect; Iraq federal;
    Jerusalem; Turkey Diyanet or Fazilet): pick by observed share, by state sanction, or let the app user choose?
12. Whether app defaults (AlAdhan) may stand in for S4 R4 cities (existing question 7).

Research leads not settled here:

- Whether any great-mosque muwaqqit office (al-Azhar, Umayyad, al-Aqsa, Qarawiyyin, Zaytuna) still issues tables.
  None found. A targeted search, or a letter to each mosque's administration, would settle it.
- A primary text for Kuwait's 2006 cabinet decision (the only source is the publisher's site).
- The origin of Morocco's ministry tables (a timekeeping unit inside the ministry? none found online).
- Hijazi pre-Umm al-Qura practice (sunset-based "ghurubi" clock time) was not found in sources. It is not used here.
