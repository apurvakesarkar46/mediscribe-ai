# MediScribe AI — System Architecture

## High-Level Architecture

```
React 18 + TypeScript + Vite + Tailwind + Recharts
        │  (Axios + JWT Bearer + Auto Refresh Interceptor)
        ▼
FastAPI REST API (/api/*)
  ├── Auth & RBAC (bcrypt, JWT access/refresh, login throttling)
  ├── Patient & OPD Consultation Management (+ Consent Tracking)
  ├── Audio Service (header/size/duration validation, FFmpeg 16kHz WAV conversion)
  ├── Multilingual ASR Service (faster-whisper / openai-whisper / local-demo fallback)
  ├── Medical NLP Service (11 entity categories, EN/HI/KN, negation, temporality)
  ├── LLM SOAP Service (OpenAI / Gemini / Anthropic / Ollama / local-extractive + Pydantic retry)
  ├── Clinical Chatbot Assistant (chart-grounded context Q&A + conversation persistence)
  ├── PDF Documentation Service (ReportLab OPD report stored outside public static dirs)
  ├── Analytics & Administration (live DB aggregations, audit logs, failed jobs)
        │
        ▼
SQLAlchemy 2.0 ORM + Alembic Migrations
  ├── Local Dev: SQLite (zero setup)
  └── Production / Docker: PostgreSQL 16
```

## Key Design Decisions
1. **Provider Independence:** Both `ASR_PROVIDER` and `LLM_PROVIDER` are environment-configured so the app runs offline with deterministic local engines and upgrades to Whisper/GPT/Gemini/Claude/Ollama without changing business logic.
2. **Safety First:** Every AI-generated SOAP note remains a `draft` until reviewed/approved by an authorized doctor or reviewer. Missing data is explicitly separated from denied findings.
3. **Private Storage:** Audio recordings and generated PDFs live under `storage/audio` and `storage/reports` and are streamed only through authenticated endpoints after ownership/RBAC checks.
4. **Integrated Clinical Chatbot:** Available both as a global floating drawer (`ChatbotWidget`) and a full-page workspace (`/chatbot`) with patient/consultation context selection and source badges.
