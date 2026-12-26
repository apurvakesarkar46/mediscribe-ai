# MediScribe AI — Multilingual AI-Powered Clinical Documentation & OPD Intelligence Platform

[![CI](https://img.shields.io/badge/CI-Pytest%20%2B%20Vitest-0F62FE)](.github/workflows/ci.yml)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.12-009688)](backend/)
[![Frontend](https://img.shields.io/badge/Frontend-React%2018%20%7C%20TypeScript%20%7C%20Vite-61DAFB)](frontend/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Clinical Safety Notice:** MediScribe AI is a clinical documentation support tool — **not** an autonomous diagnostic or treatment system. Every AI-generated note remains a `draft` until verified and approved by an authorized clinician. All bundled data and accounts are strictly **synthetic**.

---

## Key Features

- **Authentication & RBAC:** Doctor registration, JWT access/refresh tokens, bcrypt password hashing, login throttling, forgot/reset password flow, email verification endpoint, and roles (`administrator`, `doctor`, `clinical_reviewer`).
- **Doctor Dashboard & Live Analytics:** Real-time metrics and Recharts visualizations computed directly from database records.
- **Patient & OPD Consultation Management:** Unique patient/consultation IDs, duplicate prevention, doctor record isolation, archival, and explicit consent tracking.
- **Audio Recording & Upload:** Browser `MediaRecorder` (start, pause, resume, stop, playback) + WAV/MP3/M4A/WebM/OGG upload with magic-byte, size, and duration validation plus optional FFmpeg 16 kHz WAV conversion.
- **Multilingual Speech Recognition (EN / HI / KN):** Modular adapter supporting `faster-whisper`, `openai-whisper`, direct text entry, and a clearly labeled offline local-demo ASR fallback.
- **Medical NLP Pipeline:** Extracts 11 categories (symptoms, conditions, medications, dosages, duration, frequency, allergies, medical history, vital signs, procedures, follow-up) with **negation, temporality, and uncertainty** detection across English, Hindi, and Kannada.
- **Grounded SOAP Documentation & Review:** Provider-independent LLM service (`local-extractive`, `openai`, `gemini`, `anthropic`, `ollama`) with Pydantic schema validation, retry handling, version comparison, edit history, and approve/reject workflows.
- **Integrated AI Clinical Chatbot Assistant:** Available both as a **floating drawer on every page** and a dedicated **`/chatbot` workspace** with conversation history, patient/consultation chart grounding, source badges, and safety guardrails.
- **OPD PDF Reports:** ReportLab PDF generation stored outside public static directories and downloaded only through authenticated endpoints.
- **Administration & Audit Logs:** Manage users/roles, inspect system health, view failed jobs, and review audit logs.

---

## Synthetic Demo Accounts

Created automatically on first startup (for local demo only — never use in production):

| Role | Email | Password |
| :--- | :--- | :--- |
| Doctor | `doctor@mediscribe.demo` | `DoctorPassword123!` |
| Clinical Reviewer | `reviewer@mediscribe.demo` | `ReviewerPassword123!` |
| Administrator | `admin@mediscribe.demo` | `AdminPassword123!` |

---

## Quick Start — Option A: Run Locally (Without Docker)

### 1. Backend (FastAPI)

**Windows (PowerShell):**
```powershell
cd mediscribe-ai\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**macOS / Linux:**
```bash
cd mediscribe-ai/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

- Interactive Swagger API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/health`
- *(Optional)* Enable live local Whisper ASR & spaCy NLP: `pip install -r requirements-ml.txt`

### 2. Frontend (React + Vite)

Open a **second terminal**:

```bash
cd mediscribe-ai/frontend
npm install
npm run dev
```

- Open the app at: `http://localhost:5173`

*(Vite automatically proxies `/api/*` requests to `http://localhost:8000`.)*

---

## Quick Start — Option B: Run with Docker Compose

```bash
cd mediscribe-ai
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API Docs: `http://localhost:8000/docs`
- PostgreSQL 16: `localhost:5432`

---

## How to Upload This Project to GitHub

1. Create a new empty repository on [GitHub](https://github.com/new) (e.g., `mediscribe-ai`). **Do not** initialize with a README or `.gitignore`.
2. In your project folder (`mediscribe-ai/`), run:
```bash
cd mediscribe-ai
git init
git add .
git commit -m "Initial commit: MediScribe AI full-stack platform with clinical chatbot"
git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/mediscribe-ai.git
git push -u origin main
```
*(Our `.gitignore` automatically excludes `.env`, virtual environments, `node_modules`, databases, audio files, PDFs, and model weights so no secrets or patient data are ever uploaded.)*

---

## Running Tests & Evaluation

**Backend tests (Pytest):**
```bash
cd backend
pytest -v tests
```

**Frontend tests & build (Vitest + Vite):**
```bash
cd frontend
npm run build
npm test
```

**Synthetic 30-sample multilingual evaluation:**
```bash
python scripts/evaluate_dataset.py
```

See [docs/evaluation_report.md](docs/evaluation_report.md) for actual measured results.

---

## Documentation

- [Architecture](docs/architecture.md)
- [Database Design (18 tables)](docs/database_design.md)
- [Evaluation Report (30 synthetic samples)](docs/evaluation_report.md)
- [Privacy, Security & Deployment](docs/privacy_and_security.md)
- [Demo Video Narration Script](docs/demo_video_script.md)

## License

MIT License — see [LICENSE](LICENSE).
