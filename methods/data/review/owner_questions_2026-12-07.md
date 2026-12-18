# Open questions for the owner (2026-12-07, release 0.3.0)

New since `owner_questions_2026-11-30.md` (which stays open). They come from the table research of phases B and C
(D-041, D-042). Claude decides none of them. Until they are answered, the tables are recorded as printed and the
release marks these points *provisional*.

## Religious rulings

### Which printed column is the prayer time
1. **Turkey (Diyanet).** Outside Ramadan, mosques give the Fajr adhan about one hour before sunrise. The table
   prints İmsak, which is earlier. Is Fajr the printed İmsak or the adhan time?
2. **Gaza (ministry).** The table prints two Fajr columns, a first and a second adhan. Which one is Fajr?
3. **Bangladesh (Islamic Foundation).** The Ramadan tables print the end of Sehri, taken at the district's eastern
   edge, and the Fajr adhan, taken at its western edge. Which is Fajr? Should a district table apply to a city
   inside the district?
4. **Algeria (ministry).** Some calendars print a first adhan before Fajr. Which column is Fajr?

### Precaution minutes printed into the times
These minutes are recorded as printed. Should the dataset keep them as part of the method, or give base times
with the precaution listed separately?

5. **Oman:** +5 min on Dhuhr, Asr and Maghrib.
6. **Algeria:** margins of +1 to +4 min.
7. **Syria (2026 calendar):** Maghrib +2 min.
8. **Qatar (Calendar House):** a Maghrib margin. Qatar's Awqaf widget is also 1 min earlier than the Calendar
   House on Dhuhr and Asr.
9. **Indonesia (Kemenag):** its stated 2-minute ihtiyat.
10. **Malaysia (JAKIM):** its precaution minutes.
11. **UAE:** a high-rise correction (earlier Fajr and later Maghrib on upper floors). Should the dataset carry it?

### Which source is the default
12. **Indonesia:** Kemenag, or Muhammadiyah for its followers?
13. **UAE:** do the Sheikh Zayed Grand Mosque Centre's Abu Dhabi tables stand for the federal Awqaf's times?
14. **Malaysia, Kelantan:** JAKIM's Kelantan zone puts Isha 2–3 min earlier (17.1° against 18.1° elsewhere). Is
    this Kelantan's own rule?

### Data the owner may know
15. **Bosnia (Takvim):** south of Sarajevo (Trebinje, Mostar, Neum), the printed local differences have the
    opposite sign to the astronomy. Are they a printing error, or meant?
16. **Iraq (KRG):** in Ramadan, Isha's iqama is delayed 15–20 min after the adhan. This is not recorded, because
    the iqama is not the adhan time. Agreed?

## Downloads (each needs your approval; none were fetched)
17. **UAE, SZGMC 1446 calendar:** 13.7 MB. It adds Al Ain as a second UAE city. Other SZGMC files are 16–45 MB.
18. **Qatar, Calendar House PDFs:** 130 MB and 168 MB.
19. **Jordan, annual calendar PDF:** 17.9 MB (already asked).
20. **Kuwait, ministry app package:** for its table data.
21. **Mosque sampling** (phase E, and the shares in divided cities in phase D): a bulk fetch.

## Sources a script cannot read
22. **Iraq (KRG ministry):** its table appears only as images on social media, and gov.krd refuses scripts (403).
    Someone who can reach the ministry's Ramadan imsakiya images could supply them for OCR.
23. **UAE (Awqaf, IACAD):** their times sit behind form posts and keyed APIs. Is an enquiry to them acceptable?

## Added by phase D (D-044)
24. **Pakistan, Banuri Town:** the table prints zawal, not Dhuhr, and Banuri's fatwa puts Dhuhr 5 min after
    zawal. Should Dhuhr be zawal + 5?
25. **Pakistan and India, Dawat-e-Islami:** the pages print both Hanafi and Shafi Asr and Isha columns. Only the
    Hanafi pair is fitted. Is that right?
26. **Lebanon:** al-Manar's Maghrib is about 19–20 min after sunset (a sun angle of 4.5°). Fadlallah's office
    prints a separate "redness gone" column. Which column is Maghrib for each?
27. **Nigeria:** Astro-Qiblah sets Isha at sunset + 65 min; the Abuja National Mosque uses about 17.5°.
28. **India, Samastha Kerala:** "Subhi" is taken as Fajr and the plain "Asr" column as Asr; the Hanafi Asr column
    is not fitted. Is this mapping right?

29. **Uzbekistan (D-048).** The Muslim Board's Tashkent header fits Fajr 15.5 and Isha 15.1 (Hanafi Asr) through
    mid-2026, but 3 dated rows from July, September and December 2026 differ by 3-5 min. Is there an
    announcement of a changed method? If you know of one, we can set `valid_from` and grade the new method.

30. **Kazakhstan (D-049).** The Muftiate's API prints "imsak" about 10 min after "fajr" (Almaty, 1 Jan 2026: fajr
    05:59, imsak 06:09). We record both as printed and fit "fajr". Which column marks the start of Fajr prayer
    in Kazakh practice, and should Imsak be modelled separately?

31. **Kyrgyzstan (D-050).** The Muftiate's Maghrib is always sunset + 7 min. We model it as a printed offset.
    Is it a stated precaution (ihtiyat) of the Muftiate, and should the dataset show it as such?

32. **Tunisia (D-053).** INM prints each time as "ابتداء من" ("starting from"). The fit shows Dhuhr +7 and Maghrib
    +3 min. Are these stated precautions of the Ministry or the Mufti? We record them as fitted offsets.

33. **Tajikistan (D-054).** The Council of Ulema's Dushanbe table has Zuhr 12:40 every day, Isha = Maghrib + 90 min,
    and Fajr and Asr times that drift 7-25 min against astronomy. Is this a congregation (jamaat) schedule rather
    than prayer-time starts? If so, should the dataset model it as a separate kind of table?

34. **Kosovo (D-056).** BIK's Takvim states it is "prepared and approved by the Presidency" of the Islamic Community
    and is an official document for religious practice. Should a national Islamic community's approval of its own
    calendar count as sanction (S1-S2)? This also bears on the Muftiates of KZ, KG and UZ. Separately, the
    Takvim's Imsaku and Sabahu columns: which marks the start of Fajr prayer?

35. **Brunei (D-062).** MORA's API rows print dates but no place. Its own page says one national table, +3 min for
    Belait and +1 min for Tutong. Is that rule enough to assign the rows to Bandar Seri Begawan? Should Zohor 12.06
    on 2026-12-14 and Syuruk 6.14 on 2026-08-11 be treated as misprints? (If so, Brunei would be R2: Fajr 20, Isha 18.)
    Which column starts Fajr, Imsak or Suboh? MORA's Taqwim 2026 PDF is 19.7 MB: may it be downloaded?

36. **Montenegro (D-061).** The portal's Podgorica times need unstated offsets: sunrise -8, Maghrib +7, Dhuhr +1,
    Asr -1. Are these temkin minutes of the Islamic Community? The printed takvim is not online; is the portal's
    stated method (19.5 / 17.5) the takvim's method?

37. **Turkmenistan (D-063).** The state mobile operator sends "the daily fasting schedule, according to the calendar
    approved by the Muftiate" by SMS. Should state distribution of a Ramadan schedule count as operational evidence?
    We left it without a kind.

38. **Bangladesh (D-066).** The Islamic Foundation's 27 Feb 2025 decision dropped the +3 min precaution for Sehri,
    the Fajr adhan and Iftar. Does its older permanent table (Dhuhr +3, and its Asr and Isha) still govern the other
    daily prayers? Which column starts Fajr, সাহরী or ফজর? Which Asr rule does আছর follow (the fit says Hanafi)? Is
    24 June Maghrib "5-53" a misprint?

39. **Nigeria (D-067).** NSCIA's former widget only relayed AlAdhan MWL. Should NSCIA be marked as not producing
    daily times? Three sources differ: prayertimesnigeria (MWL 18/17, Shafi'i Asr, calling itself "Maliki-aligned"),
    the Abuja National Mosque (fit 19.5/17.5), and Astro-Qiblah (Isha 65 min after sunset). Which, if any, represents
    Nigeria?

40. **North Macedonia (D-068).** BFI's 2025 Imsakija prints no city. Its side box gives minute differences for 16
    towns but not Skopje, and BFI's address is in Skopje. May the table be taken as Skopje's? If so, it adds 29
    March rows. Imsaku fits 19.0° and Sabahu is always sunrise - 30 min: which marks Fajr? Are Maghrib +6 and Dhuhr
    +7 precaution minutes?

41. **Afghanistan (D-070).** The Kabul permanent table: confirm the 4 cells settled by a third look (5 Asad Isha
    8:32, 7 Qaws Isha 6:12, 5 Jadi Isha 6:24, 9 Dalw Asr 3:43). Is Maghrib +4 min a precaution? The fit implies
    Hanafi Asr, but the sheet does not say. Asr is printed flat at 4:35 for 1-13 Sawr. Is that a printing choice?

42. **Turkmenistan (D-071).** In the 2023 Ashgabat Ramadan image, is "Ertir namazy" (imsak + 40) the Fajr start or
    a recommended prayer time? Are the fixed Öýle 13:30, Ikindi = iftar - 100 and Ýassy = iftar + 80 intended
    congregation times? Is iftar at about sunset + 13.5 min a precaution? The image does not name its issuer.

43. **Somalia (D-072).** The Somaliland ministry handed its Ramadan prayer timetable to Hargeisa's imams. Should
    that count as operational evidence (we kept it so), given there is no explicit instruction to follow it?

44. **Senegal (D-073).** CERFI's Dakar Fajar column matches no single angle: it is 5 min early at the equinoxes and
    5 min late at the solstices against 18°. The sheets cite a 2011 "Séminaire des Imams" as their source. Is the
    seminar's rule known? Suba (Fajar + 15) and Guêwé (Timis + 60) are fixed intervals: are they prayer starts or
    recommended times?
45. **Yemen (D-073).** Sanaa's homepage row fits Dhuhr and Maghrib +10 min. Is that a precaution or an elevation
    effect (about 2,250 m)? Do the Aden ministry's times include precaution minutes?

46. **Azerbaijan (D-075).** The Caucasus Muslims Office's teqvim prints İmsak and Sübh azanı (5 min apart), and
    Gün batır and Məğrib azanı (14-16 min apart). Which columns are the Fajr and Maghrib events? The fit gives
    Fajr 16 / Isha 15 / Maghrib 3.5° with Hanafi Asr, which looks like a mix of Ja'fari angles and Hanafi Asr. It
    reproduces within 2 min, not 1. Is a 2-min tolerance acceptable for image tables?

47. **China (D-076).** islam.org.hk prints solar noon (日中), sunrise and sunset, and tells readers to add 5 min for
    Dhuhr and Maghrib and to end Fajr 5 min before sunrise. Should the printed columns or the instructed times be
    the events? Is the China Islamic Association best typed state_religious or chartered_traditional?

48. **Mauritania (D-079).** The ministry's imsakiya prints sunset (الغروب) and Maghrib (المغرب = sunset + 2). Its
    2024 note corrects how Maghrib is shown against iftar. Which column is the Maghrib event? Are Fajr = imsak + 5
    and the 2-min sunrise/Maghrib margins precautions? May the 2023 (about 12 MB) and 2022 (about 47 MB)
    imsakiyas be downloaded?

49. **Tunisia (D-081).** The ministry's widget prints day and month with no year, beside a printed Hijri date
    (1448). May the Hijri date fix the Gregorian year so the rows count? Its times equal INM's exactly. Without a
    ministry text naming INM, should the ministry be recorded as publishing INM's schedule (`schedule_of`)? May
    the 1446 imsakiya PDFs (Google Drive) be downloaded?

50. **Sri Lanka (D-082).** ACJU prints both Shafi'i and Hanafi Asr. Which is the main Asr for the dataset (we map
    Shafi'i)? Is the 2025 Ramadan Maghrib +1 min instruction for Zone 01 still in force, and should it be a
    seasonal rule? How should the printed height corrections for apartments be treated?

51. **Iran (D-085).** The Institute of Geophysics' tables print اذان مغرب (4.5° below the horizon, about 17 min
    after sunset) as well as sunset. Is the Maghrib adhan the Maghrib event? The tables have no Asr or Isha. A
    fiqh institute advises waiting 8 min after the Fajr adhan, citing a precaution of the Leader. Should that
    appear in the dataset? Does the Institute's own report that the Leader approved following its council count
    as sanction? There is also a Calendar Center PDF on Fajr in "white nights" (248 KB, not fetched) that may bear
    on the polar rule in Game Pause.

52. **Russia (D-087).** DUM RT prints Fajr and a mosque Fajr time, and Zuhr at 12:00 every day. Which column is the
    Fajr event, and is 12:00 the Zuhr time? Its undated summer rules (Isha = sunset + 1 h 30 min, sahur ending
    2 h before sunrise): should they get a seasonal window? TsDUM's Salekhard summer and polar rows follow a rule
    no source states. Should it be researched from TsDUM directly? It is directly relevant to Game Pause's polar
    behaviour. Does islamdag.ru (founded by the "Put'" fund, publishing the Muftiate's times) count as the
    Muftiate's own table?

53. **Russia, high latitudes (D-090).** DUM RT's own posts state a window (4/5 May to 8 Aug) with Fajr = sunrise - 2 h
    and Isha = sunset + 1.5 h for Kazan, and a general rule of "the nearest region below 48° on the same
    longitude". Should the dated window become a seasonal rule, and does the 2015/16 text still govern 2026? Which
    is DUM RT's stated method, the fixed intervals or the nearest-region rule? TsDUM's tables follow an unstated
    rule: a 45° N reference latitude, with Fajr and Isha as a share of the night. Should TsDUM be asked directly?
    Should any of these inform Game Pause's polar handling? Does "parameters of Karachi and ISNA" support
    18° / 15°?

54. **Burkina Faso (D-092).** FAIB's Ramadan tables are hosted at faib-calendrier-ramadan.guelya.com, marked
    "Copyright FAIB" and "Offert par GUELYA". Is Guelya FAIB's own channel (claims primary) or a reposting
    outlet? Iftar is printed, not Maghrib. Should Iftar count as the Maghrib time, and should Fajr count as
    Imsak + 15 min (20 min in 2022–23), as FAIB's printed note says?

55. **Indonesia (D-097).** Is a monthly schedule that Kemenag mails to mosques "operational" evidence? The same
    detik article quotes a mosque official saying it comes from "MUI atau Kemenag". A Kemenag journal article
    says mosques in Pontianak and West Kalimantan still use H. Abdurrani Mahmud's 1970s perpetual schedule.
    Should that be recorded as a regional exception?

56. **Sudan (D-099).** The Sudanese Islamic Fiqh Academy's council "authorised" the prayer-time tables for 2015
    and 2017. Who computed them is not stated. Should this count as a sanction (as recorded), or as the Academy's
    own table? Approve downloading its 2009 calendar PDFs (7.0 MB and 6.6 MB)?

57. **Tajikistan (D-100).** The Islamic Center prints Dhuhr as a fixed 12:40 all year in Dushanbe. Should that
    column count as a congregation time (kept as `dhuhr_printed` and left out of the fit), or as the computed
    Dhuhr?

58. **Djibouti (D-103).** Loi 190/AN/12 art. 5.2 makes the first Fajr call half an hour before the Fajr time.
    Does that affect which column a future table's Fajr maps to? Should the decree and law claims sit on a1 (the
    ministry) or on a new source for the Haut Conseil Islamique, which the decree tasks with publishing the
    calendar?
59. **Côte d'Ivoire (D-104).** Approve two-reader OCR of COSIM's calendar images: the cosim-ci.org current
    calendar (249 KB) and the 2025 Ramadan PNG (605 KB)?

60. **Palestine (D-106).** Dar al-Ifta's 2024 notice approves the perpetual ("dahri") al-Aqsa timing. If someone
    else computes it, is this a sanction (as recorded) or Dar al-Ifta's own table? Approve downloading one yearly
    riznama PDF (2023: 11.8 MB) for a 4-city table? Or approve a two-reader re-transcription of the 2012 Jerusalem
    PDF, whose text runs column by column?

61. **Lebanon (D-107).** The al-Manar 2026 city calendars change their footer attribution between month groups.
    Should s2 be split by period, with the representative's office as the producer of the October–December
    sheets, or kept as one source?

62. **United Kingdom (D-111).** Wifaqul Ulama states: Fajr 18°, with Aqrabul-Ayyam or Nisful-Layl in perpetual
    twilight; Isha 15° at or above 48° latitude, 18° below. Like DUM RT's 48° rule (D-090), this is a sourced
    high-latitude rule. Should either inform Game Pause's polar handling? Which Asr column (Mithl 1 or Mithl 2) do
    London mosques follow? Who operates londonsalahtimes.com?

63. **United States (D-112); also Canada (D-118) and Brazil (D-123), whose API looks like an Aladhan pass-through.** The Moonsighting Committee's API computes times for any coordinates sent and prints
    only those coordinates. Should rows from such calculator APIs count as the producer's table for the city
    whose coordinates were sent, or be held as calculator output, like the Iraqi DWS rows (D-098)?

64. **Norway (D-115).** IRN's common timetable switches Asr from shadow ×2 (October–March) to shadow ×1
    (April–September), and Maghrib is sunset + 5. Are these to be recorded as stated seasonal rules? In summer it
    takes "the times of the nearest place and date with normal nights" (a secondary source), and Tromsø follows yet
    another polar rule. Should any of this inform Game Pause? Is the 2022 declaration PDF a signed pledge or a
    template?

65. **Finland (D-117).** Rukousaika states "summer is based on the 1/5 of the night principle" (18° / 17°, IAC,
    MWL guidelines). Germany's Diyanet tables look like about 1/5 too. Should the fitter get a
    "fraction of the night" high-latitude option, so stated rules like this can be tested? Should the 1/5 rule
    inform Game Pause? (See also Q62 and Q64.)

66. **Community-split countries (D-127).** Cities in countries where several sources may be followed are capped at
    S4 / D, even when a source is well evidenced (Sweden a1: R1, grade B; Norway a1: S1). Should such cities take
    the grade of the best-evidenced source, show it next to the D, or wait for measured mosque shares (phase E)?
