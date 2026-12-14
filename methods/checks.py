"""Pure checks for the layer-1 method validation (no network, no disk).

Qwen proposes, these rules judge. Every answer is schema-checked here, every claim's quote is looked up
in the cached source page, and tiers and the overall judgment come from fixed rules, so the result does not
depend on how confident the model sounded. Nothing here decides a religious question: the output only
sorts countries and cities into "evidence is solid" and "the owner must look".
"""
import re
import unicodedata
from datetime import date

# ---------------------------------------------------------------- vocabulary

CONFIDENCE = ("high", "medium", "low")
SOURCE_TYPES = ("primary", "secondary")
AUTHORITY_TYPES = ("ministry", "fatwa_body", "official_timetable_publisher", "religious_council",
                   "community_org", "other")
SCOPES = ("national", "region", "city_list", "community")
CLAIM_ABOUT = ("parameters", "authority_scope", "usage", "timetable")
# Optional claim field (0.3.0, D-040): what kind of evidence of standing a claim is. Missing means none is inferred.
EVIDENCE_KINDS = ("sanction", "operational", "usage", "method", "table")
CITY_APPLIES = ("national", "regional", "city_specific", "community_split", "unknown")
EDGE_CASES = ("high_latitude", "polar", "timezone_differs", "sectarian_split", "city_timetable",
              "regional_authority", "disputed_territory", "diaspora", "other")
ASR_SCHOOLS = ("standard", "hanafi")
FINDING_CATEGORIES = ("official_timetable", "high_latitude_ruling", "other_country_authority", "edge_case",
                      "data_error", "other")
MAX_FINDINGS = 3
PRAYER_KEYS = ("imsak", "fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")
# Numeric method parameters. A claim's "supports" may only use these keys.
PARAM_NUMBERS = ("fajr_angle", "isha_angle", "isha_interval_min", "maghrib_angle", "maghrib_interval_min")
PARAM_KEYS = PARAM_NUMBERS + ("asr_school", "high_latitude_rule", "offsets_min")

ANGLE_TOLERANCE = 0.05          # degrees; 18 and 18.0 agree, 18 and 18.2 do not
HIGH_LATITUDE = 48.5            # |lat| from which Isha/Fajr angles can fail in summer (PrayTimes, ITL "nearestLat")
POLAR = 66.5                    # |lat| with polar day/night
MIN_READABLE_CHARS = 400        # extracted page text shorter than this is "unreadable", not evidence against a quote

# Domains that publish method tables for everyone. Their claims are always secondary, and two of them never
# count as independent of each other (they copy one another; see README "Secondary sources").
SECONDARY_DOMAINS = {
    "aladhan.com", "praytimes.org", "praytime.info", "github.com", "githubusercontent.com", "github.io", "gitlab.io", "salahtimes.com",
    "islamicfinder.org", "muslimpro.com", "mawaqit.net", "wikipedia.org", "moonsighting.com",
    "prayertimes.org", "islamicprayerstimes.com", "salaahdaily.com", "pub.dev", "npmjs.com", "pypi.org",
    "docs.rs", "nuget.org", "time.now", "timeanddate.com", "muslimandquran.com", "prayer-times.info",
}
# Second-level labels under a country code that are not registrable on their own (bbc.co.uk, diyanet.gov.tr).
_SLD = {"co", "com", "gov", "go", "org", "net", "ac", "edu", "or", "mil", "gob", "gouv", "govt", "nic", "info"}
_GOV_HINT = re.compile(r"(^|\.)(gov|go|gob|gouv|govt|mil)\.[a-z]{2}$|\.gov$|\.gc\.ca$|\.gv\.at$|\.admin\.ch$")


# ---------------------------------------------------------------- text

_ARABIC_MARKS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭـ]")   # harakat, Quranic marks, tatweel
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹০১২৩৪৫৬৭৮৯०१२३४५६७८९", "0123456789" * 4)  # Arabic, Persian/Urdu, Bengali, Devanagari
_PUNCT = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "«": '"', "»": '"',
                        "–": "-", "—": "-", "−": "-", "٫": ".", "٬": ",", "،": ",",
                        "º": "°", "˚": "°"})


_EDGE_PUNCT = " .,;:!?…\"'()[]-؟؛"


def normalize_text(s):
    """Fold a page or quote for comparison: NFKC, Arabic marks and tatweel removed, Eastern digits to ASCII,
    typographic quotes and dashes to ASCII, Arabic alef/yeh/teh-marbuta variants unified, case folded,
    whitespace collapsed."""
    s = unicodedata.normalize("NFKC", s or "")
    s = _ARABIC_MARKS.sub("", s).translate(_DIGITS).translate(_PUNCT)
    s = re.sub("[أإآٱ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", s.casefold()).strip()


MIN_SPACELESS_CHARS = 30
_CITATION = re.compile(r"\[(?:\d+|[a-z]|citation needed|note \d+)\]")


def _loose(s):
    """Drop wiki citation markers ([4], [a], [citation needed]) and the spaces that extraction puts inside
    brackets or before punctuation ("( Turkish : x )" -> "(Turkish: x)"). Applied to quote and page alike."""
    s = _CITATION.sub("", s)
    s = re.sub(r"([(\[])\s+", r"\1", s)
    s = re.sub(r"\s+([)\],.;:!?])", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def quote_in_text(quote, page_text):
    """True when the normalised quote occurs in the normalised page. Pages often break a sentence across
    markup, so a quote also passes when every one of its fragments (split on . ; : and line breaks) occurs
    in the page in order. Punctuation at either end of the quote is ignored, and an ellipsis (... or …)
    inside it marks an omission."""
    q, p = _loose(normalize_text(quote)).strip(_EDGE_PUNCT), _loose(normalize_text(page_text))
    if not q:
        return False
    if q in p:
        return True
    # Text extraction joins or splits words ("Valg en by" vs "Valgenby", widget names without spaces).
    # Ignoring whitespace keeps the exact character sequence, so a long quote cannot pass by accident.
    qs = re.sub(r"\s", "", q)
    if len(qs) >= MIN_SPACELESS_CHARS and qs in re.sub(r"\s", "", p):
        return True
    parts = [x.strip().strip(_EDGE_PUNCT) for x in re.split(r"\.\.\.|…|[.;:\n]| - ", q)]
    parts = [x for x in parts if x]
    if len(parts) < 2:
        return False
    pos = 0
    for part in parts:
        i = p.find(part, pos)
        if i < 0:
            return False
        pos = i + len(part)
    return True


def numbers_in(text):
    """All numbers in a text as floats ('18,5' and '18.5' both give 18.5; Eastern digits accepted)."""
    t = normalize_text(text)
    return [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", t)]


def same_number(a, b):
    return a is not None and b is not None and abs(float(a) - float(b)) <= ANGLE_TOLERANCE


# ---------------------------------------------------------------- domains

def host_of(url):
    m = re.match(r"^[a-z][a-z0-9+.-]*://([^/?#:]+)", (url or "").strip(), re.I)
    return m.group(1).lower().rstrip(".") if m else ""


ARCHIVE_COPY = re.compile(r"^https?://web\.archive\.org/web/\d{4,14}[a-z_]*/(.+)$", re.I)


def unwrap_archive(url):
    """'https://web.archive.org/web/2026..id_/https://x.gov/p' -> 'https://x.gov/p': an archived copy of a page
    belongs to the page's own site (D-041). Other URLs are returned unchanged."""
    m = ARCHIVE_COPY.match((url or "").strip())
    if not m:
        return url
    inner = m.group(1)
    return inner if re.match(r"^[a-z][a-z0-9+.-]*://", inner, re.I) else "http://" + inner


def registrable_domain(url):
    """Approximate eTLD+1: 'https://www.diyanet.gov.tr/x' -> 'diyanet.gov.tr', 'https://a.b.org' -> 'b.org'.
    Archived copies count as the original site; a Telegram channel counts as its own site ('t.me/channel')."""
    url = unwrap_archive(url)
    if host_of(url) in ("t.me", "telegram.me"):
        m = re.match(r"^[a-z]+://[^/]+/(?:s/)?([A-Za-z0-9_]+)", url.strip(), re.I)
        return "t.me/" + m.group(1).lower() if m else "t.me"
    labels = [x for x in host_of(url).split(".") if x]
    if labels and labels[0] == "www":
        labels = labels[1:]
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in _SLD:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def is_secondary_domain(url):
    d = registrable_domain(url)
    return d in SECONDARY_DOMAINS or any(d.endswith("." + s) for s in SECONDARY_DOMAINS)


APP_HOSTS = {"apps.apple.com", "play.google.com", "itunes.apple.com", "apkpure.com", "www.apkpure.com"}


def independent_domain(url):
    """True for a domain that can corroborate a value (D-037): not a calculator/app/aggregator domain, not an
    app store, not a `.app` domain."""
    h, d = host_of(url), registrable_domain(url)
    return not (is_secondary_domain(url) or h in APP_HOSTS or d.endswith(".app"))


def looks_governmental(url):
    return bool(_GOV_HINT.search(host_of(url)))


# ---------------------------------------------------------------- schema

def _err(errors, path, msg):
    errors.append(f"{path}: {msg}")


def _check_enum(errors, path, value, allowed, nullable=False):
    if value is None and nullable:
        return
    if value not in allowed:
        _err(errors, path, f"{value!r} not in {list(allowed)}")


def _check_str(errors, path, value, nullable=False):
    if value is None and nullable:
        return
    if not isinstance(value, str) or not value.strip():
        _err(errors, path, "must be a non-empty string")


def _check_number(errors, path, value, lo, hi):
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
        _err(errors, path, f"{value!r} must be a number in [{lo}, {hi}] or null")


def check_parameters(errors, path, p):
    if not isinstance(p, dict):
        _err(errors, path, "must be an object")
        return
    unknown = set(p) - set(PARAM_KEYS) - {"notes"}
    if unknown:
        _err(errors, path, f"unknown keys {sorted(unknown)}")
    _check_number(errors, f"{path}.fajr_angle", p.get("fajr_angle"), 5, 25)
    _check_number(errors, f"{path}.isha_angle", p.get("isha_angle"), 5, 25)
    _check_number(errors, f"{path}.isha_interval_min", p.get("isha_interval_min"), 30, 180)
    _check_number(errors, f"{path}.maghrib_angle", p.get("maghrib_angle"), 0, 10)
    _check_number(errors, f"{path}.maghrib_interval_min", p.get("maghrib_interval_min"), 0, 30)
    if p.get("isha_angle") is not None and p.get("isha_interval_min") is not None:
        _err(errors, path, "isha_angle and isha_interval_min are exclusive")
    _check_enum(errors, f"{path}.asr_school", p.get("asr_school"), ASR_SCHOOLS, nullable=True)
    _check_str(errors, f"{path}.high_latitude_rule", p.get("high_latitude_rule"), nullable=True)
    offs = p.get("offsets_min")
    if offs is not None:
        if not isinstance(offs, dict) or set(offs) - set(PRAYER_KEYS):
            _err(errors, f"{path}.offsets_min", f"must map {list(PRAYER_KEYS)} to minutes")
        else:
            for k, v in offs.items():
                _check_number(errors, f"{path}.offsets_min.{k}", v, -30, 30)


_FLAT_OFFSET = re.compile(r"^(imsak|fajr|sunrise|dhuhr|asr|maghrib|isha)_offset(?:_min)?$")


def normalize_answer(d):
    """Fix harmless shape slips in place before validation: flat offset keys in `supports` or `parameters`
    ("sunrise_offset_min": -7) become offsets_min {"sunrise": -7}. Values are never changed. Walks nested
    answers (country, params, city, grouped city). Returns d."""
    def fix(obj):
        if not isinstance(obj, dict):
            return
        flat = {k: v for k, v in obj.items() if _FLAT_OFFSET.match(k)}
        if flat:
            offs = dict(obj.get("offsets_min") or {})
            for k, v in flat.items():
                offs.setdefault(_FLAT_OFFSET.match(k).group(1), v)
                del obj[k]
            obj["offsets_min"] = offs

    def walk(o):
        if isinstance(o, dict):
            for key in ("supports", "parameters"):
                fix(o.get(key))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)
    return d


def check_claim(errors, path, c, authority_ids):
    if not isinstance(c, dict):
        _err(errors, path, "must be an object")
        return
    if c.get("authority_id") is not None and c.get("authority_id") not in authority_ids:
        _err(errors, f"{path}.authority_id", f"{c.get('authority_id')!r} is not an authority id")
    _check_enum(errors, f"{path}.about", c.get("about"), CLAIM_ABOUT)
    url = c.get("source_url")
    if not isinstance(url, str) or not re.match(r"^https?://", url or ""):
        _err(errors, f"{path}.source_url", "must be an http(s) URL")
    _check_enum(errors, f"{path}.source_type", c.get("source_type"), SOURCE_TYPES)
    if c.get("evidence_kind") is not None:
        _check_enum(errors, f"{path}.evidence_kind", c.get("evidence_kind"), EVIDENCE_KINDS)
    _check_str(errors, f"{path}.publisher", c.get("publisher"))
    _check_str(errors, f"{path}.quote", c.get("quote"))
    if isinstance(c.get("quote"), str) and len(c["quote"]) > 1200:
        _err(errors, f"{path}.quote", "longer than 1200 characters; quote only the relevant sentences")
    _check_str(errors, f"{path}.quote_language", c.get("quote_language"))
    _check_str(errors, f"{path}.quote_gloss_en", c.get("quote_gloss_en"), nullable=True)
    sup = c.get("supports")
    if sup is not None:
        if not isinstance(sup, dict) or set(sup) - set(PARAM_KEYS):
            _err(errors, f"{path}.supports", f"keys must be among {list(PARAM_KEYS)}")


def check_judgment(errors, path, j):
    if not isinstance(j, dict):
        _err(errors, path, "missing")
        return
    _check_enum(errors, f"{path}.confidence", j.get("confidence"), CONFIDENCE)
    _check_str(errors, f"{path}.reasoning", j.get("reasoning"))
    if not isinstance(j.get("doubts", []), list):
        _err(errors, f"{path}.doubts", "must be a list")
    if not isinstance(j.get("contested", False), bool):
        _err(errors, f"{path}.contested", "must be true or false")


def check_authority(errors, path, a, city_ids, require_params=True):
    if not isinstance(a, dict):
        _err(errors, path, "must be an object")
        return
    _check_str(errors, f"{path}.id", a.get("id"))
    _check_str(errors, f"{path}.name", a.get("name"))
    _check_enum(errors, f"{path}.type", a.get("type"), AUTHORITY_TYPES)
    _check_enum(errors, f"{path}.scope", a.get("scope"), SCOPES)
    for cid in a.get("cities") or []:
        if cid not in city_ids:
            _err(errors, f"{path}.cities", f"{cid!r} is not one of this country's city ids")
    if require_params or a.get("parameters") is not None:
        check_parameters(errors, f"{path}.parameters", a.get("parameters"))


def validate_country_answer(d, iso2, city_ids, require_params=True):
    """Schema check of a country answer: the merged one (authorities with parameters), or with
    require_params=False Qwen's authority-stage answer. Returns a list of error strings (empty = valid)."""
    errors = []
    if not isinstance(d, dict):
        return ["answer is not a JSON object"]
    if d.get("iso2") != iso2:
        _err(errors, "iso2", f"{d.get('iso2')!r} != {iso2!r}")
    auths = d.get("authorities")
    if not isinstance(auths, list):
        _err(errors, "authorities", "must be a list (empty when no authority was found)")
        auths = []
    ids = [a.get("id") for a in auths if isinstance(a, dict)]
    if len(ids) != len(set(ids)):
        _err(errors, "authorities", "ids are not unique")
    for i, a in enumerate(auths):
        check_authority(errors, f"authorities[{i}]", a, set(city_ids), require_params)
    claims = d.get("claims")
    if not isinstance(claims, list):
        _err(errors, "claims", "must be a list")
        claims = []
    for i, c in enumerate(claims):
        check_claim(errors, f"claims[{i}]", c, set(ids))
    for i, x in enumerate(d.get("city_exceptions") or []):
        if not isinstance(x, dict) or x.get("city_id") not in city_ids:
            _err(errors, f"city_exceptions[{i}]", "city_id must be one of this country's city ids")
    check_judgment(errors, "qwen_judgment", d.get("qwen_judgment"))
    return errors


def check_findings(findings):
    """Side findings Qwen came across (it never searches for them). They never change the record's answer
    or tier; invalid ones are dropped, not fatal. Returns (valid findings, error strings)."""
    if findings is None:
        return [], []
    if not isinstance(findings, list):
        return [], ["findings: must be a list"]
    valid, errors = [], []
    if len(findings) > MAX_FINDINGS:
        errors.append(f"findings: {len(findings)} given, only the first {MAX_FINDINGS} kept")
    for i, f in enumerate(findings[:MAX_FINDINGS]):
        e = []
        if not isinstance(f, dict):
            errors.append(f"findings[{i}]: must be an object")
            continue
        _check_enum(e, f"findings[{i}].category", f.get("category"), FINDING_CATEGORIES)
        if not re.match(r"^https?://", str(f.get("source_url") or "")):
            _err(e, f"findings[{i}].source_url", "must be an http(s) URL")
        _check_str(e, f"findings[{i}].quote", f.get("quote"))
        _check_str(e, f"findings[{i}].why", f.get("why"))
        if isinstance(f.get("quote"), str) and len(f["quote"]) > 1200:
            _err(e, f"findings[{i}].quote", "longer than 1200 characters")
        if f.get("country") is not None and not re.match(r"^[A-Z]{2}$", str(f["country"])):
            _err(e, f"findings[{i}].country", "must be an ISO2 code or null")
        if e:
            errors += e
        else:
            valid.append(f)
    return valid, errors


def validate_params_answer(d, authority_id):
    """Schema check of Qwen's parameter-stage answer for one authority. Returns a list of error strings."""
    errors = []
    if not isinstance(d, dict):
        return ["answer is not a JSON object"]
    if d.get("authority_id") != authority_id:
        _err(errors, "authority_id", f"{d.get('authority_id')!r} != {authority_id!r}")
    check_parameters(errors, "parameters", d.get("parameters"))
    _check_str(errors, "official_timetable_url", d.get("official_timetable_url"), nullable=True)
    claims = d.get("claims")
    if not isinstance(claims, list):
        _err(errors, "claims", "must be a list")
        claims = []
    for i, c in enumerate(claims):
        check_claim(errors, f"claims[{i}]", c, {authority_id})
    check_judgment(errors, "qwen_judgment", d.get("qwen_judgment"))
    return errors


def merge_country(authority_answer, params_answers):
    """Merged country answer from the authority stage and one parameter-stage answer per authority.

    params_answers: {authority_id: answer}. The country confidence is the lowest of the authority stage and
    the parameter stages of the national authorities (all authorities when none is national); contested if any
    part says so. Returns None while an authority has no parameter answer yet.
    """
    auths = authority_answer.get("authorities") or []
    if any(a["id"] not in params_answers for a in auths):
        return None
    merged = dict(authority_answer)
    merged["authorities"] = []
    claims = list(authority_answer.get("claims") or [])
    judgments = [("authorities", authority_answer["qwen_judgment"])]
    for a in auths:
        pa = params_answers[a["id"]]
        a = dict(a, parameters=pa["parameters"])
        if pa.get("official_timetable_url") and not a.get("official_timetable_url"):
            a["official_timetable_url"] = pa["official_timetable_url"]
        merged["authorities"].append(a)
        claims += pa.get("claims") or []
        judgments.append((a["id"], pa["qwen_judgment"]))
    merged["claims"] = claims
    national = {a["id"] for a in auths if a.get("scope") == "national"} or {a["id"] for a in auths}
    counted = [j for k, j in judgments if k == "authorities" or k in national]
    merged["qwen_judgment"] = {
        "confidence": max((j["confidence"] for j in counted), key=CONFIDENCE.index),
        "reasoning": " | ".join(f"{k}: {j['reasoning']}" for k, j in judgments),
        "doubts": [d for _, j in judgments for d in (j.get("doubts") or [])],
        "contested": any(j.get("contested") for _, j in judgments),
        "contested_doubts": [f"{k}: {d}" for k, j in judgments if j.get("contested") for d in (j.get("doubts") or [])],
    }
    return merged


def validate_city_answer(d, city_id, authority_ids, city_ids=None):
    """Schema check of Qwen's city answer. Returns a list of error strings (empty = valid)."""
    errors = []
    if not isinstance(d, dict):
        return ["answer is not a JSON object"]
    if d.get("city_id") != city_id:
        _err(errors, "city_id", f"{d.get('city_id')!r} != {city_id!r}")
    _check_enum(errors, "applies", d.get("applies"), CITY_APPLIES)
    aid = d.get("authority_id")
    if aid is not None and aid not in authority_ids:
        _err(errors, "authority_id", f"{aid!r} is not an authority of the country")
    new = d.get("new_authority")
    if new is not None:
        check_authority(errors, "new_authority", new, set(city_ids or []) or {city_id})
    if aid is None and new is None and d.get("applies") not in ("unknown", "community_split"):
        _err(errors, "authority_id", "null without new_authority requires applies = unknown or community_split")
    if not isinstance(d.get("differs_from_country"), bool):
        _err(errors, "differs_from_country", "must be true or false")
    for i, e in enumerate(d.get("edge_cases") or []):
        _check_enum(errors, f"edge_cases[{i}]", e, EDGE_CASES)
    claim_ids = set(authority_ids) | ({new.get("id")} if isinstance(new, dict) else set())
    for i, c in enumerate(d.get("claims") or []):
        check_claim(errors, f"claims[{i}]", c, claim_ids)
    check_judgment(errors, "qwen_judgment", d.get("qwen_judgment"))
    return errors


# ---------------------------------------------------------------- runs

def claim_key(c):
    return (c.get("source_url", "").strip(), normalize_text(c.get("quote") or ""))


def carry_claims(old, new_answer):
    """Claims of earlier runs of the same record that the new answer does not repeat. Runs vary (a primary
    source found once may be missed the next time), so earlier claims are kept and judged like new ones;
    the parameters always come from the latest answer."""
    pool = list((old or {}).get("earlier_claims") or [])
    if old and not old.get("schema_errors") and old.get("qwen"):
        pool += old["qwen"].get("claims") or []
    seen = {claim_key(c) for c in new_answer.get("claims") or []}
    out = []
    for c in pool:
        if claim_key(c) not in seen:
            seen.add(claim_key(c))
            out.append(c)
    return out



# ---------------------------------------------------------------- claim verification

def verify_claim(claim, page):
    """Status of one claim against its cached page.

    page: None (not fetched yet) or {"ok": bool, "text": str, "error": str|None}.
    Returns {"status", "reasons", "secondary_forced", "numbers_missing"} where status is
      verified    quote found in the page (and every number in `supports` appears in the quote)
      rejected    page readable but the quote is not in it, or a supported number is not in the quote
      unreadable  page could not be fetched or yielded too little text (scanned PDF, script-only page):
                  kept for manual review, never counted as evidence
      pending     page not fetched yet
    """
    reasons = []
    secondary_forced = claim.get("source_type") == "primary" and is_secondary_domain(claim.get("source_url"))
    if secondary_forced:
        reasons.append(f"{registrable_domain(claim.get('source_url'))} is a secondary domain")
    missing = []
    qnums = numbers_in(claim.get("quote") or "")
    for k, v in (claim.get("supports") or {}).items():
        if k in PARAM_NUMBERS and v is not None and not any(same_number(v, n) for n in qnums):
            missing.append(k)
    if page is None:
        status = "pending"
    elif not page.get("ok") or len(page.get("text") or "") < MIN_READABLE_CHARS:
        status = "unreadable"
        reasons.append(page.get("error") or "too little text extracted")
    elif not quote_in_text(claim.get("quote") or "", page["text"]) and not (
            page.get("raw") and quote_in_text(claim.get("quote") or "", page["raw"])):
        status = "rejected"
        reasons.append("quote not found in page")
    elif missing:
        status = "rejected"
        reasons.append(f"supported values not in the quote: {missing}")
    else:
        status = "verified"
        if not quote_in_text(claim.get("quote") or "", page["text"]):
            reasons.append("found in the page source (script or attribute), not in the visible text")
    return {"status": status, "reasons": reasons, "secondary_forced": secondary_forced, "numbers_missing": missing}


def effective_source_type(claim, verification):
    return "secondary" if verification.get("secondary_forced") else claim.get("source_type")


# ---------------------------------------------------------------- parameters and tiers

def param_conflicts(authority_params, claims):
    """Numeric parameters on which a verified claim disagrees with the authority (or with another claim).
    claims: [(claim, verification)]. Returns sorted list of parameter names."""
    seen, conflicts = {}, set()
    for k in PARAM_NUMBERS:
        if authority_params.get(k) is not None:
            seen[k] = [authority_params[k]]
    for c, v in claims:
        if v["status"] != "verified":
            continue
        for k, val in (c.get("supports") or {}).items():
            if k not in PARAM_NUMBERS or val is None:
                continue
            if any(not same_number(val, x) for x in seen.get(k, [])):
                conflicts.add(k)
            seen.setdefault(k, []).append(val)
    return sorted(conflicts)


def authority_tier(authority, claims, timetable_check=None):
    """Tier of one authority's method, from checkable evidence only.

    claims: [(claim, verification)] for this authority only.
    timetable_check: None or {"passed": bool, ...} from the official-timetable comparison.
      T1  a verified primary claim and the official timetable reproduced with the parameters
      T2  every Fajr/Isha value stated by a verified primary claim and by claims on two domains
      T3  anything weaker (secondary only, unverified, AlAdhan default)
      T4  verified claims disagree on a value, or no Fajr/Isha parameters at all
    Qwen's own "contested" opinion does not change the tier; it raises a needs-human flag instead
    (see qwen_flags), so a rival calendar's objection is shown to the owner without hiding the evidence.
    Returns (tier, reasons).
    """
    reasons = []
    params = authority.get("parameters") or {}
    conflicts = param_conflicts(params, claims)
    if conflicts and timetable_check and timetable_check.get("passed"):
        # D-032: the authority's own timetable, reproduced by its stated values, outranks secondary claims that
        # state other values; a disagreeing primary claim still makes it T4
        primary_only = [(c, v) for c, v in claims if effective_source_type(c, v) == "primary"]
        if not param_conflicts(params, primary_only):
            reasons.append(f"secondary claims disagreeing on {conflicts} are contradicted by the official timetable")
            conflicts = []
    has_params = any(params.get(k) is not None for k in ("fajr_angle", "isha_angle", "isha_interval_min"))
    if conflicts:
        reasons.append(f"verified claims disagree on {conflicts}")
    if not has_params:
        reasons.append("no Fajr/Isha parameters")
    if conflicts or not has_params:
        return "T4", reasons
    verified = [(c, v) for c, v in claims if v["status"] == "verified"]
    primary = [(c, v) for c, v in verified if effective_source_type(c, v) == "primary"]
    # Both T1 and T2 are about the method itself (D-037): every Fajr/Isha value the authority has must be stated
    # by a verified primary claim, and the method must be complete (a Fajr value and an Isha value).
    core = [k for k in ("fajr_angle", "isha_angle", "isha_interval_min") if params.get(k) is not None]
    complete = params.get("fajr_angle") is not None and (
        params.get("isha_angle") is not None or params.get("isha_interval_min") is not None)
    missing_primary, single_domain = [], []
    for k in core:
        backing = [(c, v) for c, v in verified if same_number((c.get("supports") or {}).get(k), params[k])]
        if not any(effective_source_type(c, v) == "primary" for c, v in backing):
            missing_primary.append(k)
        # corroboration must come from independent domains: apps, calculators and app stores do not count
        if len({registrable_domain(c["source_url"]) for c, _ in backing if independent_domain(c["source_url"])}) < 2:
            single_domain.append(k)
    passed = bool(timetable_check and timetable_check.get("passed"))
    if passed and complete and not missing_primary:
        return "T1", ["official timetable reproduced with values the authority states"] + reasons
    if passed:
        reasons.append("official timetable reproduced, but not with values the authority itself states")
    if not complete:
        reasons.append("method incomplete (needs a Fajr value and an Isha value)")
    if complete and not missing_primary and not single_domain:
        return "T2", [f"{', '.join(core)} each stated by a verified primary claim and on two independent domains"] + reasons
    if not verified:
        reasons.append("no verified claim")
    elif not primary:
        reasons.append("no verified primary claim")
    if missing_primary:
        reasons.append(f"no verified primary claim states {missing_primary}")
    if single_domain:
        reasons.append(f"only one domain states {single_domain}")
    return "T3", reasons


PARAM_TEXT = ("asr_school",)


def fill_parameters(params, claims):
    """Parameters the authority answer left null but its verified primary claims state (for example a value
    found only in a city deep check). Fills a value only when every verified primary claim that states it
    agrees; a disagreement is left to param_conflicts (T4). claims: [(claim, verification)].
    Returns (parameters, {name: [source_url, ...]} for each filled value)."""
    params, filled = dict(params or {}), {}
    for k in PARAM_NUMBERS + PARAM_TEXT:
        if params.get(k) is not None:
            continue
        vals = [((c.get("supports") or {}).get(k), c["source_url"]) for c, v in claims
                if v["status"] == "verified" and effective_source_type(c, v) == "primary"
                and (c.get("supports") or {}).get(k) is not None]
        if not vals:
            continue
        first = vals[0][0]
        same = (lambda x: same_number(x, first)) if k in PARAM_NUMBERS else (lambda x: x == first)
        if all(same(x) for x, _ in vals):
            params[k] = first
            filled[k] = sorted({u for _, u in vals})
    return params, filled


def unsupported_parameters(params, claims):
    """Fajr/Isha/Maghrib values in the answer that no verified claim states (the agent's value with no
    checkable source). They stay in the record but are listed, so an export never presents them as sourced."""
    verified = [c for c, v in claims if v["status"] == "verified"]
    return [k for k in PARAM_NUMBERS if (params or {}).get(k) is not None
            and not any(same_number((c.get("supports") or {}).get(k), params[k]) for c in verified)]


def covers_city(authority, city_id):
    """Whether an authority's own record says it covers a city: national scope, or the city in its list."""
    return authority.get("scope") == "national" or city_id in (authority.get("cities") or [])


TIER_STRONG = {"T1", "T2"}


def qwen_flags(judgment):
    """Needs-human flags from Qwen's own judgment (its opinion, not evidence)."""
    if not judgment.get("contested"):
        return []
    doubts = judgment.get("contested_doubts") or judgment.get("doubts") or []
    return ["Qwen: contested (" + "; ".join(doubts)[:400] + ")"]


def overall_judgment(qwen_confidence, tier, needs_human_flags=()):
    """Combine Qwen's confidence and the script tier.

    agree_strong  Qwen high/medium and tier T1/T2
    agree_weak    Qwen low and tier T3            (uncertain, but nobody claims otherwise)
    disagree      Qwen high/medium with T3, or Qwen low with T1/T2
    contested     tier T4
    certainty: high (T1 + agree_strong), medium (T2 + agree_strong), low otherwise.
    needs_human: anything but agree_strong, or any flag passed in (e.g. unresolved edge cases).
    """
    if tier == "T4":
        agreement = "contested"
    elif tier in TIER_STRONG:
        agreement = "agree_strong" if qwen_confidence in ("high", "medium") else "disagree"
    else:
        agreement = "agree_weak" if qwen_confidence == "low" else "disagree"
    certainty = {"T1": "high", "T2": "medium"}.get(tier, "low") if agreement == "agree_strong" else "low"
    flags = list(needs_human_flags)
    return {"agreement": agreement, "certainty": certainty,
            "needs_human": agreement != "agree_strong" or bool(flags), "flags": flags}


# ---------------------------------------------------------------- official timetable (T1)

T1_PRAYERS = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")
T1_TOLERANCE = 2          # minutes; covers rounding, coordinates of the official place, AlAdhan-style Asr noise
T1_MIN_ROWS = 5
_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_DATE = re.compile(r"^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")


def validate_timetable_answer(d, city_ids):
    """Schema check of Qwen's timetable extraction. Returns a list of error strings."""
    errors = []
    if not isinstance(d, dict):
        return ["answer is not a JSON object"]
    if d.get("city_id") is not None and d["city_id"] not in city_ids:
        _err(errors, "city_id", f"{d['city_id']!r} is not one of this country's city ids")
    rows = d.get("rows")
    if not isinstance(rows, list):
        return errors + ["rows: must be a list"]
    if len(rows) > 10:
        _err(errors, "rows", "more than 10 rows")
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            _err(errors, f"rows[{i}]", "must be an object")
            continue
        if not _DATE.match(str(r.get("date") or "")):
            _err(errors, f"rows[{i}].date", f"{r.get('date')!r} is not YYYY-MM-DD")
        for k in T1_PRAYERS:
            if not _HHMM.match(str(r.get(k) or "")):
                _err(errors, f"rows[{i}].{k}", f"{r.get(k)!r} is not HH:MM")
    return errors


def _time_pattern(hhmm, sep=r"[:.]"):
    """'17:05' -> regex matching 17:05, 17.05 and the 12-hour 5:05 / 05:05; '05:31' also matches 5:31.
    sep=r"[ \t]+" matches tables that print hour and minute in separate columns ("5  35")."""
    h, m = int(hhmm[:2]), hhmm[3:5]
    hours = {f"{h:02d}", str(h)} | ({f"{h - 12:02d}", str(h - 12)} if h > 12 else set())
    mins = "(?:" + m + "|" + m[1] + ")" if m[0] == "0" else m   # some tables print 5:3 for 05:03 (D-041)
    return r"(?<!\d)(?:" + "|".join(sorted(hours, key=len, reverse=True)) + r")" + sep + mins + r"(?!\d)"


def row_in_text(row, page_text, max_gap=80, printed_order=None, joined=False):
    """True when the row's times (six, or those the table has) occur in the page in prayer order, each within max_gap characters of
    the previous one (a printed row of the table). Eastern digits are normalised; 'HH.MM', unpadded hours and
    12-hour clocks are accepted."""
    t = normalize_text(page_text)
    keys = [k for k in T1_PRAYERS if row.get(k)]      # a table without some columns (no Asr/Isha) matches on the rest
    if not keys:
        return False
    pattern = (".{0,%d}?" % max_gap).join(_time_pattern(row[k]) for k in keys)
    if re.search(pattern, t, re.S):
        return True
    # hour and minute in separate columns (Bosnian takvim): the six times must follow each other with only spaces between (D-031)
    spaced = r"[ \t]{1,12}".join(_time_pattern(row[k], r"[ \t]+") for k in keys)
    if re.search(spaced, t) is not None:
        return True
    # a right-to-left table extracted in visual order: the same printed row, times in exact reverse prayer order (D-060)
    rtl = (".{0,%d}?" % max_gap).join(_time_pattern(row[k]) for k in reversed(keys))
    if len(keys) >= 4 and re.search(rtl, t, re.S) is not None:
        return True
    # a table whose columns are printed in another order (e.g. sunrise last), declared by the table file as
    # `printed_order`, with "h-mm" accepted as a separator: the same printed row read in its own order (D-074)
    # a PDF whose text layer runs a row's times together with no separator ("4:436:0712:11"), declared by the
    # table file as `joined_times`: the same times in prayer order (or the declared order), each starting right
    # where the previous one ends, at least four of them (D-085)
    if joined and len(keys) >= 4:
        def bare(hhmm):
            return _time_pattern(hhmm)[len(r"(?<!\d)"):-len(r"(?!\d)")]
        # printed_order may also name printed-only columns ("sunset_printed"), which then must match in place too
        for seq in ([k for k in printed_order if row.get(k)] if printed_order else None, keys):
            if seq and set(keys) <= set(seq) and all(re.fullmatch(r"\d{2}:\d{2}", str(row[k])) for k in seq):
                chain = r"[ \t]?".join(bare(row[k]) for k in seq)
                if re.search(r"(?<![\d:])" + chain + r"(?![:])", t) is not None:
                    return True
    if printed_order:
        order = [k for k in printed_order if k in keys]
        if len(order) >= 4 and len(order) == len(keys):
            declared = (".{0,%d}?" % max_gap).join(_time_pattern(row[k], r"[:.\-]") for k in order)
            return re.search(declared, t, re.S) is not None
    return False


def t1_summary(diffs, rows_verified, school_stated, school_best):
    """Pass/fail of the official-timetable comparison.

    diffs: {prayer: [official - computed minutes, ...]} for the verified rows, computed with the authority's
    parameters (and its Asr school, or the better-fitting one when none is stated).
    passed needs T1_MIN_ROWS verified rows, every difference within T1_TOLERANCE, and a stated Asr school that
    is the one the timetable follows. Systematic differences are reported as suggested offsets: they point
    at a missing or wrongly signed offset, for the owner to look at.
    """
    reasons, worst, suggested = [], {}, {}
    for k in T1_PRAYERS:
        v = diffs.get(k) or []
        if v:
            worst[k] = max(v, key=abs)
            med = sorted(v)[len(v) // 2]
            if abs(med) >= T1_TOLERANCE:
                suggested[k] = med
    if rows_verified < T1_MIN_ROWS:
        reasons.append(f"only {rows_verified} timetable rows verified in the page (need {T1_MIN_ROWS})")
    off = {k: w for k, w in worst.items() if abs(w) > T1_TOLERANCE}
    if off:
        reasons.append(f"differences beyond {T1_TOLERANCE} min: {off}")
    if school_stated is None:
        reasons.append(f"Asr school not stated; the timetable fits {school_best}")
    elif school_stated != school_best:
        reasons.append(f"stated Asr school {school_stated} but the timetable fits {school_best}")
    return {"passed": not reasons, "reasons": reasons, "worst_diff": worst, "suggested_offsets": suggested,
            "rows_verified": rows_verified, "asr_school_fit": school_best}


# ---------------------------------------------------------------- city rules

def city_flags(city, authority_params, aladhan_params, edge_cases):
    """Script-side edge cases for one city, independent of what Qwen reported.

    city: {"lat", "tz", ...}; authority_params: parameters of the authority that applies (or None);
    aladhan_params: {"Fajr": .., "Isha": ..} AlAdhan's default for the city; edge_cases: Qwen's list.
    Returns (flags_needing_human, notes).
    """
    flags, notes = [], []
    lat = abs(city["lat"])
    p = authority_params or {}
    if lat >= HIGH_LATITUDE and not p.get("high_latitude_rule"):
        flags.append(f"|lat| {lat:.1f} >= {HIGH_LATITUDE} and the authority states no high-latitude rule")
    if lat >= POLAR:
        flags.append("polar latitude")
    if authority_params is None:
        flags.append("no authority applies")
    elif aladhan_params:
        diff = [k for k, ak in (("fajr_angle", "Fajr"), ("isha_angle", "Isha"))
                if p.get(k) is not None and isinstance(aladhan_params.get(ak), (int, float))
                and not same_number(p[k], aladhan_params[ak])]
        if p.get("isha_interval_min") is not None and isinstance(aladhan_params.get("Isha"), (int, float)):
            diff.append("isha (interval vs angle)")
        if diff:
            notes.append(f"AlAdhan default differs on {diff}")
    for e in edge_cases or []:
        if e in ("sectarian_split", "disputed_territory", "city_timetable", "regional_authority", "polar", "other"):
            flags.append(f"Qwen edge case: {e}")
    return flags, notes


# ---------------------------------------------------------------- standing x reproduction (0.3.0, D-038, D-039)

TIMING_SOURCE_TYPES = ("state_religious", "state_technical", "chartered_traditional", "scholarly_or_madhhab",
                       "community", "convention")
TIMING_ROLES = ("computes", "sanctions", "publishes", "followed_by")
R_TOLERANCE = 1               # minutes, every compared prayer (D-039)
R_TOLERANCE_ROUNDED = 2       # where the table says it rounds or truncates beyond the minute (`rounds: true`)
R1_MIN_CITIES = 2
R1_MIN_SEASONS = 3
R2_MIN_MONTHS = 3             # "several months" (D-040)
R_MIN_ROWS = 5                # as T1_MIN_ROWS
GRADES = ("A", "B", "C", "D")


def usable_rows(table):
    """Rows of a table record that may be fitted (D-038.3). `transcription` is "text" (read from page text) or
    {"method": "ocr", "transcribers": [id1, id2]}; an OCR row holds `ocr`: [{times by id1}, {times by id2}] and is
    used only when both give the same time for every prayer. Rows of an OCR table without two distinct
    transcribers are not used. Returns the rows with the agreed times filled in."""
    t = table.get("transcription") or "text"
    if t == "text":
        return [r for r in table.get("rows") or [] if r.get("date")]
    if not isinstance(t, dict) or t.get("method") != "ocr" or len(set(t.get("transcribers") or [])) < 2:
        return []
    out = []
    for r in table.get("rows") or []:
        ocr = r.get("ocr") or []
        if len(ocr) < 2 or not r.get("date"):
            continue
        a, b = ocr[0], ocr[1]
        keys = [k for k in T1_PRAYERS if a.get(k) or b.get(k)]
        if keys and all(a.get(k) == b.get(k) for k in keys):
            out.append(dict({k: v for k, v in r.items() if k != "ocr"}, **{k: a[k] for k in keys}))
    return out


def validate_timing_sources(rec):
    """Schema errors of a data/sources_timing/<ISO2>.json record (types, roles, claims, validity dates)."""
    errors = []
    for i, src in enumerate(rec.get("sources") or []):
        path = f"sources[{i}]"
        _check_str(errors, f"{path}.id", src.get("id"))
        _check_enum(errors, f"{path}.type", src.get("type"), TIMING_SOURCE_TYPES, nullable=True)
        if (src.get("scope") or {}).get("level") not in ("country", "region", "city"):
            _err(errors, f"{path}.scope.level", "must be country, region or city")
        roles = src.get("roles") or {}
        if set(roles) - set(TIMING_ROLES):
            _err(errors, f"{path}.roles", f"keys must be among {list(TIMING_ROLES)}")
        for r, claims in roles.items():
            for j, c in enumerate(claims or []):
                check_claim(errors, f"{path}.roles.{r}[{j}]", dict(c, authority_id=None), set())
        for k in ("valid_from", "valid_to"):
            if src.get(k) is not None and not re.match(r"^\d{4}(-\d\d){0,2}$", str(src[k])):
                _err(errors, f"{path}.{k}", "must be YYYY, YYYY-MM or YYYY-MM-DD")
        for j, rule in enumerate(src.get("seasonal") or []):
            if not rule.get("windows") or any(not (_DATE.match(str(w.get("from"))) and _DATE.match(str(w.get("to"))))
                                              for w in rule["windows"]):
                _err(errors, f"{path}.seasonal[{j}].windows", "needs [{from, to}] dates YYYY-MM-DD")
    ids = {s.get("id") for s in rec.get("sources") or []}
    for i, src in enumerate(rec.get("sources") or []):
        so = src.get("schedule_of")
        if so is not None and (so not in ids or so == src.get("id")):
            _err(errors, f"sources[{i}].schedule_of", "must be the id of another source in this file")
    return errors


def _kind(claims, kind, primary=None):
    out = []
    for c, v in claims:
        if v["status"] != "verified" or c.get("evidence_kind") != kind:
            continue
        if primary is True and effective_source_type(c, v) != "primary":
            continue
        out.append((c, v))
    return out


def standing_grade(source, claims, own_domains=(), today=None):
    """Standing S1-S4 of one timing source for a city (review section 3.3), from verified claims only.

    source: the timing-source record (None when the city has no identified source or is divided).
    claims: [(claim, verification)] about this source, each optionally with `evidence_kind`.
    own_domains: registrable domains of the source itself; a usage claim there is self-description.
    today: "YYYY-MM-DD" for the validity check (default: today); a source whose valid_to is past is history.
      S1  a sanction (verified primary claim, the sanctioning body's own text) AND operational evidence
      S2  a sanction or operational evidence, plus a usage claim from an independent domain
      S3  a plausible producer with only self-description or reputation: any other verified claim
      S4  no identified source, a divided city, a superseded source, or no verified claim
    Claims without evidence_kind count only toward S3: nothing is inferred (D-040).
    Returns (grade, reasons)."""
    if source is None:
        return "S4", ["no identified timing source, or several followed with no measure of shares"]
    today = today or date.today().isoformat()
    if source.get("valid_to") and str(source["valid_to"]) < today:
        return "S4", [f"superseded on {source['valid_to']} (history, not the current schedule)"]
    sanction = _kind(claims, "sanction", primary=True)
    operational = _kind(claims, "operational")
    usage = [(c, v) for c, v in _kind(claims, "usage") if independent_domain(c["source_url"])
             and registrable_domain(c["source_url"]) not in set(own_domains)]
    verified = [(c, v) for c, v in claims if v["status"] == "verified"]
    if sanction and operational:
        return "S1", ["sanctioned and operational evidence"]
    if (sanction or operational) and usage:
        return "S2", [("sanctioned" if sanction else "operational evidence") + " and an independent usage claim"]
    if verified:
        reasons = ["only self-description or reputation"]
        if not any(c.get("evidence_kind") for c, _ in verified):
            reasons.append("no claim carries an evidence_kind (sanction, operational or usage not yet researched)")
        elif sanction or operational:
            reasons.append("no independent usage claim")
        return "S3", reasons
    return "S4", ["no verified claim about the source"]


def reproduction_grade(fit, rows, stated_method=False):
    """Reproduction R1-R4 (review section 3.3, D-039 tolerances).

    fit: fit.fit_model() result on `rows`, or None. rows: the fitted rows, each with `own` (from the source's own
    table, D-037.3) and `rounds` (the table rounds or truncates beyond the minute). stated_method: a complete
    method (a Fajr and an Isha value) stated by verified primary claims of the source, not only by apps or blogs.
      R1  every residual within tolerance at >= 2 cities x >= 3 seasons of the source's own table, the windows
          of every seasonal rule covered, and every out-of-sample test within tolerance
      R2  every residual within tolerance at one city over >= R2_MIN_MONTHS months (>= R_MIN_ROWS rows)
      R3  a stated method only; or a fit of fewer months or rows; or a fit of a copy of the table
      R4  no usable model
    Returns (grade, reasons, tolerance)."""
    tol = R_TOLERANCE_ROUNDED if any(r.get("rounds") for r in rows or []) else R_TOLERANCE
    reasons = []
    worst = (fit or {}).get("residuals", {}).get("worst")
    if fit and worst is not None:
        within = abs(worst) <= tol
        own = all(r.get("own") for r in rows)
        if not within:
            reasons.append(f"the fitted model misses the table by {worst} min (tolerance {tol})")
        elif not own:
            reasons.append("fit of a copy, not of the source's own table")
        else:
            cities, seasons, months = fit.get("cities") or [], fit.get("seasons") or [], fit.get("months") or []
            rules = (fit.get("model") or {}).get("seasonal") or []
            uncovered = [s.get("name") or "rule" for s in rules
                         if not any(any(w["from"] <= r["date"] <= w["to"] for w in s.get("windows") or []) for r in rows)]
            oos = fit.get("out_of_sample") or []
            oos_bad = [o["train"] for o in oos if o.get("test_worst") is None or abs(o["test_worst"]) > tol]
            if len(cities) >= R1_MIN_CITIES and len(seasons) >= R1_MIN_SEASONS and not uncovered and oos and not oos_bad:
                return "R1", [f"own table reproduced within {tol} min at {len(cities)} cities x {len(seasons)} seasons, "
                              "validated out of sample"], tol
            if len(cities) >= R1_MIN_CITIES:
                if len(seasons) < R1_MIN_SEASONS:
                    reasons.append(f"{len(seasons)} season(s); R1 needs {R1_MIN_SEASONS}")
                if uncovered:
                    reasons.append(f"no rows inside the seasonal windows of {uncovered}")
                if oos_bad:
                    reasons.append(f"out-of-sample test beyond {tol} min when trained on {oos_bad}")
            if len(months) >= R2_MIN_MONTHS and fit.get("rows", 0) >= R_MIN_ROWS:
                return "R2", [f"own table reproduced within {tol} min over {len(months)} months"] + reasons, tol
            reasons.append(f"fit over {len(months)} month(s) and {fit.get('rows')} rows (R2 needs "
                           f"{R2_MIN_MONTHS} months and {R_MIN_ROWS} rows)")
            return "R3", reasons, tol
    if stated_method:
        return "R3", reasons + ["a stated method, not reproduced from the source's own table"], tol
    if fit and worst is not None and abs(worst) <= tol:
        return "R3", reasons, tol
    return "R4", reasons + ["no usable model"], tol


def combined_grade(standing, reproduction):
    """A = S1-S2 and R1-R2; B = S1-S2 and R3, or S3 and R1-R2; C = S3 and R3, or R4; D = S4 (plan step 4)."""
    if standing == "S4":
        return "D"
    if reproduction == "R4":
        return "C"
    strong_s, strong_r = standing in ("S1", "S2"), reproduction in ("R1", "R2")
    if strong_s and strong_r:
        return "A"
    if strong_s or strong_r:
        return "B"
    return "C"
