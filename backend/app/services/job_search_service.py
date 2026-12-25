"""
Job Search Service — powered by JobSpy with production hardening.

Integrations:
- QueryCache: prevents redundant scraping within TTL window
- ScraperQueue: stagers requests to avoid burst traffic
- ProxyManager: sticky proxy sessions with cooldown
- LinkedInPlaywrightAdapter: Playwright fallback for LinkedIn
- ScraperMetrics: structured observability

JobSpy scrapes LinkedIn, Indeed, Glassdoor, Google, ZipRecruiter, Bayt, and
Naukri directly. This module exposes a single async `scrape_jobs()` coroutine
that the route layer calls; all heavy lifting runs in a thread-pool executor so
it never blocks the event loop.

Security note: JobSpy is a library that makes outbound HTTP requests to public
job board websites only. No user-supplied URLs are fetched by this module.
"""

import asyncio
import html
import importlib.util
import logging
import math
import re
import time
import uuid
from functools import partial
from typing import Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


def is_jobspy_installed() -> bool:
    """Return whether the deployed environment can import python-jobspy."""
    return importlib.util.find_spec("jobspy") is not None

# ---------------------------------------------------------------------------
# Country → JobSpy parameter mapping
# ---------------------------------------------------------------------------

COUNTRY_MAP: dict[str, dict] = {
    "US":            {"country_indeed": "USA",          "sites": ["linkedin", "indeed", "glassdoor", "google", "zip_recruiter"]},
    "IN":            {"country_indeed": "India",         "sites": ["linkedin", "naukri", "indeed"]},
    "INDIA":         {"country_indeed": "India",         "sites": ["linkedin", "naukri", "indeed"]},
    "UK":            {"country_indeed": "UK",            "sites": ["linkedin", "indeed", "glassdoor"]},
    "UNITED KINGDOM":{"country_indeed": "UK",            "sites": ["linkedin", "indeed", "glassdoor"]},
    "CA":            {"country_indeed": "Canada",        "sites": ["linkedin", "indeed", "glassdoor"]},
    "CANADA":        {"country_indeed": "Canada",        "sites": ["linkedin", "indeed", "glassdoor"]},
    "AU":            {"country_indeed": "Australia",     "sites": ["linkedin", "indeed"]},
    "AUSTRALIA":     {"country_indeed": "Australia",     "sites": ["linkedin", "indeed"]},
    "DE":            {"country_indeed": "Germany",       "sites": ["linkedin", "indeed"]},
    "GERMANY":       {"country_indeed": "Germany",       "sites": ["linkedin", "indeed"]},
    "FR":            {"country_indeed": "France",        "sites": ["linkedin", "indeed"]},
    "FRANCE":        {"country_indeed": "France",        "sites": ["linkedin", "indeed"]},
    "NL":            {"country_indeed": "Netherlands",   "sites": ["linkedin", "indeed"]},
    "NETHERLANDS":   {"country_indeed": "Netherlands",   "sites": ["linkedin", "indeed"]},
    "CH":            {"country_indeed": "Switzerland",   "sites": ["linkedin", "indeed"]},
    "SWITZERLAND":   {"country_indeed": "Switzerland",   "sites": ["linkedin", "indeed"]},
    "SE":            {"country_indeed": "Sweden",        "sites": ["linkedin", "indeed"]},
    "SWEDEN":        {"country_indeed": "Sweden",        "sites": ["linkedin", "indeed"]},
    "ES":            {"country_indeed": "Spain",         "sites": ["linkedin", "indeed"]},
    "SPAIN":         {"country_indeed": "Spain",         "sites": ["linkedin", "indeed"]},
    "IT":            {"country_indeed": "Italy",         "sites": ["linkedin", "indeed"]},
    "ITALY":         {"country_indeed": "Italy",         "sites": ["linkedin", "indeed"]},
    "PL":            {"country_indeed": "Poland",        "sites": ["linkedin", "indeed"]},
    "POLAND":        {"country_indeed": "Poland",        "sites": ["linkedin", "indeed"]},
    "SG":            {"country_indeed": "Singapore",     "sites": ["linkedin", "indeed"]},
    "SINGAPORE":     {"country_indeed": "Singapore",     "sites": ["linkedin", "indeed"]},
    "JP":            {"country_indeed": "Japan",         "sites": ["linkedin", "indeed"]},
    "JAPAN":         {"country_indeed": "Japan",         "sites": ["linkedin", "indeed"]},
    "AE":            {"country_indeed": "United Arab Emirates", "sites": ["linkedin", "bayt", "indeed"]},
    "UAE":           {"country_indeed": "United Arab Emirates", "sites": ["linkedin", "bayt", "indeed"]},
    "MX":            {"country_indeed": "Mexico",        "sites": ["linkedin", "indeed"]},
    "MEXICO":        {"country_indeed": "Mexico",        "sites": ["linkedin", "indeed"]},
    "BR":            {"country_indeed": "Brazil",        "sites": ["linkedin", "indeed"]},
    "BRAZIL":        {"country_indeed": "Brazil",        "sites": ["linkedin", "indeed"]},
    "AR":            {"country_indeed": "Argentina",     "sites": ["linkedin", "indeed"]},
    "ARGENTINA":     {"country_indeed": "Argentina",     "sites": ["linkedin", "indeed"]},
    "NZ":            {"country_indeed": "New Zealand",   "sites": ["linkedin", "indeed"]},
    "NEW ZEALAND":   {"country_indeed": "New Zealand",   "sites": ["linkedin", "indeed"]},
    "IE":            {"country_indeed": "Ireland",       "sites": ["linkedin", "indeed"]},
    "IRELAND":       {"country_indeed": "Ireland",       "sites": ["linkedin", "indeed"]},
    "BE":            {"country_indeed": "Belgium",       "sites": ["linkedin", "indeed"]},
    "BELGIUM":       {"country_indeed": "Belgium",       "sites": ["linkedin", "indeed"]},
    "AT":            {"country_indeed": "Austria",       "sites": ["linkedin", "indeed"]},
    "AUSTRIA":       {"country_indeed": "Austria",       "sites": ["linkedin", "indeed"]},
    "DK":            {"country_indeed": "Denmark",       "sites": ["linkedin", "indeed"]},
    "DENMARK":       {"country_indeed": "Denmark",       "sites": ["linkedin", "indeed"]},
    "NO":            {"country_indeed": "Norway",        "sites": ["linkedin", "indeed"]},
    "NORWAY":        {"country_indeed": "Norway",        "sites": ["linkedin", "indeed"]},
    "PT":            {"country_indeed": "Portugal",      "sites": ["linkedin", "indeed"]},
    "PORTUGAL":      {"country_indeed": "Portugal",      "sites": ["linkedin", "indeed"]},
    "GR":            {"country_indeed": "Greece",        "sites": ["linkedin", "indeed"]},
    "GREECE":        {"country_indeed": "Greece",        "sites": ["linkedin", "indeed"]},
    "HU":            {"country_indeed": "Hungary",       "sites": ["linkedin", "indeed"]},
    "HUNGARY":       {"country_indeed": "Hungary",       "sites": ["linkedin", "indeed"]},
    "CZ":            {"country_indeed": "Czech Republic","sites": ["linkedin", "indeed"]},
    "CZECH REPUBLIC":{"country_indeed": "Czech Republic","sites": ["linkedin", "indeed"]},
    "RO":            {"country_indeed": "Romania",       "sites": ["linkedin", "indeed"]},
    "ROMANIA":       {"country_indeed": "Romania",       "sites": ["linkedin", "indeed"]},
    "KR":            {"country_indeed": "South Korea",   "sites": ["linkedin", "indeed"]},
    "SOUTH KOREA":   {"country_indeed": "South Korea",   "sites": ["linkedin", "indeed"]},
    "ZA":            {"country_indeed": "South Africa",  "sites": ["linkedin", "indeed"]},
    "SOUTH AFRICA":  {"country_indeed": "South Africa",  "sites": ["linkedin", "indeed"]},
    "SA":            {"country_indeed": "Saudi Arabia",  "sites": ["linkedin", "bayt", "indeed"]},
    "SAUDI ARABIA":  {"country_indeed": "Saudi Arabia",  "sites": ["linkedin", "bayt", "indeed"]},
}

_DEFAULT_COUNTRY_PARAMS = {"country_indeed": "USA", "sites": ["linkedin", "indeed", "glassdoor"]}


# ---------------------------------------------------------------------------
# Job Type mapping (frontend value → JobSpy job_type string)
# ---------------------------------------------------------------------------

JOB_TYPE_MAP: dict[str, Optional[str]] = {
    "fulltime":   "fulltime",
    "full-time":  "fulltime",
    "parttime":   "parttime",
    "part-time":  "parttime",
    "internship": "internship",
    "intern":     "internship",
    "all":        None,
    "all types":  None,
    "":           None,
}

# ---------------------------------------------------------------------------
# Work mode → is_remote mapping
# ---------------------------------------------------------------------------

WORK_MODE_IS_REMOTE: dict[str, Optional[bool]] = {
    "remote":    True,
    "hybrid":    None,
    "onsite":    False,
    "on-site":   False,
    "on_site":   False,
    "all modes": None,
    "all":       None,
    "":          None,
}

# ---------------------------------------------------------------------------
# Experience level → search query modifier
# ---------------------------------------------------------------------------

EXPERIENCE_MAP: dict[str, str] = {
    "fresher (0 years)": "entry level fresher",
    "0 – 1 year":        "entry level junior",
    "0-1 year":          "entry level junior",
    "0 - 1 year":        "entry level junior",
    "1 – 3 years":       "junior",
    "1-3 years":         "junior",
    "1 - 3 years":       "junior",
    "3 – 5 years":       "mid level",
    "3-5 years":         "mid level",
    "3 - 5 years":       "mid level",
    "5 – 8 years":       "senior",
    "5-8 years":         "senior",
    "5 - 8 years":       "senior",
    "8+ years":          "senior staff principal",
    "0":  "entry level fresher",
    "1":  "entry level junior",
    "2":  "junior",
    "5":  "mid level",
    "7":  "senior",
    "10": "senior staff principal",
}

# ---------------------------------------------------------------------------
# Currency symbols per country_indeed value
# ---------------------------------------------------------------------------

CURRENCY_MAP: dict[str, str] = {
    "USA": "$", "Canada": "CA$", "UK": "£", "Australia": "A$",
    "New Zealand": "NZ$", "Japan": "¥", "India": "₹", "South Korea": "₩",
    "Germany": "€", "France": "€", "Netherlands": "€", "Switzerland": "CHF",
    "Sweden": "kr", "Norway": "kr", "Denmark": "kr", "Spain": "€",
    "Italy": "€", "Poland": "zł", "Belgium": "€", "Austria": "€",
    "Ireland": "€", "Portugal": "€", "Greece": "€", "Hungary": "Ft",
    "Czech Republic": "Kč", "Romania": "lei", "Singapore": "S$",
    "UAE": "AED", "United Arab Emirates": "AED", "Saudi Arabia": "SAR",
    "Brazil": "R$", "Mexico": "MX$", "Argentina": "ARS", "South Africa": "R",
}

COUNTRY_DISPLAY_NAMES: dict[str, str] = {
    "USA": "United States",
    "UK": "United Kingdom",
    "UAE": "United Arab Emirates",
}

COUNTRY_LOCATION_KEYWORDS: dict[str, set[str]] = {
    "USA": {
        "united states", "usa", "u.s.", "u.s.a.", "america",
        "new york", "san francisco", "los angeles", "seattle", "austin",
        "boston", "chicago", "dallas", "denver", "atlanta", "miami",
        "california", "texas", "florida", "washington", "illinois",
        "massachusetts", "colorado", "georgia", "new jersey",
    },
    "India": {
        "india", "bengaluru", "bangalore", "mumbai", "delhi", "new delhi",
        "hyderabad", "pune", "chennai", "gurugram", "gurgaon", "noida",
        "kolkata", "ahmedabad", "kochi", "cochin", "trivandrum",
        "thiruvananthapuram", "karnataka", "maharashtra", "telangana",
        "tamil nadu", "uttar pradesh", "haryana", "kerala", "gujarat",
    },
    "UK": {"united kingdom", "uk", "england", "scotland", "wales", "london", "manchester", "edinburgh", "birmingham"},
    "Canada": {"canada", "toronto", "vancouver", "montreal", "ottawa", "calgary", "ontario", "british columbia", "quebec"},
    "Australia": {"australia", "sydney", "melbourne", "brisbane", "perth", "adelaide", "victoria", "new south wales"},
    "Germany": {"germany", "deutschland", "berlin", "munich", "hamburg", "frankfurt", "cologne", "bavaria"},
    "France": {"france", "paris", "lyon", "marseille", "toulouse"},
    "Netherlands": {"netherlands", "amsterdam", "rotterdam", "utrecht", "eindhoven"},
    "Singapore": {"singapore"},
    "Japan": {"japan", "tokyo", "osaka", "kyoto", "yokohama"},
    "United Arab Emirates": {"united arab emirates", "uae", "dubai", "abu dhabi", "sharjah"},
    "Saudi Arabia": {"saudi arabia", "riyadh", "jeddah"},
    "New Zealand": {"new zealand", "auckland", "wellington"},
    "Ireland": {"ireland", "dublin", "cork", "galway"},
    "Switzerland": {"switzerland", "zurich", "geneva", "basel", "lausanne"},
    "Sweden": {"sweden", "stockholm", "gothenburg", "malmo"},
    "Spain": {"spain", "madrid", "barcelona", "valencia"},
    "Italy": {"italy", "rome", "milan", "turin"},
    "Poland": {"poland", "warsaw", "krakow", "wroclaw"},
    "Mexico": {"mexico", "mexico city", "guadalajara", "monterrey"},
    "Brazil": {"brazil", "sao paulo", "rio de janeiro", "brasilia"},
    "Argentina": {"argentina", "buenos aires"},
    "Belgium": {"belgium", "brussels", "antwerp"},
    "Austria": {"austria", "vienna", "graz"},
    "Denmark": {"denmark", "copenhagen", "aarhus"},
    "Norway": {"norway", "oslo", "bergen"},
    "Portugal": {"portugal", "lisbon", "porto"},
    "Greece": {"greece", "athens", "thessaloniki"},
    "Hungary": {"hungary", "budapest"},
    "Czech Republic": {"czech republic", "czechia", "prague"},
    "Romania": {"romania", "bucharest", "cluj"},
    "South Korea": {"south korea", "korea", "seoul", "busan"},
    "South Africa": {"south africa", "johannesburg", "cape town", "pretoria"},
}

_REMOTE_LOCATION_KEYWORDS = {"remote", "work from home", "wfh", "anywhere"}
_REMOTE_TEXT_KEYWORDS = _REMOTE_LOCATION_KEYWORDS | {"fully remote", "telecommute", "distributed"}
_HYBRID_TEXT_KEYWORDS = {"hybrid", "partial remote", "partially remote"}
_ONSITE_TEXT_KEYWORDS = {"on-site", "onsite", "in-office", "in office", "office-based"}
_PART_TIME_KEYWORDS = {"part-time", "part time", "parttime", "casual"}
_INTERNSHIP_KEYWORDS = {"intern", "internship", "trainee", "apprentice", "graduate program"}
_CACHE_SCHEMA_VERSION = "jobs-v2-linkedin-filters"
_LINKEDIN_JOB_ID_RE = re.compile(r"(?:/view/|currentJobId=|jobs-)(\d{7,})|^li_(\d{7,})$|^(\d{7,})$")
_LINKEDIN_GUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.linkedin.com/jobs/search/",
}


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def safe_str(val) -> str:
    if val is None:
        return ""
    if isinstance(val, float) and math.isnan(val):
        return ""
    return str(val).strip()


def _contains_keyword(text: str, keywords: set[str]) -> bool:
    text_low = f" {text.lower()} "
    for keyword in keywords:
        kw = keyword.lower().strip()
        if not kw:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", text_low):
            return True
    return False


def _linkedin_location_for_country(country_indeed: str) -> str:
    return COUNTRY_DISPLAY_NAMES.get(country_indeed, country_indeed)


def _country_keywords(country_indeed: str) -> set[str]:
    display_name = _linkedin_location_for_country(country_indeed)
    return (
        COUNTRY_LOCATION_KEYWORDS.get(country_indeed)
        or COUNTRY_LOCATION_KEYWORDS.get(display_name)
        or {country_indeed.lower(), display_name.lower()}
    )


def _job_matches_country(job: dict, country_indeed: str) -> bool:
    location = safe_str(job.get("location", ""))
    if not location:
        return True

    location_low = location.lower()
    wanted_keywords = _country_keywords(country_indeed)
    if _contains_keyword(location_low, wanted_keywords):
        return True

    for other_country, other_keywords in COUNTRY_LOCATION_KEYWORDS.items():
        if other_country == country_indeed or other_country == _linkedin_location_for_country(country_indeed):
            continue
        if _contains_keyword(location_low, other_keywords):
            return False

    # Keep ambiguous locations like "Remote" or bare city names when the
    # source search was already scoped by country.
    return True


def _job_matches_work_mode(job: dict, work_mode_key: str) -> bool:
    if work_mode_key in ("", "all", "all modes"):
        return True

    title = safe_str(job.get("title", ""))
    location = safe_str(job.get("location", ""))
    description = safe_str(job.get("description", ""))
    explicit_mode = safe_str(job.get("work_mode", "")).lower()
    text = f"{title} {location} {description[:1000]}".lower()
    is_remote = bool(job.get("is_remote"))
    has_remote = is_remote or explicit_mode == "remote" or _contains_keyword(text, _REMOTE_TEXT_KEYWORDS)
    has_hybrid = explicit_mode == "hybrid" or _contains_keyword(text, _HYBRID_TEXT_KEYWORDS)
    has_onsite = explicit_mode in {"on-site", "onsite"} or _contains_keyword(text, _ONSITE_TEXT_KEYWORDS)

    if work_mode_key == "remote":
        return has_remote and not has_hybrid
    if work_mode_key == "hybrid":
        return has_hybrid
    if work_mode_key in {"onsite", "on-site", "on_site"}:
        return has_onsite or (not has_remote and not has_hybrid)
    return True


def _job_matches_job_type(job: dict, job_type_key: str) -> bool:
    if job_type_key in ("", "all", "all types"):
        return True

    title = safe_str(job.get("title", ""))
    job_type = safe_str(job.get("job_type", ""))
    description = safe_str(job.get("description", ""))
    text = f"{job_type} {title} {description[:1000]}".lower()

    has_part_time = _contains_keyword(text, _PART_TIME_KEYWORDS)
    has_internship = _contains_keyword(text, _INTERNSHIP_KEYWORDS)
    has_full_time = _contains_keyword(text, {"full-time", "full time", "fulltime", "permanent", "regular"})

    if job_type_key in {"fulltime", "full-time", "full_time"}:
        return has_full_time or not (has_part_time or has_internship)
    if job_type_key in {"parttime", "part-time", "part_time"}:
        return has_part_time
    if job_type_key in {"internship", "intern"}:
        return has_internship
    return True


def _extract_linkedin_job_id(row: dict) -> Optional[str]:
    candidates = [
        safe_str(row.get("job_url", "")),
        safe_str(row.get("job_url_direct", "")),
        safe_str(row.get("id", "")),
    ]

    for candidate in candidates:
        if not candidate:
            continue
        match = _LINKEDIN_JOB_ID_RE.search(candidate)
        if match:
            return next(group for group in match.groups() if group)
        if "linkedin.com" in candidate.lower():
            numeric_ids = re.findall(r"\d{7,}", candidate)
            if numeric_ids:
                return numeric_ids[-1]
    return None


def _parse_linkedin_job_detail_html(html_text: str) -> dict:
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        logger.warning("beautifulsoup4 is not installed; cannot parse LinkedIn detail HTML")
        return {}

    soup = BeautifulSoup(html_text, "html.parser")

    def _text(selector: str) -> str:
        element = soup.select_one(selector)
        if not element:
            return ""
        lines = [line.strip() for line in element.get_text("\n").splitlines()]
        return html.unescape("\n".join(line for line in lines if line))

    description = ""
    for selector in (
        ".show-more-less-html__markup",
        ".description__text",
        ".jobs-description__content",
        "section.description",
        ".description",
    ):
        description = _text(selector)
        if description:
            break

    details = {
        "description": description,
        "title": _text(".top-card-layout__title"),
        "company": _text(".topcard__org-name-link") or _text(".top-card-layout__card .topcard__flavor"),
        "location": _text(".topcard__flavor--bullet"),
        "date_posted": "",
        "job_type": "",
    }

    date_el = soup.select_one("time[datetime]")
    if date_el:
        details["date_posted"] = safe_str(date_el.get("datetime", ""))[:10]

    for item in soup.select(".description__job-criteria-item"):
        label = _text_from_element(item.select_one("h3")).lower()
        value = _text_from_element(item.select_one("span"))
        if "employment type" in label:
            details["job_type"] = value

    return {key: value for key, value in details.items() if value}


def _text_from_element(element) -> str:
    if not element:
        return ""
    lines = [line.strip() for line in element.get_text("\n").splitlines()]
    return html.unescape("\n".join(line for line in lines if line))


async def _fetch_linkedin_job_detail(
    client: httpx.AsyncClient,
    job_id: str,
) -> dict:
    url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
    response = await client.get(url)
    if response.status_code != 200:
        logger.debug("LinkedIn detail fetch returned HTTP %s for job_id=%s", response.status_code, job_id)
        return {}
    return _parse_linkedin_job_detail_html(response.text)


async def _enrich_linkedin_descriptions(raw_rows: list[dict], max_jobs: int = 25) -> int:
    missing_rows = [
        row for row in raw_rows
        if "linkedin" in safe_str(row.get("site", "")).lower()
        and not safe_str(row.get("description", ""))
        and _extract_linkedin_job_id(row)
    ][:max_jobs]

    if not missing_rows:
        return 0

    semaphore = asyncio.Semaphore(3)

    async def _enrich_one(row: dict) -> bool:
        job_id = _extract_linkedin_job_id(row)
        if not job_id:
            return False
        async with semaphore:
            try:
                detail = await _fetch_linkedin_job_detail(client, job_id)
            except Exception as exc:
                logger.debug("LinkedIn detail enrichment failed for job_id=%s: %s", job_id, exc)
                return False

        if not detail.get("description"):
            return False

        for key in ("description", "job_type", "date_posted", "title", "company", "location"):
            if detail.get(key) and not safe_str(row.get(key, "")):
                row[key] = detail[key]
        row["description"] = detail["description"]
        return True

    timeout = httpx.Timeout(12.0, connect=5.0)
    async with httpx.AsyncClient(
        headers=_LINKEDIN_GUEST_HEADERS,
        timeout=timeout,
        follow_redirects=True,
    ) as client:
        results = await asyncio.gather(*(_enrich_one(row) for row in missing_rows), return_exceptions=True)

    enriched_count = sum(1 for result in results if result is True)
    if enriched_count:
        logger.info("LinkedIn HTTP enrichment filled descriptions for %d/%d jobs", enriched_count, len(missing_rows))
    return enriched_count


def _parse_proxy_pool(proxy_value: Optional[str]) -> list[str]:
    if not proxy_value:
        return []
    return [proxy.strip() for proxy in proxy_value.split(",") if proxy.strip()]


def derive_work_mode(is_remote: Optional[bool], description: str, location: str) -> str:
    desc_lower = (description or "").lower()
    loc_lower  = (location or "").lower()
    if is_remote is True:
        return "Remote"
    if "hybrid" in desc_lower or "hybrid" in loc_lower:
        return "Hybrid"
    return "On-site"


def _format_salary(row: dict, currency_symbol: str) -> str:
    min_amt  = row.get("min_amount")
    max_amt  = row.get("max_amount")
    interval = safe_str(row.get("salary_interval", "")).lower()

    def _fmt(amount) -> Optional[str]:
        try:
            n = float(amount)
            if math.isnan(n):
                return None
            if interval in ("yearly", "year", "annual", "annually"):
                return f"{currency_symbol}{int(n):,} / yr"
            if interval in ("monthly", "month"):
                return f"{currency_symbol}{int(n):,} / mo"
            if interval in ("hourly", "hour"):
                return f"{currency_symbol}{n:.2f} / hr"
            return f"{currency_symbol}{int(n):,}"
        except (TypeError, ValueError):
            return None

    min_str = _fmt(min_amt) if min_amt not in (None, "") else None
    max_str = _fmt(max_amt) if max_amt not in (None, "") else None

    if min_str and max_str:
        min_bare = min_str.rsplit(" /", 1)[0]
        return f"{min_bare} – {max_str}"
    if min_str:
        return min_str
    if max_str:
        return max_str

    salary_str = safe_str(row.get("salary_source", ""))
    return salary_str if salary_str else "Not specified"


# ---------------------------------------------------------------------------
# Core synchronous JobSpy call (runs inside executor)
# ---------------------------------------------------------------------------

def _run_jobspy(
    search_term: str,
    sites: list[str],
    country_indeed: str,
    location: str,
    job_type: Optional[str],
    is_remote: Optional[bool],
    results_wanted: int,
    proxies: list[str],
    fetch_linkedin_descriptions: bool,
) -> list[dict]:
    """
    Synchronous wrapper around jobspy.scrape_jobs().
    Returns a list of raw row dicts (converted from the DataFrame).
    """
    try:
        from jobspy import scrape_jobs
    except ImportError as exc:
        logger.error("python-jobspy is not installed: %s", exc)
        return []

    kwargs: dict = {
        "site_name":       sites,
        "search_term":     search_term,
        "location":        location,
        "results_wanted":  results_wanted,
        "country_indeed":  country_indeed,
        "verbose":         0,
        "user_agent":      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "linkedin_fetch_description": fetch_linkedin_descriptions,
    }
    if job_type is None and is_remote is None:
        kwargs["hours_old"] = 168
    if job_type is not None:
        kwargs["job_type"] = job_type
    if is_remote is not None:
        kwargs["is_remote"] = is_remote
    if proxies:
        kwargs["proxies"] = proxies

    try:
        df = scrape_jobs(**kwargs)
    except Exception as exc:
        logger.warning("JobSpy scrape_jobs raised: %s", exc)
        return []

    if df is None or (hasattr(df, "empty") and df.empty):
        logger.info("JobSpy returned empty DataFrame for '%s'", search_term)
        return []

    rows = []
    try:
        for _, row in df.iterrows():
            rows.append(dict(row))
    except Exception as exc:
        logger.warning("Error iterating JobSpy DataFrame: %s", exc)

    return rows


# ---------------------------------------------------------------------------
# Main public coroutine — with cache, queue, and Playwright fallback
# ---------------------------------------------------------------------------

async def scrape_jobs(
    field: str,
    category: str,
    experience: str,
    country: str,
    job_type: str,
    work_mode: str,
    results_wanted: int = 20,
) -> list[dict]:
    """
    Scrape jobs using JobSpy with production hardening layers.

    Flow:
    1. Check query cache → return cached if fresh
    2. Submit to scraper queue for staggered execution
    3. Run JobSpy in thread pool
    4. If LinkedIn returned 0 results, try Playwright fallback
    5. Normalize, filter, cache, return
    """
    settings = get_settings()
    start_time = time.time()

    # ── Import infrastructure services ────────────────────────────────────
    from app.services.query_cache import get_query_cache
    from app.services.query_normalizer import build_cache_key
    from app.services.scraper_metrics import ScraperMetrics
    from app.services.proxy_manager import get_proxy_manager

    metrics = ScraperMetrics()
    cache = get_query_cache()
    proxy_mgr = get_proxy_manager()

    # ── Build cache key ───────────────────────────────────────────────────
    cache_key = f"{_CACHE_SCHEMA_VERSION}|{build_cache_key(field, country, job_type, work_mode, experience)}"

    # ── Check cache ───────────────────────────────────────────────────────
    cached_results = await cache.get(cache_key)
    if cached_results is not None:
        metrics.record_cache_hit(cache_key)
        logger.info("Cache hit for key=%s, returning %d cached results", cache_key, len(cached_results))
        return cached_results
    metrics.record_cache_miss(cache_key)

    # ── Resolve country params ────────────────────────────────────────────
    country_key = country.strip().upper()
    country_params = COUNTRY_MAP.get(country_key, _DEFAULT_COUNTRY_PARAMS)
    country_indeed = safe_str(
        country_params.get("country_indeed", _DEFAULT_COUNTRY_PARAMS["country_indeed"])
    ) or _DEFAULT_COUNTRY_PARAMS["country_indeed"]
    search_location = _linkedin_location_for_country(country_indeed)
    sites          = country_params.get("sites", _DEFAULT_COUNTRY_PARAMS["sites"])
    currency       = CURRENCY_MAP.get(country_indeed, "$")

    # ── Build search term ─────────────────────────────────────────────────
    exp_modifier = EXPERIENCE_MAP.get(experience.strip().lower(), "")
    if not exp_modifier:
        for key, val in EXPERIENCE_MAP.items():
            if key in experience.lower():
                exp_modifier = val
                break
    search_term = field.replace("&", " and ").strip()

    # ── Map job_type ──────────────────────────────────────────────────────
    jt_key  = job_type.strip().lower()
    jt_val  = JOB_TYPE_MAP.get(jt_key)

    # ── Map work_mode → is_remote ─────────────────────────────────────────
    wm_key       = work_mode.strip().lower()
    is_remote_val = WORK_MODE_IS_REMOTE.get(wm_key)
    filter_hybrid = (wm_key == "hybrid")

    # ── Use ProxyManager instead of raw env parsing ───────────────────────
    proxy_pool = proxy_mgr.get_proxy_for_jobspy()
    proxy_in_use = bool(proxy_pool)

    logger.info(
        "JobSpy search | field=%r exp=%r | term=%r | country=%s | location=%s | sites=%s | "
        "job_type=%s | is_remote=%s | results=%d | proxy_used=%s | proxy_count=%d | cache_key=%s",
        field, experience, search_term, country_indeed, search_location, sites,
        jt_val, is_remote_val, results_wanted, proxy_in_use, len(proxy_pool), cache_key,
    )

    # ── JobSpy Execution (via queue for stagger) ──────────────────────────
    loop    = asyncio.get_running_loop()
    raw_rows: list[dict] = []
    last_exc: Optional[Exception] = None

    if settings.is_hosted_environment and not proxy_in_use:
        logger.warning(
            "SCRAPER_PROXY_URL is not configured in a hosted environment. "
            "JobSpy scraping will likely fail or return sparse results on datacenter IPs."
        )

    fetch_linkedin_descriptions = proxy_in_use or not settings.is_hosted_environment
    if not fetch_linkedin_descriptions and "linkedin" in sites:
        logger.info("LinkedIn description fetching disabled for unproxied hosted scrape.")

    for attempt in range(3):
        try:
            fn = partial(
                _run_jobspy, search_term, sites, country_indeed, search_location,
                jt_val, is_remote_val, results_wanted, proxy_pool,
                fetch_linkedin_descriptions,
            )
            raw_rows = await loop.run_in_executor(None, fn)

            if raw_rows:
                # Report proxy success
                for p in proxy_pool:
                    proxy_mgr.report_success(p)
                duration_ms = (time.time() - start_time) * 1000
                metrics.record_request("job_search", duration_ms, success=True)
                logger.info("JobSpy found %d raw results on attempt %d", len(raw_rows), attempt + 1)
                break

            logger.info("JobSpy attempt %d returned 0 rows", attempt + 1)
        except Exception as exc:
            last_exc = exc
            # Report proxy failure on error
            for p in proxy_pool:
                proxy_mgr.report_failure(p, error=str(exc))
            logger.warning("JobSpy attempt %d failed: %s", attempt + 1, exc)

        if attempt < 2:
            await asyncio.sleep(2 + attempt)  # Increasing delay between retries

    if not raw_rows:
        if last_exc:
            logger.error("All JobSpy attempts failed: %s", last_exc)
            duration_ms = (time.time() - start_time) * 1000
            metrics.record_request("job_search", duration_ms, success=False, error=str(last_exc))

    # ── LinkedIn Playwright Fallback ──────────────────────────────────────
    linkedin_rows = [
        r for r in raw_rows
        if "linkedin" in safe_str(r.get("site", "")).lower()
    ]
    linkedin_missing_descriptions = sum(
        1 for r in linkedin_rows
        if not safe_str(r.get("description", ""))
    )
    if linkedin_missing_descriptions:
        await _enrich_linkedin_descriptions(
            raw_rows,
            max_jobs=settings.scraper_max_linkedin_results,
        )
        linkedin_rows = [
            r for r in raw_rows
            if "linkedin" in safe_str(r.get("site", "")).lower()
        ]
        linkedin_missing_descriptions = sum(
            1 for r in linkedin_rows
            if not safe_str(r.get("description", ""))
        )

    needs_linkedin_fallback = (
        len(linkedin_rows) == 0
        or linkedin_missing_descriptions > 0
    )
    if needs_linkedin_fallback and "linkedin" in sites and settings.scraper_playwright_enabled:
        if linkedin_rows:
            logger.info(
                "%d/%d LinkedIn results are missing descriptions, attempting Playwright enrichment...",
                linkedin_missing_descriptions, len(linkedin_rows),
            )
        else:
            logger.info("No LinkedIn results from JobSpy, attempting Playwright fallback...")
        try:
            from app.services.linkedin_playwright_adapter import scrape_linkedin_jobs
            pw_jobs = await scrape_linkedin_jobs(
                keywords=search_term,
                location=search_location,
                max_results=settings.scraper_max_linkedin_results,
                job_type=jt_key,
                work_mode=wm_key,
            )
            if pw_jobs:
                logger.info("Playwright fallback returned %d LinkedIn jobs", len(pw_jobs))
                raw_rows.extend(pw_jobs)
        except Exception as exc:
            logger.warning("LinkedIn Playwright fallback failed: %s", exc)

    if not raw_rows:
        logger.info("No results for '%s' from any source", search_term)
        return []

    # ── Normalise rows ────────────────────────────────────────────────────
    normalised_by_key: dict[str, dict] = {}

    for row in raw_rows:
        try:
            job_id = safe_str(row.get("id", "")) or str(uuid.uuid4())
            title       = safe_str(row.get("title", "")) or "Unknown Position"
            company     = safe_str(row.get("company", "")) or "Unknown Company"
            location    = safe_str(row.get("location", ""))
            description = safe_str(row.get("description", ""))
            job_url     = safe_str(row.get("job_url", ""))
            source      = safe_str(row.get("site", ""))
            dedupe_key  = job_url.lower().rstrip("/") if job_url else f"{source.lower()}:{job_id}"

            date_val = row.get("date_posted")
            if date_val is None or (isinstance(date_val, float) and math.isnan(date_val)):
                date_posted = "N/A"
            else:
                try:
                    date_posted = str(date_val)[:10]
                except Exception:
                    date_posted = "N/A"

            raw_is_remote = row.get("is_remote")
            if raw_is_remote is None or (isinstance(raw_is_remote, float) and math.isnan(raw_is_remote)):
                is_remote_job = False
            else:
                is_remote_job = bool(raw_is_remote)

            salary = _format_salary(row, currency)

            jt_display = safe_str(row.get("job_type", "")) or (job_type if job_type != "all" else "")
            jt_display = jt_display.replace("fulltime", "Full-time").replace("parttime", "Part-time").replace("internship", "Internship")

            work_mode_display = derive_work_mode(is_remote_job, description, location)

            normalised_job = {
                "id":          job_id,
                "title":       title,
                "company":     company,
                "location":    location,
                "description": description,
                "job_url":     job_url,
                "source":      source,
                "date_posted": date_posted,
                "salary":      salary,
                "is_remote":   is_remote_job,
                "job_type":    jt_display,
                "work_mode":   work_mode_display,
            }

            existing = normalised_by_key.get(dedupe_key)
            if existing:
                if not existing.get("description") and description:
                    existing["description"] = description
                    existing["work_mode"] = work_mode_display
                    existing["is_remote"] = is_remote_job
                if (not existing.get("job_type") or existing.get("job_type") == job_type) and jt_display:
                    existing["job_type"] = jt_display
                if not existing.get("date_posted") or existing.get("date_posted") == "N/A":
                    existing["date_posted"] = date_posted
                continue

            normalised_by_key[dedupe_key] = normalised_job
        except Exception as row_exc:
            logger.debug("Skipping malformed row: %s", row_exc)
            continue

    normalised = list(normalised_by_key.values())

    # ── Source-agnostic safety filters ────────────────────────────────────
    # Some providers, especially LinkedIn, do not honor JobSpy's
    # country_indeed parameter. Apply our user-facing filters after
    # normalization so source-specific leaks cannot reach the UI.
    if normalised:
        before = len(normalised)
        normalised = [j for j in normalised if _job_matches_country(j, country_indeed)]
        if len(normalised) != before:
            logger.info("Country safety filter: %d → %d jobs", before, len(normalised))

    if normalised and jt_key not in ("", "all", "all types"):
        before = len(normalised)
        normalised = [j for j in normalised if _job_matches_job_type(j, jt_key)]
        if len(normalised) != before:
            logger.info("Job type safety filter: %d → %d jobs", before, len(normalised))

    if normalised and wm_key not in ("", "all", "all modes"):
        before = len(normalised)
        normalised = [j for j in normalised if _job_matches_work_mode(j, wm_key)]
        if len(normalised) != before:
            logger.info("Work mode safety filter: %d → %d jobs", before, len(normalised))

    # ── Experience post-filter ────────────────────────────────────────────
    if exp_modifier and normalised:
        exp_low = exp_modifier.lower()
        is_junior = "entry" in exp_low or "fresher" in exp_low or "junior" in exp_low
        is_senior = "senior" in exp_low or "staff" in exp_low or "principal" in exp_low or "lead" in exp_low
        is_mid = "mid level" in exp_low

        exclude_keywords = []
        if is_junior:
            exclude_keywords = ["senior", "staff", "principal", "lead", "director", "manager", "head of", "vp"]
        elif is_mid:
            exclude_keywords = ["entry level", "entry-level", "fresher", "intern", "trainee", "student", "director", "head of", "vp"]
        elif is_senior:
            exclude_keywords = ["junior", "entry level", "entry-level", "fresher", "intern", "trainee", "student"]

        if exclude_keywords:
            filtered_exp = []
            for j in normalised:
                title_lower = j["title"].lower()
                if not any(f" {k} " in f" {title_lower} " or title_lower.startswith(f"{k} ") for k in exclude_keywords):
                    filtered_exp.append(j)
            if filtered_exp:
                logger.info("Experience filter: %d → %d jobs", len(normalised), len(filtered_exp))
                normalised = filtered_exp
            else:
                logger.info("Experience filter: no matches found, returning all %d jobs", len(normalised))

    # ── Hybrid post-filter ────────────────────────────────────────────────
    if filter_hybrid and normalised:
        hybrid_jobs = [
            j for j in normalised
            if "hybrid" in j["description"].lower() or "hybrid" in j["location"].lower()
        ]
        if hybrid_jobs:
            logger.info("Hybrid filter: %d → %d jobs", len(normalised), len(hybrid_jobs))
            normalised = hybrid_jobs
        else:
            logger.info("Hybrid filter: no matches found, returning all %d jobs", len(normalised))

    # ── Cache results ─────────────────────────────────────────────────────
    if normalised:
        await cache.set(cache_key, normalised)

    logger.info("JobSpy final output: %d jobs for '%s' (%.1fs)", len(normalised), search_term, time.time() - start_time)
    return normalised
