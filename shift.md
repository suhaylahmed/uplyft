# Railway to Supabase Migration Guide

## Overview
You're migrating your FastAPI backend from Railway to Supabase (which already hosts your PostgreSQL database). This guide provides exact steps to complete the migration.

---

## Phase 1: Prepare Supabase Environment

### Step 1.1: Get Supabase Connection String
1. Go to [supabase.com](https://supabase.com) and log into your project
2. Navigate to **Settings → Database**
3. Copy the **Connection string** (URI format)
4. Should look like: `postgresql://postgres.xxxxx:password@xxxxx.supabase.co:5432/postgres`
5. **Save this for later** - you'll need it

### Step 1.2: Verify Database Schema on Supabase
1. In Supabase dashboard, go to **SQL Editor**
2. Verify all your tables exist (users, resumes, etc.)
3. If tables don't exist, run your migration files from `backend/alembic/versions/`
4. Execute migrations locally or directly in Supabase SQL editor

---

## Phase 2: Update Backend Configuration

### Step 2.1: Update Environment Variables
1. Open `backend/.env` (if it exists) or create it
2. Add/update the following:
   ```
   DATABASE_URL=postgresql://postgres.xxxxx:password@xxxxx.supabase.co:5432/postgres
   ENVIRONMENT=production
   CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
   OPENAI_API_KEY=sk-...
   OPENAI_MODEL=gpt-4o
   RAPIDAPI_KEY=...
   GOOGLE_CLIENT_ID=...
   MAX_RETRIES=3
   SESSION_EXPIRE_DAYS=7
   ```
3. **Replace the Supabase connection string** with your actual one from Step 1.1

### Step 2.2: Verify requirements.txt
The file `backend/requirements.txt` already has PostgreSQL drivers (`psycopg2-binary`). No changes needed.

### Step 2.3: Update Procfile (if using traditional hosting)
Your `backend/Procfile` is already correct:
```
web: uvicorn app.main:app --host 0.0.0.0 --port $PORT
```
No changes needed.

---

## Phase 3: Choose Your Hosting for Backend

### Option A: Deploy to Vercel (Recommended - Serverless)

#### A.1: Create Vercel Project
1. Go to [vercel.com](https://vercel.com)
2. Import your GitHub repository
3. Select `resumex` as the project name
4. Framework: **Other**

#### A.2: Set Environment Variables in Vercel
1. Go to **Settings → Environment Variables**
2. Add all variables from Step 2.1:
   - `DATABASE_URL` (your Supabase connection string)
   - `OPENAI_API_KEY`
   - `OPENAI_MODEL`
   - `RAPIDAPI_KEY`
   - `GOOGLE_CLIENT_ID`
   - `CORS_ORIGINS`
   - `MAX_RETRIES`
   - `SESSION_EXPIRE_DAYS`

#### A.3: Configure Vercel Build Settings
1. Go to **Settings → Build & Development Settings**
2. Set:
   - **Build Command**: `pip install -r backend/requirements.txt`
   - **Output Directory**: (leave empty)
   - **Install Command**: (leave empty)
3. Create `api/index.py` as entry point (or verify it exists)

#### A.4: Deploy
1. Click **Deploy**
2. Wait for deployment to complete
3. Your API will be at: `https://yourdomain.vercel.app`

---

### Option B: Deploy to Railway (Alternative)

#### B.1: Create Railway Project
1. Go to [railway.app](https://railway.app)
2. Create new project
3. Deploy from GitHub or Docker

#### B.2: Add Supabase PostgreSQL Service
1. In Railway project, click **Add Service**
2. Select **PostgreSQL**
3. Railway will create a database (ignore it, you're using Supabase)

#### B.3: Set Environment Variables in Railway
1. Go to **Variables** tab
2. Add all environment variables from Step 2.1
3. Make sure `DATABASE_URL` points to your **Supabase** database

#### B.4: Configure Start Command
Your `railway.json` or Railway settings should have:
```
web: uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

#### B.5: Deploy
1. Push changes to GitHub
2. Railway auto-deploys
3. View logs to verify connection to Supabase

---

## Phase 4: Update Frontend API Endpoint

### Step 4.1: Update Frontend Configuration
1. Open `frontend/src/config/api.js` (or similar)
2. Change API URL from Railway to your new hosting:
   ```javascript
   // Old
   const API_BASE = 'https://your-railway-app.up.railway.app'
   
   // New (Vercel example)
   const API_BASE = 'https://yourdomain.vercel.app'
   ```
3. Or use environment variable:
   ```javascript
   const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'
   ```

### Step 4.2: Update Frontend Environment Variables
1. Create `frontend/.env.production`:
   ```
   VITE_API_URL=https://yourdomain.vercel.app
   ```
2. Deploy frontend to Vercel

---

## Phase 5: Testing & Validation

### Step 5.1: Test Database Connection
1. In your new hosting (Vercel/Railway), go to **Logs**
2. Look for: `INFO: Uvicorn running on http://0.0.0.0:PORT`
3. No "database connection failed" errors should appear

### Step 5.2: Test API Endpoints
1. Visit `https://your-new-domain.com/docs` (FastAPI Swagger)
2. Try `/health` or similar endpoint
3. Verify data is being retrieved from Supabase

### Step 5.3: Test Authentication
1. Go to your frontend
2. Try Google login flow
3. Verify users are saved to Supabase (check **Database → Users table** in Supabase)

### Step 5.4: Test Full Resume Flow
1. Create/upload a resume
2. Edit, enhance, tailor features
3. Verify all data saves to Supabase

---

## Phase 6: Cleanup

### Step 6.1: Deactivate Railway Backend (Optional)
1. Go to Railway dashboard
2. Either keep as backup or delete the project
3. Keep Railway disabled but don't delete in case you need to roll back

### Step 6.2: Update DNS (if using custom domain)
1. If you have a custom domain, update DNS records:
   - **For Vercel**: Point to Vercel's nameservers or CNAME
   - **For Railway**: Point to Railway's domain
2. Allow 24-48 hours for propagation

### Step 6.3: Update Documentation
1. Update `README.md` with new backend URL
2. Update any deployment docs referencing Railway

---

## Troubleshooting

### Connection String Issues
- **Error**: `could not translate host name`
  - Solution: Verify Supabase connection string is correct
  - Copy from Supabase **Settings → Database** again

- **Error**: `role "postgres" does not exist`
  - Solution: Check database credentials in connection string
  - Verify username and password are correct

### CORS Errors
- **Error**: `Access to XMLHttpRequest blocked by CORS policy`
  - Solution: Update `CORS_ORIGINS` in environment variables
  - Must include your frontend domain exactly as it appears in browser
  - Example: `https://app.example.com,https://www.example.com`

### Timeout/Slow Connection
- **Error**: `Connection timeout`
  - Solution: Supabase may have connection limits
  - In Railway: Increase `pool_size` in `backend/app/db/database.py`
  - Check Supabase **Database → Connection String** for connection pooling settings
  - Consider using PgBouncer (Supabase add-on)

### Table Not Found
- **Error**: `relation "table_name" does not exist`
  - Solution: Run migrations on Supabase
  - Use Alembic: `alembic upgrade head`
  - Or manually run SQL from `backend/alembic/versions/`

---

## Summary of Changes

| Item | Before (Railway) | After (Supabase) |
|------|-----------------|------------------|
| **Database** | Railway PostgreSQL | Supabase PostgreSQL |
| **Backend Host** | Railway | Vercel or Railway |
| **Database URL** | railway.internal | supabase.co |
| **Connection** | Railway internal | Public (with password) |
| **Scaling** | Vertical | Auto (Supabase) |
| **Cost** | Railway pricing | Supabase pricing + hosting |

---

## Final Checklist

- [ ] Supabase connection string retrieved
- [ ] Database schema verified on Supabase
- [ ] `.env` file updated with Supabase credentials
- [ ] Environment variables set in Vercel/Railway
- [ ] Backend deployed to new hosting
- [ ] Frontend API endpoint updated
- [ ] `/docs` endpoint accessible
- [ ] Authentication flow tested
- [ ] Data persists to Supabase
- [ ] Full app workflow tested
- [ ] Old Railway backend disabled/archived
- [ ] DNS records updated (if using custom domain)
- [ ] Team notified of new URLs

---

## Quick Reference Commands

```bash
# Test database connection locally
python -c "from sqlalchemy import create_engine; engine = create_engine(os.getenv('DATABASE_URL')); print('Connection successful!' if engine.connect() else 'Failed')"

# Run migrations
cd backend
alembic upgrade head

# Test API locally
uvicorn app.main:app --reload

# Check environment variables
env | grep -i database
env | grep -i openai
```

---

## Need Help?

- **Supabase docs**: https://supabase.com/docs
- **FastAPI deployment**: https://fastapi.tiangolo.com/deployment/
- **Vercel Python support**: https://vercel.com/docs/runtimes/python
- **Railway docs**: https://docs.railway.app
