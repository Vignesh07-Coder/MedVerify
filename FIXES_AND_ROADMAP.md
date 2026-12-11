# MedVerify — Engineering Fixes, Audit & Roadmap

This document summarizes the current state of **MedVerify**, what was wired up for the minimal working demo, and the exact technical, security, and product fixes needed next.

---

## 1. Running the Minimal Demo Locally

### Backend (FastAPI)
From `MedVerify/backend`:
```powershell
$env:ALLOW_IN_MEMORY_STORE="true"
$env:PYTHONPATH="."
..\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```
- **Note:** `ALLOW_IN_MEMORY_STORE=true` uses `FakeRedis` so you don't need a local Redis server for demos. For production, use a real Redis instance and remove `ALLOW_IN_MEMORY_STORE=true`.
- **Swagger Docs:** `http://127.0.0.1:8000/docs`

### Frontend (React + Vite)
From `MedVerify/healthcare-ai-ui`:
```powershell
npm install
npm run dev
```
- Opens at `http://localhost:5173`.

---

## 2. What Was Fixed for the Demo
1. **`backend/app/main.py`**:
   - Mounted all missing routers (`auth`, `alerts`, `patients`, `reports`, `routing`, `dashboard`, `whatsapp`, `ai_ocr`).
   - Replaced `allow_origins=["*"]` with `settings.cors_allowed_origins` and `settings.cors_allowed_origin_regex`.
   - Fixed `/health` so `ocr_loaded` reflects `ocr_service.reader is not None` instead of hardcoding `True`.
2. **`backend/app/api/alerts.py`**:
   - Replaced the in-memory `alerts_db = []` demo list with `AlertService` (Redis-backed).
   - Restored `GET /alerts/active` and `POST /alerts/{alert_id}/ack` required by `healthcare-ai-ui/src/services/api.js`, protected by `require_roles("doctor", "admin")`.

---

## 3. P0 — Critical Security & Deployment Fixes (Do Before Any Real Users)

1. **Remove `.env` from Git & Rotate All Credentials**
   - `.env` is currently tracked in Git (`git ls-files .env`) and contains `ADMIN_BOOTSTRAP_USERS` plaintext emails/passwords and `ALLOW_DEV_OTP=true`.
   - **Fix:** `git rm --cached .env`, rotate all admin passwords, and keep `.env` strictly local / in Render environment variables.
2. **Secure `/ai-ocr/*` Endpoints**
   - `backend/app/api/ai_ocr.py` currently has no authentication (`get_current_user` / `require_roles`).
   - **Fix:** Add auth dependencies and file size/type validation.
3. **Replace Local Disk Uploads (`backend/uploads/`)**
   - `backend/app/api/reports.py` writes uploaded reports to local container disk, which is wiped on Render/Docker redeploys.
   - **Fix:** Move report storage to S3 / Cloudflare R2 / GCS (`ap-south-1` Mumbai) with signed URLs or authenticated streaming.
4. **Replace Redis-Only Persistence with a Real Database**
   - Currently `auth_service.py`, `alert_service.py`, `report_service.py`, and `routing_service.py` store all records as plaintext JSON in Redis hashes and run `hvals` full-table scans on every request.
   - **Fix:** Move persistent entities (users, patients, reports, alerts, routing assignments) to PostgreSQL, encrypt sensitive PII/PHI, and keep Redis only for short-lived sessions/OTPs/caching.
5. **Add Rate Limiting & Auth Hardening**
   - Add rate limiting on `/auth/login`, `/auth/otp/request`, and 6-digit `/auth/otp/verify`.
   - Add `/auth/logout` to revoke bearer tokens in Redis.
   - Stop storing auth tokens in `localStorage` if moving to production (prefer `HttpOnly`, `Secure`, `SameSite` cookies).
6. **Fix `backend/Dockerfile` & Dependencies**
   - `Dockerfile` copies `app ./app` but `static/` is at `backend/static/` (and `main.py` checks `backend/static/`).
   - Remove unused/dev packages (`pytest`, `black`, `ruff`, `isort`, `openai`, `tiktoken`, `pandas`) from production `requirements.txt` or split into `requirements-dev.txt`.

---

## 4. P1 — Backend Functional Gaps & Bugs

1. **WhatsApp Integration (`backend/app/api/whatsapp.py`, `ai_integration.py`, `flows/`)**
   - `whatsapp.py` passes a throwaway `{}` dict as `session` to `AIFlowIntegration`, so `ocr_text` and `symptoms` are immediately lost. Wire it to `SessionManager`.
   - `AIFlowIntegration.extract_symptoms_from_text` returns `["general discomfort"]` whenever no keyword matches, causing every non-empty message to trigger symptom triage.
   - `whatsapp.py` downloads `media_urls[0]` without Twilio Basic Auth credentials, without `raise_for_status()`, and without URL allowlist validation (SSRF risk if signature verification is disabled).
   - `ReportFlow` and `DoctorFlow` are stubs returning placeholder strings.
2. **OCR & Summarization (`backend/app/services/ocr_service.py`)**
   - `TriageService.analyze_symptoms` is an exact lowercase keyword matcher and ignores `age` and `duration`.
   - `SummarizationService.summarize` only checks a few substrings (`"bp"`, `"sugar"`, `"abnormal"`) and slices `text[:300]`—no actual structured extraction or LLM integration exists yet.
   - `extract_ocr` in `ai_ocr.py` runs synchronous CPU-bound `easyocr` inside an `async def` route, blocking the FastAPI event loop. Run it in a threadpool (`run_in_threadpool`) or background worker.
3. **Empty Test Suite & Dead Files**
   - `backend/tests/` is empty. Add pytest tests for `/auth/*`, `/reports/*`, `/alerts/*`, and `/routing/*`.
   - Clean up 0-byte stub files: `app/api/emergency.py`, `app/api/pateints.py`, `app/adapters/redis_adapter.py`, `app/core/logging.py`, `app/models/alert.py`.

---

## 5. P1/P2 — Frontend Mocked Features & Bugs (`healthcare-ai-ui`)

### Currently Mocked / Local-Only (Need Real Backend or Removal)
- `StatsCards.jsx`: Hardcoded trends (`+2`, `-5%`), `"ICU Occupancy": "Live"`, `"Discharged Patients": 0`.
- `DailyStats.jsx` & `Performance.jsx`: Hardcoded `"96%"` AI accuracy and synthetic metrics; timeframe buttons don't change data.
- `ExportData.jsx` & `Dashboard.jsx` (`Export summary`): Fake `setTimeout` banner with no actual file export.
- `DecisionPanel.jsx`: Hardcoded empty arrays `[]`; `Save Notes` only lives in React state.
- `PatientProfile.jsx` & `AIRecommendations.jsx`: Accept/Reject writes only to `localStorage` (with conflicting schemas `"accept"` vs `"accepted"`).
- `PatientDashboard.jsx`: Treatment, medication schedule, doctor notes, and AI summary cards are static placeholders (only **Live Reports** is connected).
- `PatientSettings.jsx`, `EditProfile.jsx`, `Help.jsx`, `Support.jsx`: Forms do not persist to the backend.
- `AmbulanceTracking.jsx`: Fleet feed is `"Not connected"`.

### Frontend Bugs to Fix
- `LandingPage.jsx`: `"Learn More"` links to `/about`, which is wrapped in `<ProtectedRoute allowedRole="doctor">`, redirecting visitors to `/role`.
- `TimelinePage.jsx`: Splits history strings on `" - "`, while `api.js` joins them with `": "`, leaving descriptions blank. Also missing `patients` in `useMemo` dependency arrays (`TimelinePage.jsx`, `PatientHistory.jsx`).
- `Topbar.jsx` -> `Patients.jsx`: Topbar passes `state: { searchTerm }`, but `Patients.jsx` never reads it.
- `PatientProfile.jsx`: Renders `<a href={selectedReport.url}>` directly instead of `openReportFile()` (which sends the Bearer token).
- `api.js`: Does not clear session / redirect on `401 Unauthorized`; `AuthContext.jsx` calls `JSON.parse` on boot without `try/catch`.
- `RoleSelection.jsx`: Fix UTF-8 mojibake `"Continue as Admin â†’"`.

---

## 6. Product & Privacy Direction (India Market)
- **Avoid high-liability clinical diagnosis / AI treatment advice** (CDSCO SaMD & malpractice risk).
- **Focus on the low-risk, high-ROI wedge:** WhatsApp-based pre-visit report/prescription digitization & structured chronological intake for doctors + automated clinic follow-up reminders.
- **Privacy Architecture (DPDP Act 2023):**
  - The clinic/hospital is the **Data Fiduciary** (owns the WhatsApp Business Account & patient consent); MedVerify is the **Data Processor**.
  - Support **ephemeral auto-purge (TTL)** or **stateless push-to-clinic-storage** in India (`ap-south-1`), with zero third-party AI training on patient data.
