# Prod crash: Railway `rizzumex` (2026-12-25)

- [x] Read crash logs: `ModuleNotFoundError: No module named 'psycopg'`
- [x] Root cause: unpinned `sqlalchemy>=2.0.0` resolved to 2.1 on the 2026-10-12 rebuild. 2.1 uses psycopg 3 for `postgresql://` URLs; we ship psycopg2
- [x] Pin `sqlalchemy>=2.0.0,<2.1` in `requirements.txt` and `backend/requirements.txt`
- [x] Verify: crash reproduced on 2.1.10, app boots and `/health` returns 200 on 2.0.59
- [ ] Set `OPENAI_API_KEY` on Railway (prod only has `GEMINI_API_KEY`)
- [x] Deployed a071c87b, `/health` 200

## Review
- Tests: 423 passed, 30 failed, 1 collection error; identical set with and without the pin.
- The crashed deployment was a CLI upload ("Migrate AI provider to Gemini 3.6 Flash") whose source is not in this folder or on GitHub. Deploying this folder replaces it with the OpenAI version.
- Separate bug: `idx_learning_items_tags` is a btree index on a JSON column, so `init_db()` fails on an empty Postgres database.

# Google sign-in and slow dashboard (2026-12-25)

- [x] Sign-in cause 1: backend crashed (see above)
- [x] Sign-in cause 2: prod database unreachable. Supabase answers "tenant/user not found" and the project's hostnames no longer resolve, so the project is paused or deleted
- [x] Google client ID is fine: the button loads for uplyft.pro and www.uplyft.pro
- [x] Dashboard cause: Railway is in US West, the database in Mumbai; `/dashboard/summary` made about ten sequential queries, inside `async def` handlers that blocked every other request; one 2 MB JS bundle
- [x] Backend: sync handlers for auth + dashboard, session and user loaded in one query, 10s Google clock-skew allowance
- [x] Backend: dropped the invalid btree index on `learning_items.tags`, so tables can be created on a fresh Postgres database
- [x] Frontend: dashboard renders at once, only fetches the streak it uses, pages are split into chunks, clear message when the server is unreachable; a missing page file reloads once, then shows an error
- [x] Supabase project restored: 57 users, schema matches the code, sign-in and dashboard queries pass read-only against it
- [x] Railway: moved to Singapore, start command set to `api.index:app` in the service settings
- [x] Deployed a071c87b (deployment 6530e671): SUCCESS, "Database initialized successfully", API answers from uplyft.pro
- [x] Real Google sign-in confirmed in the prod logs

## Review
Simulated 220 ms (US West) and 60 ms (Singapore) round trips to the database:
- Blank spinner 2.9s -> none; all cards 4.5s -> 1.1s (US West) / 0.3s (Singapore); repeat sign-in 3.4s -> 1.0s (Singapore only)
- First-load JS 2,095 KB -> 323 KB, plus about 370 KB for the dashboard
- Tests: the same 30 failures and 1 collection error as before

# Tailor to JD free for the hackathon (2026-12-25)

- [x] No plan or credits needed for any Tailor step (`/analyze`, `/analyze/auto-select-keywords`, `/analyze/tailor-with-keywords`, recommendations); sign-in still required to tailor
- [x] Keyword popup opened off-screen: `.page-transition` kept its transform after the animation
- [ ] After the hackathon: set `TAILOR_IS_FREE = false` in `frontend/src/config/pricing.js` and `TAILOR_IS_FREE=false` on Railway
- [x] Moved off `gpt-4o` and `gpt-4o-mini` before their 2027-01-14 shutdown

# All AI calls on gpt-6-luna (2026-12-25)

- [x] One setting (`openai_model`) for every call; reasoning off, because gpt-6 rejects `temperature` otherwise; `max_completion_tokens` instead of `max_tokens`
- [x] LLM ATS score imported a missing module and always returned 30; now calls the model
- [x] Tested live: analyze, auto-select, tailor, rating, insights, enhance, text and image parsing, web search. Test suite unchanged (same 30 failures, 1 error)

# Enhance: template download and job search handoff (2026-12-26)

- [x] Download Resume opens the shared template picker (the one Tailor used through Resume Builder until fb82a24), then the browser's Save as PDF window
- [x] The download parses without the account, so it never overwrites the saved Resume Builder draft
- [x] Detailed Job Search stores the enhanced resume in the job search section, replacing the old file and results; the page used to ignore the file it was sent
- [x] Notes when no edits are accepted, and lists any lines a template left out
- [x] Picker no longer sits under the navbar; Modern Sidebar no longer prints a blank second page; an email address is no longer read as a website
- [x] Awards, Publications and Volunteer were dropped by the parser on `main`; fixed by the Resume Builder work pushed after this. All 8 templates keep every section, older drafts open, and drafts survive a reload

## Review
- Chromium run of all 8 templates, the job search handoff and the Resume Builder export; PDFs checked by eye
- Backend suite: same 30 failures and 1 collection error as before the change; 3 new tests pass

# Tailor to JD barely changed the resume (2026-12-26)

- [x] Analysis always hit its 24s limit (needs 25-32s; same timeout in the prod logs), so cover letters and interview questions were blank. It now runs as two parallel calls without the unused resume rewrite, and keeps whichever succeeds
- [x] Rewrites never saw the posting, and any changed word was thrown out. They now use the posting, then pass fact checks in code (numbers, tools, names, seniority, scale) and a second AI check, with one retry
- [x] Parser: Word bullets were lost, wrapped PDF lines were edited in halves, bullet glyphs landed at the end of a line, and sparse single-column pages were split into two columns
- [x] PDF export cut every line at 100 characters; it now wraps and handles non-Latin names
- [x] Page: non-technical postings had no way to tailor. Full Enhancement is the default and needs no keyword, there is an Accept all button, and a failed AI call says so

## Review
- Live runs on 8 resume and posting pairs (PDF, Word, two-column, no bullets; engineering, marketing, nursing, the demo resume), plus Chromium runs from upload to the exported PDF
- Backend suite: no new failures against `main`; new tests in `backend/tests/test_tailor_to_jd.py`
- "Keywords & Grammar Only" still changes skill names only. Enhance keeps its stricter word check

# Tailor download: template picker (2026-12-26)

- [x] Download PDF in Tailor opens the same picker as Enhance; both use `useTemplateDownload`, and it leaves the saved Resume Builder draft alone
- [x] Examples added in Tailor printed under the last job, crediting them to the wrong employer; they now get their own "Additional Experience" entry
- [x] Section headings stay with their content across pages; no stray comma in Modern Sidebar when an entry has no company

## Review
- Chromium: live Tailor run from upload to PDF in all 8 templates, added examples, blocked popup, server error, Enhance, job search handoff, Resume Builder export
- Backend suite: no new failures against `main`; new tests in `backend/tests/test_additional_experience.py`
