"""Provider-independent LLM service for grounded SOAP clinical documentation generation.

Supports:
- local-extractive (deterministic, zero-hallucination, works offline with no API key)
- openai / compatible OpenAI endpoints
- gemini (Google Generative Language API)
- anthropic (Claude Messages API)
- ollama (local LLM server)
"""
import json
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import get_settings
from app.schemas.schemas import SOAPStructuredOutput
from app.services.nlp.medical_nlp import EntityCandidate

SOAP_SYSTEM_PROMPT = (
    "You are a clinical documentation assistant. Convert the provided doctor-patient consultation transcript "
    "and extracted clinical entities into strictly grounded SOAP documentation JSON. "
    "CRITICAL SAFETY RULES: "
    "1) Never fabricate medical facts, diagnoses, vital signs, medications, or dosages. "
    "2) Preserve negative findings explicitly (e.g., 'denies diabetes'). "
    "3) Distinguish missing information from negative findings. "
    "4) Return ONLY valid JSON matching keys: chief_complaint, history_of_present_illness, subjective, "
    "objective, assessment, plan, consultation_summary, medications (array of {name, dosage, frequency, duration}), "
    "allergies_text, relevant_history, follow_up, safety_flags (array of strings)."
)


def _extract_json_block(raw: str) -> Dict[str, Any]:
    cleaned = raw.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if m:
        cleaned = m.group(1)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _build_local_extractive_soap(
    transcript: str,
    entities: List[EntityCandidate],
    patient_context: Optional[Dict[str, Any]] = None,
) -> SOAPStructuredOutput:
    """Zero-hallucination deterministic SOAP synthesis grounded strictly in extracted entities."""
    present_symptoms = [e for e in entities if e.category == "symptom" and not e.negation]
    denied_symptoms = [e for e in entities if e.category == "symptom" and e.negation]
    history_pos = [e for e in entities if e.category == "medical_history" and not e.negation]
    history_neg = [e for e in entities if e.category == "medical_history" and e.negation]
    conditions_pos = [e for e in entities if e.category == "medical_condition" and not e.negation]
    conditions_neg = [e for e in entities if e.category == "medical_condition" and e.negation]
    vitals = [e for e in entities if e.category == "vital_sign"]
    meds = [e for e in entities if e.category == "medication" and not e.negation]
    allergies = [e for e in entities if e.category == "allergy"]
    procedures = [e for e in entities if e.category == "procedure" and not e.negation]
    follow_ups = [e for e in entities if e.category == "follow_up"]

    safety_flags: List[str] = [
        "AI-generated draft requires clinical verification and approval by an authorized doctor."
    ]
    if any(e.certainty == "possible" for e in entities):
        safety_flags.append("Transcript contains uncertain or possible clinical statements; please verify.")
    if re.search(r"\[unclear\]|inaudible", transcript, re.IGNORECASE):
        safety_flags.append("Transcript contains unclear/inaudible segments; verify original audio.")

    # Chief complaint
    if present_symptoms:
        cc_parts = [
            f"{s.normalized_text} ({s.associated_duration})" if s.associated_duration else s.normalized_text
            for s in present_symptoms[:4]
        ]
        chief_complaint = ", ".join(cc_parts)
    else:
        chief_complaint = "Not explicitly captured in structured symptoms; review transcript."

    # Subjective / HPI
    subj_lines = []
    if present_symptoms:
        items = [
            f"{s.normalized_text}"
            + (f" for {s.associated_duration}" if s.associated_duration else "")
            + (" (uncertain)" if s.certainty == "possible" else "")
            for s in present_symptoms
        ]
        subj_lines.append("Reported symptoms: " + "; ".join(items) + ".")
    if denied_symptoms:
        subj_lines.append(
            "Explicitly denied symptoms: " + ", ".join(d.normalized_text for d in denied_symptoms) + "."
        )
    if history_neg or conditions_neg:
        neg_labels = sorted({e.normalized_text for e in (history_neg + conditions_neg)})
        subj_lines.append("Explicitly denied conditions/history: " + ", ".join(neg_labels) + ".")
    subjective = " ".join(subj_lines) if subj_lines else "No structured subjective symptoms extracted; please review transcript."

    hpi = subjective
    if history_pos:
        hpi += " Relevant reported history: " + ", ".join(h.normalized_text for h in history_pos) + "."

    # Objective
    if vitals:
        objective = "Recorded vital signs mentioned in transcript: " + "; ".join(v.normalized_text for v in vitals) + "."
    else:
        objective = "No vital signs or physical examination findings explicitly stated in transcript."

    # Assessment (never turn symptoms into unsupported confirmed diagnoses!)
    assess_parts = []
    if conditions_pos:
        confirmed = [c.normalized_text for c in conditions_pos if c.certainty == "confirmed"]
        possible = [c.normalized_text for c in conditions_pos if c.certainty != "confirmed"]
        if confirmed:
            assess_parts.append("Conditions explicitly mentioned: " + ", ".join(confirmed) + ".")
        if possible:
            assess_parts.append("Potential considerations (uncertain/possible, not confirmed): " + ", ".join(possible) + ".")
    if not assess_parts:
        assess_parts.append(
            "No confirmed diagnosis explicitly stated in the transcript. Clinical assessment pending doctor review."
        )
    assessment = " ".join(assess_parts)

    # Plan
    med_dicts: List[Dict[str, Optional[str]]] = []
    plan_parts = []
    for m in meds:
        med_dicts.append(
            {
                "name": m.normalized_text,
                "dosage": m.associated_dosage,
                "frequency": m.associated_frequency,
                "duration": m.associated_duration,
            }
        )
        desc = m.normalized_text
        extras = [x for x in [m.associated_dosage, m.associated_frequency, m.associated_duration] if x]
        if extras:
            desc += f" ({', '.join(extras)})"
        plan_parts.append(f"Medication discussed: {desc}.")

    if procedures:
        plan_parts.append(
            "Investigations/procedures mentioned: " + ", ".join(p.normalized_text for p in procedures) + "."
        )
    if re.search(r"\brest\b|आराम|ವಿಶ್ರಾಂತಿ", transcript, re.IGNORECASE):
        plan_parts.append("Rest advised as discussed.")
    if re.search(r"\bhydration\b|\bwater\b|\bfluids\b|पानी|ನೀರು", transcript, re.IGNORECASE):
        plan_parts.append("Adequate hydration/fluids advised as discussed.")
    if follow_ups:
        plan_parts.append("Follow-up: " + follow_ups[0].normalized_text + ".")

    plan = " ".join(plan_parts) if plan_parts else "No explicit treatment plan documented in transcript."

    # Allergies
    if allergies:
        allergies_text = "; ".join(sorted({a.normalized_text for a in allergies}))
    elif patient_context and patient_context.get("known_allergies"):
        allergies_text = f"From patient profile: {patient_context['known_allergies']} (not restated in transcript)."
    else:
        allergies_text = "Not stated in transcript."

    # History
    hist_bits = []
    if history_pos:
        hist_bits.append("Reported: " + ", ".join(h.normalized_text for h in history_pos))
    if history_neg or conditions_neg:
        hist_bits.append("Explicitly denied: " + ", ".join(sorted({e.normalized_text for e in (history_neg + conditions_neg)})))
    if not hist_bits and patient_context and patient_context.get("medical_history"):
        hist_bits.append(f"From patient profile: {patient_context['medical_history']}")
    relevant_history = "; ".join(hist_bits) if hist_bits else "Not stated in transcript."

    follow_up_str = follow_ups[0].normalized_text if follow_ups else "Not explicitly specified in transcript."

    summary = f"OPD consultation summary: Chief complaint — {chief_complaint}. {assessment}"

    return SOAPStructuredOutput(
        chief_complaint=chief_complaint,
        history_of_present_illness=hpi,
        subjective=subjective,
        objective=objective,
        assessment=assessment,
        plan=plan,
        consultation_summary=summary,
        medications=med_dicts,
        allergies_text=allergies_text,
        relevant_history=relevant_history,
        follow_up=follow_up_str,
        safety_flags=safety_flags,
    )


class LLMDocumentationService:
    """Provider-independent SOAP note generator with schema validation and retry."""

    def generate_soap(
        self,
        *,
        transcript: str,
        entities: List[EntityCandidate],
        patient_context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[SOAPStructuredOutput, str, str]:
        settings = get_settings()
        provider = settings.LLM_PROVIDER.lower().strip()
        model = settings.LLM_MODEL

        if provider != "local-extractive" and (settings.LLM_API_KEY or provider == "ollama"):
            user_prompt = json.dumps(
                {
                    "transcript": transcript,
                    "extracted_entities": [
                        {
                            "category": e.category,
                            "text": e.normalized_text,
                            "negation": e.negation,
                            "temporality": e.temporality,
                            "certainty": e.certainty,
                            "duration": e.associated_duration,
                            "dosage": e.associated_dosage,
                            "frequency": e.associated_frequency,
                        }
                        for e in entities
                    ],
                    "patient_profile_context": patient_context or {},
                },
                ensure_ascii=False,
            )
            for _attempt in range(2):
                try:
                    raw = self._call_provider(provider, model, settings.LLM_API_KEY, settings.LLM_BASE_URL, SOAP_SYSTEM_PROMPT, user_prompt, settings.LLM_TIMEOUT_SECONDS)
                    parsed = _extract_json_block(raw)
                    validated = SOAPStructuredOutput.model_validate(parsed)
                    if "AI-generated draft requires clinical verification" not in " ".join(validated.safety_flags):
                        validated.safety_flags.insert(
                            0,
                            "AI-generated draft requires clinical verification and approval by an authorized doctor.",
                        )
                    return validated, provider, model
                except Exception:
                    continue

        soap = _build_local_extractive_soap(transcript, entities, patient_context)
        return soap, "local-extractive", "rule-grounded-v1"

    def _call_provider(
        self,
        provider: str,
        model: str,
        api_key: str,
        base_url: str,
        system_prompt: str,
        user_prompt: str,
        timeout: int,
    ) -> str:
        if provider == "openai":
            url = (base_url or "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
            resp = httpx.post(
                url,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.1,
                },
                timeout=timeout,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

        if provider == "ollama":
            url = (base_url or "http://localhost:11434").rstrip("/") + "/api/chat"
            resp = httpx.post(
                url,
                json={
                    "model": model,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=timeout,
            )
            resp.raise_for_status()
            return resp.json()["message"]["content"]

        if provider == "gemini":
            gem_model = model or "gemini-2.0-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{gem_model}:generateContent?key={api_key}"
            resp = httpx.post(
                url,
                json={
                    "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                    "generationConfig": {"temperature": 0.1},
                },
                timeout=timeout,
            )
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

        if provider == "anthropic":
            resp = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": model or "claude-3-5-sonnet-20241022",
                    "max_tokens": 1200,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
                timeout=timeout,
            )
            resp.raise_for_status()
            return resp.json()["content"][0]["text"]

        raise ValueError(f"Unsupported LLM provider: {provider}")


llm_service = LLMDocumentationService()
