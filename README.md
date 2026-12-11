# MedVerify

**Live Application:** https://med-verify-psi.vercel.app/

MedVerify is a full-stack, AI-assisted healthcare triage, medical report OCR, and patient-to-doctor routing platform developed at the **School of Computer Science and Engineering, REVA University**. It connects patient symptom intake and report uploads (via web portals and Twilio WhatsApp webhooks) with role-based dashboards for **Doctors**, **Patients**, and **Administrators**.

## Key Features

- **Role-Based Portals & Authentication:** Separate portals for Doctors, Patients, and Administrators using salted `PBKDF2-HMAC-SHA256` password hashing, 6-digit phone OTP verification, and 7-day bearer tokens validated via `/auth/me`.
- **Medical Report Upload & EasyOCR Extraction:** Authenticated PDF, JPG, and PNG report uploads (up to 15 MB) and image text extraction using `EasyOCR` and `OpenCV`, with automated emergency-keyword scanning.
- **Symptom Triage & Red-Flag Detection:** Rule-based severity classification (`HIGH`, `MEDIUM`, `LOW`) and 17 red-flag symptom checks across web and WhatsApp conversational flows (`SymptomFlow`).
- **Load-Balanced Specialist Routing:** Automated 8-specialty keyword/red-flag scoring (`RoutingService`) with `Emergency Medicine` escalation and capacity-aware doctor selection.
- **Nearby Emergency Facilities:** Optional Google Maps Places & Distance Matrix integration (`VITE_GOOGLE_MAPS_API_KEY`) to locate nearby emergency hospitals.

## Tech Stack

- **Frontend (`healthcare-ai-ui/`):** React 19, Vite, React Router DOM v7, Tailwind CSS v3, Lucide React, Recharts
- **Backend (`backend/`):** Python, FastAPI, Pydantic, Redis (with `FakeRedis` in-memory option for local demos), EasyOCR, OpenCV, Twilio SDK
- **Deployment:** Vercel (frontend + `/api/*` rewrite proxy), Render (`render.yaml`), Docker (`docker-compose.yml`, `backend/Dockerfile`)

## Repository Structure

- `healthcare-ai-ui/` — React + Vite SPA frontend
- `backend/` — FastAPI REST API, WhatsApp webhook orchestrator, OCR/triage services, and Redis persistence
- `vercel.json` — Vercel build and `/api/*` rewrite configuration
- `render.yaml` — Render backend + Redis blueprint
- `docker-compose.yml` — Local Redis container configuration
- `FIXES_AND_ROADMAP.md` — Engineering audit, local demo instructions, and roadmap

## Team Members (REVA University – School of CSE)

| Student Name | SRN |
|---|---|
| N Vignesh | R23EI030 |
| A Kushal | R25EI001 |
| Bhoomika Vijay Navalyal | R26EI801 |
| Mohammad Omar | R25EI028 |

## Local Development Quick Start

### Backend (FastAPI)

```powershell
cd backend
$env:ALLOW_IN_MEMORY_STORE="true"
$env:PYTHONPATH="."
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend (React + Vite)

```powershell
cd healthcare-ai-ui
npm install
npm run dev
```

## Security Configuration

Backend APIs for alerts, dashboard stats, reports, and routing require a bearer
token from `/auth/login` or OTP verification. Frontend protected routes also
validate the saved token through `/auth/me`.

## Redis Requirement

Redis is required for backend startup because auth sessions, alerts, routing,
and reports use shared Redis state. If Redis is unavailable, the backend fails
fast instead of falling back to per-process memory.

Start Redis before launching the backend:

```powershell
docker compose up -d redis
```

If Docker is not available and you installed the Windows Redis fork:

```powershell
Start-Process -FilePath "C:\Users\shrut\AppData\Local\Microsoft\WinGet\Packages\taizod1024.redis-windows-fork_Microsoft.Winget.Source_8wekyb3d8bbwe\Redis-8.8.0-Windows-x64-msys2\redis-server.exe" -ArgumentList '--port','6379','--dir','C:\Users\shrut\OneDrive\Documents\GitHub\MedVerify\.redis-data','--appendonly','yes' -WindowStyle Hidden
```

Use the in-memory fake store only for isolated local tests:

```env
ALLOW_IN_MEMORY_STORE=true
```

Admin access is limited to a maximum of six configured email addresses. Admin
accounts are provisioned from environment configuration so credentials are not
recoverable from source or frontend build artifacts. Configure them in `.env`:

```env
ADMIN_ALLOWED_EMAILS=admin1@hospital.com,admin2@hospital.com,admin3@hospital.com,admin4@hospital.com,admin5@hospital.com,admin6@hospital.com
ADMIN_BOOTSTRAP_USERS=[{"email":"admin1@hospital.com","password":"change-this-password","name":"Admin One"}]
```

Only emails listed in `ADMIN_ALLOWED_EMAILS` and provisioned through
`ADMIN_BOOTSTRAP_USERS` can authenticate as admin. If more than six emails are
configured, admin authentication is rejected. Updating `ADMIN_BOOTSTRAP_USERS`
rotates the stored admin password on the next admin login attempt.

WhatsApp webhooks verify `X-Twilio-Signature` by default. Set these values in
`.env` before exposing `/webhook/whatsapp`:

```env
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_WEBHOOK_PUBLIC_URL=https://your-public-domain/webhook/whatsapp
TWILIO_VALIDATE_WEBHOOK_SIGNATURE=true
```

For local unsigned webhook testing only:

```env
ALLOW_UNSIGNED_TWILIO_WEBHOOK=true
```

## Production Deployment

Vercel should host only the React frontend in `healthcare-ai-ui`. The FastAPI
backend needs a separate host with Redis. This repo includes:

- `vercel.json` for the Vercel frontend build.
- `backend/Dockerfile` for the FastAPI backend.
- `render.yaml` for a Render backend plus Redis blueprint.

### 1. Deploy Backend On Render

1. Push this repo to GitHub.
2. In Render, create a new Blueprint from this repo.
3. Render will create:
   - `medverify-backend`
   - `medverify-redis`
4. Set these Render environment variables on `medverify-backend`:

```env
ADMIN_ALLOWED_EMAILS=admin1@example.com,admin2@example.com
ADMIN_BOOTSTRAP_USERS=[{"email":"admin1@example.com","password":"strong-password","name":"Admin One"}]
TWILIO_VALIDATE_WEBHOOK_SIGNATURE=true
```

Render injects `REDIS_URL` from the Redis service automatically through
`render.yaml`.

### 2. Connect Vercel Frontend To Backend

The frontend calls `/api/*` in production. Vercel proxies those requests to the
Render backend through `vercel.json`:

```json
{
  "source": "/api/:path*",
  "destination": "https://medverify-backend.onrender.com/:path*"
}
```

If your Render service URL is different, update the destination in
`vercel.json` and redeploy Vercel. Do not set `VITE_API_BASE_URL` in Vercel for
production; it is only useful for local frontend testing against a non-default
backend.

For local testing you can add:

```env
VITE_API_BASE_URL=http://localhost:8000
```
