# AI Study Assistant Deployment Guide

## External services you need

You must create these external services manually:

1. Supabase project
2. Groq API key
3. Vercel project for `frontend`
4. Railway project or service for the backend
5. GitHub repository secrets if you want CI/CD deploy automation

## Required backend environment variables

Copy [.env.example](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/.env.example) to `.env` and fill these values:

- `DATABASE_URL`: Postgres connection string. Local Docker uses `postgresql+asyncpg://postgres:postgres@localhost:5432/ai_study_assistant`
- `SUPABASE_URL`: your Supabase project URL
- `SUPABASE_JWT_SECRET`: Supabase JWT secret from Project Settings -> API
- `SUPABASE_SERVICE_ROLE_KEY`: Supabase service role key from Project Settings -> API
- `GROQ_API_KEY`: Groq API key
- `BACKEND_CORS_ORIGINS`: frontend origins, comma-separated

## Required frontend environment variables

Copy [frontend/.env.example](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/frontend/.env.example) to `frontend/.env.local` and fill these values:

- `NEXT_PUBLIC_SUPABASE_URL`: same Supabase project URL
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`: Supabase anon key
- `NEXT_PUBLIC_API_URL`: backend base URL, for example `http://localhost:8000` locally or your Railway API URL in production

## Supabase manual setup

1. Create a Supabase project.
2. In SQL Editor, run:
   - the Alembic migrations against the database used by the backend
   - [deploy/supabase/setup.sql](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/deploy/supabase/setup.sql)
3. Confirm the `documents` storage bucket exists.

Important: storage uploads in this codebase are performed by the backend using the Supabase `service_role` key. The storage policy script keeps that bucket service-role-only on purpose. If you want direct browser uploads later, the path strategy and storage policies should be redesigned together.

## Local run with Docker

### 1. Start Postgres

```powershell
docker compose up -d postgres
```

### 2. Create backend env file

Create `.env` in the repo root from [.env.example](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/.env.example) and fill the manual values listed above.

### 3. Start backend

```powershell
docker compose up --build backend
```

The backend will run Alembic migrations on startup and start on `http://localhost:8000`.

### 4. Start frontend

```powershell
cd frontend
npm ci
npm run dev
```

The frontend will run on `http://localhost:3000`.

## Local run without Docker for backend

If you want to use the local Python virtual environment instead of the container:

```powershell
venv\Scripts\Activate.ps1
pip install -e .
alembic upgrade head
uvicorn app.main:app --reload
```

## Production deployment

### Vercel frontend

1. Import the `frontend` directory as a Vercel project.
2. Set the root directory to `frontend`.
3. Add these Vercel environment variables:
   - `NEXT_PUBLIC_SUPABASE_URL`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - `NEXT_PUBLIC_API_URL`
4. [frontend/vercel.json](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/frontend/vercel.json) is already included.

### Railway backend

1. Create a Railway service from this repository.
2. Point the service at the repository root so Railway can use [Dockerfile](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/Dockerfile) and [railway.toml](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/railway.toml).
3. Add these Railway variables:
   - `DATABASE_URL`
   - `SUPABASE_URL`
   - `SUPABASE_JWT_SECRET`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `SUPABASE_STORAGE_BUCKET`
   - `GROQ_API_KEY`
   - `BACKEND_CORS_ORIGINS`
   - `APP_ENV=production`
   - `APP_DEBUG=false`
4. Railway will start the service on `/health`-checked deploys.

## GitHub Actions secrets

If you want automated deploys from GitHub Actions, add these repository secrets:

- `VERCEL_DEPLOY_HOOK_URL`: Vercel deploy hook URL for the frontend project
- `RAILWAY_TOKEN`: Railway token for CLI deploys
- `RAILWAY_SERVICE_ID`: optional, if you want the workflow to target a specific Railway service

The included workflows are:

- [.github/workflows/ci.yml](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/.github/workflows/ci.yml): backend import validation + frontend production build
- [.github/workflows/deploy-frontend-vercel.yml](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/.github/workflows/deploy-frontend-vercel.yml): triggers a Vercel deploy hook
- [.github/workflows/deploy-backend-railway.yml](C:/Users/akank/Documents/Codex/2026-04-21-you-are-building-a-production-grade/.github/workflows/deploy-backend-railway.yml): deploys to Railway using `railway up`

## Minimum manual keys you must provide

- Supabase URL
- Supabase anon key
- Supabase service role key
- Supabase JWT secret
- Groq API key
- Database URL for the deployed backend

## Notes

- `docker-compose.yml` is only for local infrastructure. Supabase Auth and Storage are still external.
- The backend container runs `alembic upgrade head` before `uvicorn`.
- The CI workflow validates import/build health, but there are no automated tests in the repo yet.
