# Privacy, Security & Deployment Guide

## Security Controls Implemented
- **Password Hashing:** bcrypt via Passlib (no plaintext passwords ever stored).
- **JWT Auth & RBAC:** Short-lived access tokens + refresh tokens; role guards for `administrator`, `doctor`, and `clinical_reviewer`.
- **Login Throttling:** Sliding-window failed-attempt limiter (`LOGIN_MAX_ATTEMPTS` / `LOGIN_WINDOW_SECONDS`).
- **Private File Storage:** Audio files and PDF reports are stored outside static web roots and streamed only via authenticated, ownership-checked endpoints.
- **Audio Validation:** Extension allow-list, MIME validation, magic-byte header checks, zero-byte rejection, size & duration caps.
- **PHI-Redacted Logging:** Custom logging filter strips emails and bearer tokens from application logs.
- **Consent & Audit Trail:** Explicit `consent_records` and immutable `audit_logs`.
- **DPDP Awareness:** Designed with data minimization, consent capture, and retention archival in mind. Obtain formal legal, clinical safety, and cybersecurity review before handling real patient data in India or any jurisdiction.

## Deployment Options
- **Frontend:** Vercel or Render Static Site (`frontend/` → build command `npm run build`, output `dist`, env `VITE_API_BASE_URL=https://<your-backend>/api`).
- **Backend:** Render or Railway Docker Web Service (`backend/Dockerfile`), paired with Managed PostgreSQL (`DATABASE_URL=postgresql+psycopg2://...`).
- **Whisper Note:** Heavy Whisper models (`small`/`medium`/`large`) need higher RAM/CPU or GPU instances. On free-tier PaaS hosts, keep `ASR_PROVIDER=local-demo` or call a dedicated GPU ASR microservice.
- **Health Check:** `GET /api/health`
