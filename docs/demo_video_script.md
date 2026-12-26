# Demo Video Narration Script (3–4 Minutes)

- **0:00–0:20 — Intro & Problem:** Clinicians spend hours writing OPD notes across English, Hindi, and Kannada. MediScribe AI converts doctor-patient consultations into verified SOAP notes with an embedded clinical chatbot.
- **0:20–0:45 — Login & Dashboard:** Sign in with the synthetic doctor account. Show real-time database metrics: patients, consultations, completed notes, pending reviews, monthly bar chart, and language pie chart.
- **0:45–1:10 — Patient & Consultation:** Register a fictional patient, view their profile, and create a new OPD consultation confirming verbal consent and selecting English, Hindi, or Kannada.
- **1:10–1:45 — Audio Recording / Upload:** Record live consultation audio with pause/resume/playback, or upload a WAV/MP3/WebM file and show server-side validation.
- **1:45–2:15 — Multilingual Transcription:** Run ASR, inspect detected language, confidence banner, edit the transcript, and update Doctor/Patient speaker labels.
- **2:15–2:45 — Medical NLP & SOAP:** Extract the 11 clinical entity categories (showing negation, temporality, dosage, vitals), then generate a grounded SOAP draft.
- **2:45–3:15 — Editor, Approval & Chatbot:** Compare against the original AI draft, edit a field (version history), approve the note, and ask the **AI Clinical Chatbot** about the patient's allergies and SOAP summary.
- **3:15–3:40 — PDF & Analytics:** Generate and download the ReportLab OPD PDF report, then show updated analytics and admin audit logs.
- **3:40–4:00 — Architecture & Wrap-up:** Summarize FastAPI + React + PostgreSQL + modular ASR/NLP/LLM design and Docker setup.
