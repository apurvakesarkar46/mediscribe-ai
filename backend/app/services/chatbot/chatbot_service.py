"""Context-aware Clinical Documentation Chatbot Assistant service.

Grounded in actual database records (patient profile, consultation transcript,
extracted entities, SOAP notes) when context is attached. Supports configured
LLM providers with a transparent, helpful local clinical-assistant mode.
"""
from typing import Any, Dict, List, Optional, Tuple
import re

from app.core.config import get_settings
from app.services.llm.soap_service import llm_service

CHAT_DISCLAIMER = (
    "Clinical documentation assistant only — not a substitute for professional medical judgment, "
    "diagnosis, or treatment decisions. Verify all clinical information against the original record."
)

CHAT_SYSTEM_PROMPT = (
    "You are MediScribe Assistant, an AI clinical documentation helper embedded inside MediScribe AI. "
    "Help doctors navigate OPD workflows, format SOAP notes, review patient consultation records provided "
    "in the context JSON, understand extracted clinical entities, and answer documentation questions. "
    "Never invent patient facts not present in the context. Never prescribe treatments autonomously. "
    "Always keep responses concise, structured, and clinically cautious."
)


class ClinicalChatbotService:
    def reply(
        self,
        *,
        user_message: str,
        history: List[Dict[str, str]],
        clinical_context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, str, List[Dict[str, Any]]]:
        settings = get_settings()
        provider = settings.LLM_PROVIDER.lower().strip()
        sources = self._build_sources(clinical_context)

        # If an external/local LLM provider is configured, use it with full chart grounding
        if provider != "local-extractive" and (settings.LLM_API_KEY or provider == "ollama"):
            try:
                ctx_str = str(clinical_context) if clinical_context else "No specific patient or consultation attached."
                hist_str = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history[-8:])
                prompt = (
                    f"Attached clinical context:\n{ctx_str}\n\n"
                    f"Recent conversation:\n{hist_str}\n\n"
                    f"Doctor's question: {user_message}"
                )
                text = llm_service._call_provider(
                    provider,
                    settings.LLM_MODEL,
                    settings.LLM_API_KEY,
                    settings.LLM_BASE_URL,
                    CHAT_SYSTEM_PROMPT,
                    prompt,
                    settings.LLM_TIMEOUT_SECONDS,
                )
                return text.strip(), f"{provider}:{settings.LLM_MODEL}", sources
            except Exception:
                pass

        # Grounded local clinical assistant (works offline with zero API key!)
        response = self._local_reply(user_message, clinical_context)
        return response, "mediscribe-local-assistant", sources

    def _build_sources(self, ctx: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        sources: List[Dict[str, Any]] = []
        if not ctx:
            return sources
        if ctx.get("patient"):
            p = ctx["patient"]
            sources.append({"type": "patient", "label": f"Patient {p['patient_code']} — {p['full_name']}"})
        if ctx.get("consultation"):
            c = ctx["consultation"]
            sources.append({"type": "consultation", "label": f"Consultation {c['consultation_code']} ({c['status']})"})
        if ctx.get("entities"):
            sources.append({"type": "entities", "label": f"{len(ctx['entities'])} extracted clinical entities"})
        if ctx.get("note"):
            n = ctx["note"]
            sources.append({"type": "soap_note", "label": f"SOAP Note v{n['version']} ({n['status']})"})
        return sources

    def _local_reply(self, message: str, ctx: Optional[Dict[str, Any]]) -> str:
        q = message.lower().strip()

        # Check emergency / safety phrasing
        if any(w in q for w in ["emergency", "chest pain right now", "anaphylaxis", "unresponsive", "stroke now"]):
            return (
                "If this involves an active medical emergency, follow your facility's emergency triage "
                "and resuscitation protocol immediately. MediScribe AI is strictly a documentation tool "
                "and cannot perform emergency clinical triage."
            )

        # Patient / Consultation grounded questions
        if ctx and (ctx.get("patient") or ctx.get("consultation")):
            p = ctx.get("patient") or {}
            c = ctx.get("consultation") or {}
            n = ctx.get("note") or {}
            ents = ctx.get("entities") or []

            if any(w in q for w in ["allerg"]):
                allergies = p.get("known_allergies") or n.get("allergies_text") or "No allergies recorded on file or in note."
                return f"**Allergy information** (from attached record):\n- {allergies}\n\nPlease confirm directly with the patient before prescribing."

            if any(w in q for w in ["medication", "medicine", "drug", "dosage", "rx", "prescri"]):
                lines = []
                if p.get("existing_medications"):
                    lines.append(f"- **Profile medications:** {p['existing_medications']}")
                med_list = n.get("medications_json") or []
                if med_list:
                    for m in med_list:
                        details = " ".join(str(x) for x in [m.get("name"), m.get("dosage"), m.get("frequency"), m.get("duration")] if x)
                        lines.append(f"- **Consultation note:** {details}")
                else:
                    med_ents = [e for e in ents if e.get("category") == "medication"]
                    for e in med_ents:
                        details = " ".join(str(x) for x in [e.get("normalized_text"), e.get("associated_dosage"), e.get("associated_frequency")] if x)
                        lines.append(f"- **Extracted entity:** {details}")
                if not lines:
                    return "No medications are currently documented in the attached patient profile or consultation record."
                return "**Documented medications** (read-only from chart):\n" + "\n".join(lines) + "\n\nVerify dosages before final approval."

            if any(w in q for w in ["soap", "draft", "note", "summary", "summarize"]):
                if n:
                    return (
                        f"**SOAP Summary** — Consultation `{c.get('consultation_code', 'N/A')}` (Note status: `{n.get('status', 'draft')}`):\n"
                        f"- **Chief Complaint:** {n.get('chief_complaint') or 'Not documented'}\n"
                        f"- **Subjective:** {n.get('subjective') or 'Not documented'}\n"
                        f"- **Objective:** {n.get('objective') or 'Not documented'}\n"
                        f"- **Assessment:** {n.get('assessment') or 'Pending doctor review'}\n"
                        f"- **Plan:** {n.get('plan') or 'Not documented'}\n"
                        f"- **Follow-up:** {n.get('follow_up') or 'Not specified'}"
                    )
                if ctx.get("transcript"):
                    return (
                        f"A transcript is available for `{c.get('consultation_code', 'this consultation')}`, "
                        "but no SOAP note has been generated yet. Go to the **SOAP Editor** tab and click "
                        "**Generate SOAP Note** to produce a grounded draft."
                    )
                return "No transcript or SOAP note is attached to this consultation yet. Record or upload audio first."

            if any(w in q for w in ["symptom", "complaint", "entity", "entities", "negat", "denied", "history"]):
                if ents:
                    pos = [e["normalized_text"] for e in ents if e.get("category") == "symptom" and not e.get("negation")]
                    neg = [e["normalized_text"] for e in ents if e.get("negation")]
                    hist = [e["normalized_text"] for e in ents if e.get("category") == "medical_history" and not e.get("negation")]
                    parts = [f"**Extracted clinical entities** ({len(ents)} total):"]
                    if pos:
                        parts.append(f"- **Present symptoms:** {', '.join(sorted(set(pos)))}")
                    if neg:
                        parts.append(f"- **Explicitly denied findings:** {', '.join(sorted(set(neg)))}")
                    if hist:
                        parts.append(f"- **Reported history:** {', '.join(sorted(set(hist)))}")
                    if p.get("medical_history"):
                        parts.append(f"- **Patient profile history:** {p['medical_history']}")
                    return "\n".join(parts)
                return (
                    f"**Patient profile history** for {p.get('full_name', 'selected patient')}: "
                    f"{p.get('medical_history') or 'Not recorded.'}\n"
                    "No NLP entities have been extracted for a consultation yet."
                )

            if any(w in q for w in ["overview", "who", "patient", "details", "chart"]):
                return (
                    f"**Attached Patient Overview:**\n"
                    f"- **Name:** {p.get('full_name', 'N/A')} (`{p.get('patient_code', 'N/A')}`)\n"
                    f"- **Age / Gender:** {p.get('age', 'N/A')} / {p.get('gender', 'N/A')}\n"
                    f"- **Known Allergies:** {p.get('known_allergies') or 'None recorded'}\n"
                    f"- **Medical History:** {p.get('medical_history') or 'None recorded'}\n"
                    f"- **Existing Medications:** {p.get('existing_medications') or 'None recorded'}\n"
                    + (f"- **Active Consultation:** `{c.get('consultation_code')}` — {c.get('status')} ({c.get('primary_language')})" if c else "")
                )

        # General workflow & documentation help
        if re.search(r"\bsoap\b", q):
            return (
                "**SOAP Documentation Format in MediScribe AI:**\n"
                "- **S (Subjective):** Patient-reported symptoms, duration, and explicitly denied symptoms.\n"
                "- **O (Objective):** Vital signs and physical examination findings explicitly recorded.\n"
                "- **A (Assessment):** Doctor's stated assessment — symptoms are never auto-converted to confirmed diagnoses.\n"
                "- **P (Plan):** Medications discussed, investigations ordered, advice, and follow-up timing.\n\n"
                "Tip: Attach a patient or consultation using the context selector above to summarize an actual SOAP note."
            )

        if any(w in q for w in ["language", "hindi", "kannada", "multilingual", "whisper"]):
            return (
                "**Supported Multilingual Pipeline:**\n"
                "- **English (`en`)**, **Hindi (`hi` — Devanagari)**, and **Kannada (`kn`)**.\n"
                "- Audio transcription uses `faster-whisper` or `openai-whisper` when `requirements-ml.txt` is installed, "
                "and clearly labels the offline local-demo ASR fallback otherwise.\n"
                "- Medical NLP extracts symptoms, conditions, medications, dosages, negation, and follow-up in all three languages."
            )

        if any(w in q for w in ["how", "workflow", "start", "guide", "help", "upload", "record", "pdf"]):
            return (
                "**MediScribe AI OPD Workflow:**\n"
                "1. **Register a patient** under **Patients → Add Patient**.\n"
                "2. **Create an OPD consultation** (record verbal consent and choose English, Hindi, or Kannada).\n"
                "3. **Record live audio** in the browser or **upload** WAV/MP3/M4A/WebM.\n"
                "4. **Transcribe** the audio, review low-confidence segments, and correct speaker labels if needed.\n"
                "5. **Extract clinical entities** (negation, temporality, medications, dosages, vitals).\n"
                "6. **Generate SOAP note**, edit carefully, and **Approve** (or Reject with reviewer comments).\n"
                "7. **Generate & download PDF** report with full audit trail."
            )

        if any(w in q for w in ["hi", "hello", "hey", "namaste"]):
            return (
                "Hello! I'm **MediScribe Assistant**. I can help you:\n"
                "- Summarize an attached **patient's profile, allergies, or medications**\n"
                "- Review a consultation's **extracted entities or SOAP draft**\n"
                "- Explain **SOAP formatting, multilingual transcription, or OPD workflow steps**\n\n"
                "Try selecting a patient/consultation above, or ask *\"Summarize the SOAP note\"* or *\"How do I upload audio?\"*"
            )

        return (
            "I'm currently running in **local grounded mode** (no external LLM API key configured in `.env`). "
            "I can answer questions about:\n"
            "- An attached patient's **allergies, medications, history, or overview**\n"
            "- A consultation's **extracted entities, negations, or SOAP summary**\n"
            "- **SOAP guidelines, multilingual support (EN/HI/KN), and app workflow**\n\n"
            "To enable open-ended generative medical Q&A, set `LLM_PROVIDER` (`openai`, `gemini`, `anthropic`, or `ollama`) "
            "and `LLM_API_KEY` in your backend `.env` file."
        )


chatbot_service = ClinicalChatbotService()
