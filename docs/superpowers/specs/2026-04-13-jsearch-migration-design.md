# JSearch API Migration — Design Spec

## Problem

The current job fetching in `backend/app/routes/jobs.py` uses:
- **python-jobspy** (spawned in a subprocess to isolate tls-client segfaults)
- **3 supplementary free APIs** (Remotive, Arbeitnow, Findwork)
- **Post-scrape country filtering** (keyword-based location matching)
- **Pandas DataFrame processing**

This is fragile (subprocess crashes, unreliable country filtering, inconsistent results) and complex (~900 lines). The existing `backend/app/services/job_search_api.py` already has a partial JSearch API integration that's unused.

## Goal

Replace ALL job scraping/fetching with JSearch API (RapidAPI). Single source of truth, no subprocess hacks, proper server-side filtering via API params.

## Approach

### What Changes

| Component | Current | After |
|-----------|---------|-------|
| `jobs.py` | python-jobspy subprocess + 3 supplementary APIs + country filtering | Single `JobSearchAPI.search_jobs()` call |
| `job_search_api.py` | Exists but unused, needs filter param wiring | Primary job source, all filters mapped |
| `jobs.js` (frontend API) | Sends `remote_only`, no `date_posted` or `job_requirements` | Sends all JSearch-compatible filter params |
| `JobsForYou.jsx` | Client-side job type/work mode filtering | Server-side filtering via JSearch params; light client-side filtering kept as safety net |

### What Gets Removed from `jobs.py`

- All python-jobspy code: `_run_jobspy_scrape()`, `_jobspy_worker()`, subprocess spawning
- All supplementary API functions: `_fetch_remotive_jobs()`, `_fetch_arbeitnow_jobs()`, `_fetch_findwork_jobs()`
- Country post-filtering: `_COUNTRY_LOCATION_KEYWORDS`, `_job_matches_country()`
- Pandas import and DataFrame processing
- `multiprocessing` import
- `aiohttp` import
- `COUNTRY_MAP` (replaced by `JobSearchAPI.COUNTRY_CODES`)
- `_SOURCE_DISPLAY` dict (replaced by `JobSearchAPI._get_source_name()`)
- `_infer_source_from_url()` (JSearch provides `job_publisher` directly)

### What Stays in `jobs.py`

- Pydantic models (`JobListing`, `FindJobsResponse`, `ResumeAnalysis`)
- Resume parsing + analysis flow (ResumeParser, JobMatcher)
- Skills matching logic (profile skills vs job description)
- `_format_job_type()`, `_infer_work_mode()` helpers
- DB persistence for authenticated users
- `/apply` and `/sources` endpoints
- `JOBTYPE_MAP` → replaced with `EMPLOYMENT_TYPE_MAP` for JSearch format
- `COUNTRY_DISPLAY` → kept for any display needs

### Filter Mapping (Frontend → Backend → JSearch)

| Frontend Filter | Backend Param | JSearch Param | Values |
|----------------|---------------|---------------|--------|
| Country dropdown | `country` | `country` (ISO code) | "us", "in", "gb", etc. |
| City text | `city` | Built into `query` string | "Python Developer in Hyderabad" |
| Job Type dropdown | `job_type` | `employment_types` | FULLTIME, PARTTIME, INTERN |
| Work Mode dropdown | `work_mode` | `remote_jobs_only` (for remote) | true/false |
| Experience (from popup) | `target_experience` | `job_requirements` | under_3_years_experience, more_than_3_years_experience, no_experience |
| Date freshness | `date_posted` (new) | `date_posted` | all, today, 3days, week, month |

### Experience Level Mapping

| Popup Value | Label | JSearch `job_requirements` |
|-------------|-------|--------------------------|
| `0` | Fresher | `no_experience` |
| `1` | 0-1 year | `under_3_years_experience` |
| `2` | 1-3 years | `under_3_years_experience` |
| `5` | 3-5 years | `more_than_3_years_experience` |
| `7` | 5-8 years | `more_than_3_years_experience` |
| `10` | 8+ years | `more_than_3_years_experience` |

### Employment Type Mapping

| Frontend `jobType` | JSearch `employment_types` |
|-------------------|--------------------------|
| `fulltime` | `FULLTIME` |
| `parttime` | `PARTTIME` |
| `internship` | `INTERN` |

### Query Construction

JSearch uses a single `query` string that combines role + location:
```
"{search_title} in {city}, {country_display}"
```
Examples:
- "Frontend Engineer in Hyderabad, India"
- "Data Scientist in New York, United States"
- "Software Engineer in India" (no city)

### Pagination

Request `num_pages=3` (JSearch returns ~10 jobs per page = ~30 jobs per search). This is sufficient and avoids burning API quota.

## Files Modified

1. **`backend/app/routes/jobs.py`** — Major rewrite of `/find-matching` endpoint
2. **`backend/app/services/job_search_api.py`** — Add `date_posted` and `remote_jobs_only` params, clean up print statements
3. **`frontend/src/api/jobs.js`** — Add `date_posted` param, send `work_mode` properly
4. **`frontend/src/components/JobsForYou.jsx`** — Add date filter dropdown, send `work_mode` to backend
5. **`requirements.txt`** — Remove `python-jobspy` dependency

## Files NOT Modified

- `backend/scraping/` — These spiders are for certs/docs, not job scraping
- `backend/app/services/job_matcher.py` — Resume analysis unchanged
- `backend/app/services/ats_scorer.py` — ATS scoring unchanged
- `backend/app/config.py` — Already has `rapidapi_key`

## Risk / Manual Attention

- **Rate limits**: JSearch free tier = 200 requests/month. Each search = 1 request. Consider caching.
- **API key required**: Must have `RAPIDAPI_KEY` in `.env` for jobs to work.
- **Pagination**: JSearch returns ~10 jobs/page. `num_pages=3` = ~30 jobs (down from 70 with jobspy).
- **No client-side country filtering needed**: JSearch handles country filtering via ISO codes server-side.
