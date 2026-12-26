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

Configure `OPENAI_API_KEY` for writing feedback, `GOOGLE_CLIENT_ID` and `VITE_GOOGLE_CLIENT_ID` for live sign-in, and the deployment's database and storage settings where applicable. Use `FREE_ACCESS=false` on the backend to restore normal pricing. Free access is otherwise on for signed-in users, without a date-based cutoff.

## ForgeHacks work

The existing Uplyft app includes document parsing, resume tools, job search, ranking, and dashboard workflows. The ForgeHacks changes add a public sample, an access switch, evidence linked to job requirements and role benchmarks, reviewed resume edits, and direct PDF export.

Resume Rating uses a versioned role benchmark. Tailor uses text from the posting. Enhance uses the current resume and only carries Rating context forward when the file matches. The edit review shows evidence and lets users approve each edit. Code recomputes coverage against the same job requirements.

Uplyft’s job search uses the open-source JobSpy dependency to retrieve listings. Uplyft provides the resume integration, filters, ranking, and user interface.

In 14 labeled synthetic examples, the new evidence check matched all 14 labels, compared with 7 for the previous keyword check. These examples cover aliases, punctuation, negation, and related tools.

For a walkthrough, open the sample, compare one job requirement with a resume excerpt, and download the sample PDF. Then show live Rating on the same profile, an edit in Enhance, and a missing skill that remains a gap in Tailor.
