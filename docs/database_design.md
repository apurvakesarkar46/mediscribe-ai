# Database Design (18 Relational Tables)

Managed via SQLAlchemy 2.0 ORM (`backend/app/models/entities.py`) and Alembic migrations (`backend/migrations/`).

## Core Clinical & Platform Tables (16)
1. `roles` — `administrator`, `doctor`, `clinical_reviewer`
2. `users` — auth credentials (`hashed_password`), email verification, role FK
3. `doctor_profiles` — specialization, registration number, department, hospital, language
4. `patients` — unique `patient_code`, demographics, medical history, allergies, medications, archival flag
5. `consultations` — unique `consultation_code`, patient/doctor FKs, language, status lifecycle, consent flag
6. `consent_records` — explicit audit trail of patient consent before audio/AI processing
7. `audio_recordings` — private storage path, checksum SHA-256, duration, sample rate, validation status
8. `transcriptions` — versioned ASR outputs preserving `original_text` alongside `edited_text`
9. `transcript_segments` — timestamps, speaker label (`Doctor`/`Patient`/`Unknown`), confirmation flag, confidence
10. `extracted_clinical_entities` — 11 categories with `negation`, `temporality`, `certainty`, duration, dosage, frequency
11. `clinical_notes` — structured SOAP sections, medication JSON, safety flags, original AI JSON snapshot
12. `clinical_note_versions` — immutable edit history snapshots
13. `review_records` — reviewer approval/rejection decisions and comments
14. `generated_reports` — ReportLab PDF metadata & approval status at export time
15. `audit_logs` — who did what, when, and on which resource (no PHI logged)
16. `processing_jobs` — background/pipeline job tracking with status, attempts, and errors

## Chatbot Tables (2)
17. `chat_conversations` — per-user threads optionally attached to a `patient_id` or `consultation_id`
18. `chat_messages` — user & assistant messages with provider name and grounded `sources_json`
