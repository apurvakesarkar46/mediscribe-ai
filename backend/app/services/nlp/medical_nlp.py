"""Multilingual Medical NLP extraction pipeline supporting English, Hindi, and Kannada.

Extracts all 11 requested categories with negation, temporality, certainty,
duration association, dosage association, and frequency association.
"""
from dataclasses import dataclass
import re
from typing import Dict, List, Optional, Tuple


@dataclass
class EntityCandidate:
    category: str
    text: str
    normalized_text: str
    negation: bool
    temporality: str  # present | historical | future | unknown
    certainty: str  # confirmed | possible | uncertain | denied
    associated_duration: Optional[str] = None
    associated_dosage: Optional[str] = None
    associated_frequency: Optional[str] = None
    source_context: str = ""
    confidence: float = 0.85


# Lexicon maps: (surface pattern, normalized English label)
SYMPTOMS: List[Tuple[str, str]] = [
    (r"\bfever\b", "Fever"),
    (r"\bheadache\b", "Headache"),
    (r"\bcough\b", "Cough"),
    (r"\bcold\b", "Common cold"),
    (r"\bsore throat\b", "Sore throat"),
    (r"\bchest pain\b", "Chest pain"),
    (r"\bbreathlessness\b|\bshortness of breath\b|\bdyspnea\b", "Shortness of breath"),
    (r"\bbody ache\b|\bbody pain\b|\bmyalgia\b", "Body ache"),
    (r"\bnausea\b", "Nausea"),
    (r"\bvomiting\b", "Vomiting"),
    (r"\bdiarrh(?:ea|oea)\b|\bloose motions\b", "Diarrhea"),
    (r"\babdominal pain\b|\bstomach pain\b", "Abdominal pain"),
    (r"\bdizziness\b|\bvertigo\b", "Dizziness"),
    (r"\bfatigue\b|\bweakness\b|\btiredness\b", "Fatigue"),
    (r"\bjoint pain\b|\bback pain\b", "Musculoskeletal pain"),
    (r"\brash\b|\bitching\b", "Skin rash"),
    (r"\bchills\b", "Chills"),
    (r"\brunny nose\b|\bnasal congestion\b", "Nasal congestion"),
    # Hindi
    (r"बुखार", "Fever"),
    (r"सिरदर्द|सिर दर्द", "Headache"),
    (r"खांसी|खाँसी", "Cough"),
    (r"जुकाम|सर्दी", "Common cold"),
    (r"गले में खराश|गले में दर्द", "Sore throat"),
    (r"सीने में दर्द|छाती में दर्द", "Chest pain"),
    (r"सांस फूलना|सांस लेने में तकलीफ", "Shortness of breath"),
    (r"बदन दर्द|शरीर में दर्द", "Body ache"),
    (r"उल्टी", "Vomiting"),
    (r"दस्त", "Diarrhea"),
    (r"पेट दर्द", "Abdominal pain"),
    (r"चक्कर", "Dizziness"),
    (r"कमजोरी|थकान", "Fatigue"),
    # Kannada
    (r"ಜ್ವರ", "Fever"),
    (r"ತಲೆನೋವು", "Headache"),
    (r"ಕೆಮ್ಮು", "Cough"),
    (r"ಶೀತ", "Common cold"),
    (r"ಗಂಟಲು ನೋವು", "Sore throat"),
    (r"ಎದೆ ನೋವು", "Chest pain"),
    (r"ಉಸಿರಾಟದ ತೊಂದರೆ", "Shortness of breath"),
    (r"ಮೈಕೈ ನೋವು|ದೇಹ ನೋವು", "Body ache"),
    (r"ವಾಂತಿ", "Vomiting"),
    (r"ಭೇದಿ", "Diarrhea"),
    (r"ಹೊಟ್ಟೆ ನೋವು", "Abdominal pain"),
    (r"ತಲೆಸುತ್ತು", "Dizziness"),
    (r"ಆಯಾಸ|ದೌರ್ಬಲ್ಯ", "Fatigue"),
]

CONDITIONS: List[Tuple[str, str]] = [
    (r"\bdiabetes(?:\s+mellitus)?\b|\btype\s*2\s*dm\b", "Diabetes mellitus"),
    (r"\bhypertension\b|\bhigh blood pressure\b|\bhtn\b", "Hypertension"),
    (r"\basthma\b", "Asthma"),
    (r"\bthyroid(?:\s+disorder)?\b|\bhypothyroidism\b", "Thyroid disorder"),
    (r"\bviral fever\b|\bviral infection\b", "Viral illness"),
    (r"\bupper respiratory(?: tract)? infection\b|\buri\b|\burti\b", "Upper respiratory infection"),
    (r"\bgastritis\b|\bacidity\b", "Gastritis"),
    (r"\bmigraine\b", "Migraine"),
    (r"\banemia\b|\banaemia\b", "Anemia"),
    (r"\btuberculosis\b|\btb\b", "Tuberculosis"),
    (r"\bcovid(?:-19)?\b", "COVID-19"),
    (r"\bdengue\b", "Dengue"),
    (r"\bmalaria\b", "Malaria"),
    (r"\bheart disease\b|\bcad\b", "Heart disease"),
    (r"\bkidney disease\b|\bckd\b", "Kidney disease"),
    # Hindi
    (r"मधुमेह|शुगर", "Diabetes mellitus"),
    (r"उच्च रक्तचाप|बीपी|हाई बीपी", "Hypertension"),
    (r"दमा|अस्थमा", "Asthma"),
    (r"थायराइड", "Thyroid disorder"),
    (r"एसिडिटी|गैस्ट्राइटिस", "Gastritis"),
    (r"वायरल बुखार", "Viral illness"),
    # Kannada
    (r"ಮಧುಮೇಹ|ಸಕ್ಕರೆ ಕಾಯಿಲೆ", "Diabetes mellitus"),
    (r"ರಕ್ತದೊತ್ತಡ|ಬಿಪಿ", "Hypertension"),
    (r"ಅಸ್ತಮಾ", "Asthma"),
    (r"ಥೈರಾಯ್ಡ್", "Thyroid disorder"),
    (r"ಗ್ಯಾಸ್ಟ್ರೈಟಿಸ್", "Gastritis"),
]

MEDICATIONS: List[Tuple[str, str]] = [
    (r"\bparacetamol\b|\bacetaminophen\b|\bdolo\b", "Paracetamol"),
    (r"\bibuprofen\b", "Ibuprofen"),
    (r"\bamoxicillin\b", "Amoxicillin"),
    (r"\bazithromycin\b", "Azithromycin"),
    (r"\bcetirizine\b", "Cetirizine"),
    (r"\bpantoprazole\b", "Pantoprazole"),
    (r"\bomeprazole\b", "Omeprazole"),
    (r"\bmetformin\b", "Metformin"),
    (r"\bamlodipine\b", "Amlodipine"),
    (r"\blosartan\b", "Losartan"),
    (r"\bmontelukast\b", "Montelukast"),
    (r"\bors\b|\boral rehydration\b", "Oral Rehydration Salts (ORS)"),
    (r"\bcough syrup\b", "Cough syrup"),
    (r"\baspirin\b", "Aspirin"),
    (r"\blevocetirizine\b", "Levocetirizine"),
    # Hindi
    (r"पैरासिटामोल|पेरासिटामोल", "Paracetamol"),
    (r"इबुप्रोफेन", "Ibuprofen"),
    (r"एमोक्सिसिलिन", "Amoxicillin"),
    (r"एज़िथ्रोमाइसिन|एजिथ्रोमाइसिन", "Azithromycin"),
    (r"सेटिरिज़िन|सेटिरिजिन", "Cetirizine"),
    (r"पैंटोप्राजोल", "Pantoprazole"),
    (r"मेटफॉर्मिन", "Metformin"),
    # Kannada
    (r"ಪ್ಯಾರಸಿಟಮಾಲ್", "Paracetamol"),
    (r"ಐಬುಪ್ರೊಫೆನ್", "Ibuprofen"),
    (r"ಅಮೋಕ್ಸಿಸಿಲಿನ್", "Amoxicillin"),
    (r"ಸೆಟಿರಿಜಿನ್", "Cetirizine"),
    (r"ಪ್ಯಾಂಟೊಪ್ರಜೋಲ್", "Pantoprazole"),
    (r"ಮೆಟ್‌ಫಾರ್ಮಿನ್", "Metformin"),
]

PROCEDURES: List[Tuple[str, str]] = [
    (r"\bcbc\b|\bcomplete blood count\b", "Complete Blood Count (CBC)"),
    (r"\bblood test\b", "Blood test"),
    (r"\bchest x-?ray\b|\bx-?ray\b", "Chest X-ray"),
    (r"\becg\b|\belectrocardiogram\b", "ECG"),
    (r"\bhba1c\b", "HbA1c"),
    (r"\bblood sugar test\b|\bfasting blood sugar\b|\brbs\b", "Blood glucose test"),
    (r"\burine test\b", "Urine routine test"),
    (r"\bct scan\b", "CT scan"),
    (r"\bultrasound\b", "Ultrasound"),
    (r"\bdengue test\b|\bns1\b", "Dengue panel"),
    (r"खून की जांच|रक्त जांच", "Blood test"),
    (r"एक्स-रे", "X-ray"),
    (r"ರಕ್ತ ಪರೀಕ್ಷೆ", "Blood test"),
]

NEGATION_PATTERNS = re.compile(
    r"\b(no|not|denies|denied|without|negative for|no history of|absent|never had|none|nil)\b"
    r"|नहीं है|कोई\s+\S+\s+नहीं|इतिहास नहीं|मना किया|ಇಲ್ಲ|ಯಾವುದೇ\s+\S+\s+ಇಲ್ಲ",
    re.IGNORECASE,
)

UNCERTAINTY_PATTERNS = re.compile(
    r"\b(maybe|possibly|possible|probable|suspected|likely|might be|could be|uncertain|rule out|r/o|perhaps)\b"
    r"|शायद|संभव|संभावित|ಬಹುಶಃ|ಸಾಧ್ಯತೆ",
    re.IGNORECASE,
)

HISTORY_PATTERNS = re.compile(
    r"\b(history of|h/o|known case of|k/c/o|previously|past history|diagnosed with|for the past \d+ years|since \d{4}|chronic)\b"
    r"|इतिहास|पहले से|पुराना|ಇತಿಹಾಸ|ಹಿಂದೆ",
    re.IGNORECASE,
)

DURATION_PATTERNS = re.compile(
    r"((?:for|since|past|last|over)\s+(?:\d+|one|two|three|four|five|six|seven|ten)\s*(?:days?|weeks?|months?|years?|hours?)"
    r"|since\s+yesterday|since\s+morning|since\s+last\s+night"
    r"|\d+\s*(?:days?|weeks?|months?|years?|hours?)"
    r"|\d+\s*(?:दिनों?|दिन|सप्ताह|हफ़्ते|महीने|महीनों|साल)"
    r"|\d+\s*(?:ದಿನಗಳಿಂದ|ದಿನಗಳ|ದಿನ|ವಾರಗಳಿಂದ|ತಿಂಗಳಿಂದ|ವರ್ಷಗಳಿಂದ))",
    re.IGNORECASE,
)

DOSAGE_PATTERN = re.compile(
    r"\b(\d+(?:\.\d+)?\s*(?:mg|g|ml|mcg|iu|units?|tablets?|tabs?|capsules?|caps?|drops?))\b",
    re.IGNORECASE,
)

FREQUENCY_PATTERN = re.compile(
    r"(\bonce daily\b|\btwice daily\b|\bthree times daily\b|\bthrice daily\b|\bevery\s+\d+\s+hours?\b"
    r"|\bOD\b|\bBD\b|\bTID\b|\bQID\b|\bSOS\b|\bHS\b|\bafter food\b|\bbefore food\b|\bat night\b"
    r"|दिन में\s*(?:एक|दो|तीन)\s*बार|रात को|खाने के बाद"
    r"|ದಿನಕ್ಕೆ\s*(?:ಒಂದು|ಎರಡು|ಮೂರು)\s*ಬಾರಿ|ಊಟದ ನಂತರ)",
    re.IGNORECASE,
)

VITAL_PATTERNS = [
    (r"\bBP\s*(?:is|of|:)?\s*(\d{2,3}\s*/\s*\d{2,3}(?:\s*mmHg)?)", "Blood pressure"),
    (r"\b(?:temperature|temp)\s*(?:is|of|:)?\s*(\d{2,3}(?:\.\d+)?\s*°?[FC]?)", "Temperature"),
    (r"\b(?:pulse|heart rate|HR)\s*(?:is|of|:)?\s*(\d{2,3}\s*(?:bpm|/min)?)", "Heart rate"),
    (r"\bSpO2\s*(?:is|of|:)?\s*(\d{2,3}\s*%?)", "Oxygen saturation (SpO2)"),
    (r"\b(?:respiratory rate|RR)\s*(?:is|of|:)?\s*(\d{1,2}\s*(?:/min)?)", "Respiratory rate"),
    (r"\b(?:weight|wt)\s*(?:is|of|:)?\s*(\d{2,3}(?:\.\d+)?\s*(?:kg|lbs?))", "Weight"),
]

FOLLOW_UP_PATTERN = re.compile(
    r"(follow[\s-]?up[^.!?।\n]*|revisit[^.!?।\n]*|come back[^.!?।\n]*|review after[^.!?।\n]*"
    r"|\d+\s*दिन\s*बाद\s*फिर[^.!?।\n]*|ಮರುಭೇಟಿ[^.!?।\n]*)",
    re.IGNORECASE,
)

ALLERGY_PATTERN = re.compile(
    r"(?:no known (?:drug )?allergies|nkda|allergic to\s+[A-Za-z0-9\s\-]+|drug allerg(?:y|ies)[^.!?।\n]*"
    r"|कोई एलर्जी नहीं|एलर्जी है|ಯಾವುದೇ ಅಲರ್ಜಿ ಇಲ್ಲ|ಅಲರ್ಜಿ)",
    re.IGNORECASE,
)


def _split_clauses(text: str) -> List[str]:
    return [c.strip() for c in re.split(r"[\r\n]+|(?<=[.!?।;])\s+", text) if c.strip()]


def _detect_local_negation(clause: str, match_start: int, match_end: int) -> bool:
    """Check negation in a window before (EN/HI/KN) or right after (HI/KN) the matched entity."""
    prefix = clause[max(0, match_start - 45) : match_start]
    suffix = clause[match_end : min(len(clause), match_end + 30)]
    if NEGATION_PATTERNS.search(prefix):
        return True
    # Hindi / Kannada negation often appears at the end of the clause
    if re.search(r"नहीं|ಇಲ್ಲ", suffix):
        return True
    return False


def _detect_temporality(clause: str) -> str:
    if HISTORY_PATTERNS.search(clause):
        return "historical"
    if re.search(r"\b(will|follow[\s-]?up|if persists|tomorrow|next week|after \d+ days?)\b|ಮರುಭೇಟಿ|बाद", clause, re.IGNORECASE):
        return "future"
    return "present"


def _detect_certainty(clause: str, negated: bool) -> str:
    if negated:
        return "denied"
    if UNCERTAINTY_PATTERNS.search(clause):
        return "possible"
    return "confirmed"


class MedicalNLPService:
    """Modular multilingual medical entity extractor."""

    def extract(self, text: str, language: Optional[str] = None) -> List[EntityCandidate]:
        if not text or not text.strip():
            return []

        results: List[EntityCandidate] = []
        seen_keys = set()

        for clause in _split_clauses(text):
            temp = _detect_temporality(clause)
            dur_match = DURATION_PATTERNS.search(clause)
            duration_val = dur_match.group(1).strip() if dur_match else None
            dosage_match = DOSAGE_PATTERN.search(clause)
            dosage_val = dosage_match.group(1).strip() if dosage_match else None
            freq_match = FREQUENCY_PATTERN.search(clause)
            freq_val = freq_match.group(1).strip() if freq_match else None

            # 1. Symptoms
            for pattern, normalized in SYMPTOMS:
                m = re.search(pattern, clause, re.IGNORECASE)
                if m:
                    neg = _detect_local_negation(clause, m.start(), m.end())
                    cert = _detect_certainty(clause, neg)
                    key = ("symptom", normalized.lower(), neg)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        results.append(
                            EntityCandidate(
                                category="symptom",
                                text=m.group(0),
                                normalized_text=normalized,
                                negation=neg,
                                temporality="historical" if temp == "historical" else "present",
                                certainty=cert,
                                associated_duration=duration_val if not neg else None,
                                source_context=clause[:220],
                                confidence=0.90 if not neg else 0.88,
                            )
                        )

            # 2. Medical Conditions & Medical History
            for pattern, normalized in CONDITIONS:
                m = re.search(pattern, clause, re.IGNORECASE)
                if m:
                    neg = _detect_local_negation(clause, m.start(), m.end())
                    is_hist = HISTORY_PATTERNS.search(clause) is not None
                    category = "medical_history" if (is_hist or neg) else "medical_condition"
                    cert = _detect_certainty(clause, neg)
                    key = (category, normalized.lower(), neg)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        results.append(
                            EntityCandidate(
                                category=category,
                                text=m.group(0),
                                normalized_text=normalized,
                                negation=neg,
                                temporality="historical" if (is_hist or neg) else temp,
                                certainty=cert,
                                associated_duration=duration_val if not neg else None,
                                source_context=clause[:220],
                                confidence=0.89,
                            )
                        )

            # 3. Medications (with associated dosage & frequency)
            for pattern, normalized in MEDICATIONS:
                m = re.search(pattern, clause, re.IGNORECASE)
                if m:
                    neg = _detect_local_negation(clause, m.start(), m.end())
                    key = ("medication", normalized.lower(), neg)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        results.append(
                            EntityCandidate(
                                category="medication",
                                text=m.group(0),
                                normalized_text=normalized,
                                negation=neg,
                                temporality=temp,
                                certainty=_detect_certainty(clause, neg),
                                associated_duration=duration_val,
                                associated_dosage=dosage_val,
                                associated_frequency=freq_val,
                                source_context=clause[:220],
                                confidence=0.92,
                            )
                        )

            # 4. Standalone Dosages
            for dm in DOSAGE_PATTERN.finditer(clause):
                val = dm.group(1).strip()
                key = ("dosage", val.lower(), False)
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(
                        EntityCandidate(
                            category="dosage",
                            text=val,
                            normalized_text=val,
                            negation=False,
                            temporality=temp,
                            certainty="confirmed",
                            source_context=clause[:220],
                            confidence=0.93,
                        )
                    )

            # 5. Standalone Frequency
            for fm in FREQUENCY_PATTERN.finditer(clause):
                val = fm.group(1).strip()
                key = ("frequency", val.lower(), False)
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(
                        EntityCandidate(
                            category="frequency",
                            text=val,
                            normalized_text=val,
                            negation=False,
                            temporality=temp,
                            certainty="confirmed",
                            source_context=clause[:220],
                            confidence=0.87,
                        )
                    )

            # 6. Standalone Duration
            for drm in DURATION_PATTERNS.finditer(clause):
                val = drm.group(1).strip()
                key = ("duration", val.lower(), False)
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(
                        EntityCandidate(
                            category="duration",
                            text=val,
                            normalized_text=val,
                            negation=False,
                            temporality=temp,
                            certainty="confirmed",
                            source_context=clause[:220],
                            confidence=0.88,
                        )
                    )

            # 7. Allergies
            am = ALLERGY_PATTERN.search(clause)
            if am:
                raw_a = am.group(0).strip()
                neg = bool(re.search(r"no known|nkda|कोई एलर्जी नहीं|ಯಾವುದೇ ಅಲರ್ಜಿ ಇಲ್ಲ", raw_a, re.IGNORECASE))
                key = ("allergy", raw_a.lower(), neg)
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(
                        EntityCandidate(
                            category="allergy",
                            text=raw_a,
                            normalized_text="No known allergies" if neg else raw_a,
                            negation=neg,
                            temporality="present",
                            certainty="denied" if neg else "confirmed",
                            source_context=clause[:220],
                            confidence=0.91,
                        )
                    )

            # 8. Vital Signs
            for vpat, label in VITAL_PATTERNS:
                vm = re.search(vpat, clause, re.IGNORECASE)
                if vm:
                    val = f"{label}: {vm.group(1).strip()}"
                    key = ("vital_sign", val.lower(), False)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        results.append(
                            EntityCandidate(
                                category="vital_sign",
                                text=vm.group(0).strip(),
                                normalized_text=val,
                                negation=False,
                                temporality="present",
                                certainty="confirmed",
                                source_context=clause[:220],
                                confidence=0.94,
                            )
                        )

            # 9. Procedures / Investigations
            for ppat, label in PROCEDURES:
                pm = re.search(ppat, clause, re.IGNORECASE)
                if pm:
                    neg = _detect_local_negation(clause, pm.start(), pm.end())
                    key = ("procedure", label.lower(), neg)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        results.append(
                            EntityCandidate(
                                category="procedure",
                                text=pm.group(0),
                                normalized_text=label,
                                negation=neg,
                                temporality="future" if re.search(r"advise|order|recommend|check|do|करवाएं", clause, re.IGNORECASE) else temp,
                                certainty=_detect_certainty(clause, neg),
                                source_context=clause[:220],
                                confidence=0.86,
                            )
                        )

            # 10. Follow-up recommendations
            fum = FOLLOW_UP_PATTERN.search(clause)
            if fum:
                val = fum.group(0).strip()
                key = ("follow_up", val.lower(), False)
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(
                        EntityCandidate(
                            category="follow_up",
                            text=val,
                            normalized_text=val,
                            negation=False,
                            temporality="future",
                            certainty="confirmed",
                            source_context=clause[:220],
                            confidence=0.85,
                        )
                    )

        return results


medical_nlp_service = MedicalNLPService()
