# Uplyft

Uplyft helps applicants review a resume for a target role, improve wording, and tailor it to a job using evidence from their actual work. The public `/demo` route uses a fictional applicant. Live tools use the existing sign-in flow.

## Run locally

Use Python 3.12 and Node 24. Install the backend requirements from the project root and the frontend packages from `frontend/`.

```sh
python -m pip install -r requirements.txt
python -m uvicorn api.index:app --port 8000
```

```sh
cd frontend
npm ci
VITE_API_BASE_URL=http://localhost:8000 npm run dev
```

Open http://localhost:5173. The `/demo` sample needs no keys or sign-in, only the frontend.

## APIs and keys you need

| Service | Needed for | Variables | Where to get it |
| --- | --- | --- | --- |
| **OpenAI** (required) | Starting the backend and every AI feature: rating, enhancing and tailoring | `OPENAI_API_KEY` | [OpenAI API keys](https://platform.openai.com/api-keys). Your account needs API credit and access to `gpt-6-luna`; set `OPENAI_MODEL` and `RESUME_PARSE_MODEL` to use another model. |
| **Google OAuth** (required to sign in) | Signing in, which the live tools need | `GOOGLE_CLIENT_ID` (backend) and `VITE_GOOGLE_CLIENT_ID` (frontend), with the same value | [Google Cloud credentials](https://console.cloud.google.com/apis/credentials). Create a Web application client ID and add `http://localhost:5173` as an authorized JavaScript origin. |
| JSearch on RapidAPI (optional) | Backup job search. The main search uses JobSpy, which needs no key. | `RAPIDAPI_KEY` | [JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) |
| Supabase Storage (optional) | Download links for resumes saved in Supabase | `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_BUCKET` (default `resumes`) | [Supabase](https://supabase.com/dashboard) project settings. Also run `pip install supabase`. |
| Razorpay (optional) | Payments. Not needed while free access is on. | `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | [Razorpay dashboard](https://dashboard.razorpay.com) |

For a local run, create these two files. Never commit them.

`backend/.env`

```sh
OPENAI_API_KEY=your-openai-key
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
```

`frontend/.env.local`

```sh
VITE_API_BASE_URL=http://localhost:8000
VITE_GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
```

Restart both servers after changing these files.

- **Database:** nothing to set up locally. Without `DATABASE_URL`, the app creates a SQLite file in `backend/data/`. Set it to a PostgreSQL URL when you deploy.
- **Deploying:** set `ENVIRONMENT=production`, a random `SECRET_KEY` of at least 32 characters with upper case, lower case and digits, and `CORS_ORIGINS` with your frontend URL.
- **Pricing:** signed-in users get free access by default, with no end date. Set `FREE_ACCESS=false` on the backend to restore normal pricing.

[`backend/.env.example`](backend/.env.example) lists more settings. Copy only the lines you need, because its placeholder values are not usable as they are.

## ForgeHacks work

The existing Uplyft app includes document parsing, resume tools, job search, ranking, and dashboard workflows. The ForgeHacks changes add a public sample, an access switch, evidence linked to job requirements and role benchmarks, reviewed resume edits, and direct PDF export.

Resume Rating uses a versioned role benchmark. Tailor uses text from the posting. Enhance uses the current resume and only carries Rating context forward when the file matches. The edit review shows evidence and lets users approve each edit. Code recomputes coverage against the same job requirements.

Uplyft’s job search uses the open-source JobSpy dependency to retrieve listings. Uplyft provides the resume integration, filters, ranking, and user interface.

In 14 labeled synthetic examples, the new evidence check matched all 14 labels, compared with 7 for the previous keyword check. These examples cover aliases, punctuation, negation, and related tools.

For a walkthrough, open the sample, compare one job requirement with a resume excerpt, and download the sample PDF. Then show live Rating on the same profile, an edit in Enhance, and a missing skill that remains a gap in Tailor.
