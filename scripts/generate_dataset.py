"""Generate the 30 synthetic multilingual OPD consultation dataset samples (10 EN, 10 HI, 10 KN)."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "dataset"

SAMPLES = [
    # --- 10 English ---
    {
        "sample_id": "EN-001", "language": "en",
        "transcript": "Doctor: What symptoms are you experiencing?\nPatient: Fever for 3 days and headache since yesterday. No history of diabetes.\nDoctor: BP is 118/76 mmHg. Paracetamol 500 mg twice daily for 3 days. Follow up after 3 days.",
        "expected_symptoms": ["Fever", "Headache"], "expected_medications": ["Paracetamol"], "expected_negations": ["Diabetes mellitus"],
    },
    {
        "sample_id": "EN-002", "language": "en",
        "transcript": "Patient: Cough and sore throat for 4 days. Denies fever or shortness of breath.\nDoctor: Cetirizine 10 mg at night and rest with hydration advised.",
        "expected_symptoms": ["Cough", "Sore throat"], "expected_medications": ["Cetirizine"], "expected_negations": ["Fever", "Shortness of breath"],
    },
    {
        "sample_id": "EN-003", "language": "en",
        "transcript": "Patient: Known case of hypertension for 5 years. Today reporting dizziness since morning.\nDoctor: BP is 146/92 mmHg. Continue Amlodipine 5 mg once daily. Order ECG and blood test.",
        "expected_symptoms": ["Dizziness"], "expected_medications": ["Amlodipine"], "expected_negations": [],
    },
    {
        "sample_id": "EN-004", "language": "en",
        "transcript": "Patient: Abdominal pain and nausea for 2 days. No vomiting.\nDoctor: Pantoprazole 40 mg before food once daily. Possible gastritis. Follow up after 5 days.",
        "expected_symptoms": ["Abdominal pain", "Nausea"], "expected_medications": ["Pantoprazole"], "expected_negations": ["Vomiting"],
    },
    {
        "sample_id": "EN-005", "language": "en",
        "transcript": "Patient: Body ache, chills, and fatigue for 3 days. No known drug allergies.\nDoctor: Temperature is 101.2 F. CBC advised. Paracetamol 500 mg three times daily SOS.",
        "expected_symptoms": ["Body ache", "Chills", "Fatigue"], "expected_medications": ["Paracetamol"], "expected_negations": ["No known allergies"],
    },
    {
        "sample_id": "EN-006", "language": "en",
        "transcript": "Patient: History of Type 2 Diabetes. Taking Metformin 500 mg twice daily.\nDoctor: Advise HbA1c and fasting blood sugar test. Follow up after 2 weeks.",
        "expected_symptoms": [], "expected_medications": ["Metformin"], "expected_negations": [],
    },
    {
        "sample_id": "EN-007", "language": "en",
        "transcript": "Patient: Skin rash and itching for 2 days. Allergic to Penicillin.\nDoctor: Levocetirizine 5 mg once daily at night for 5 days.",
        "expected_symptoms": ["Skin rash"], "expected_medications": ["Levocetirizine"], "expected_negations": [],
    },
    {
        "sample_id": "EN-008", "language": "en",
        "transcript": "Patient: Loose motions and vomiting since last night. No history of asthma.\nDoctor: Start ORS and adequate hydration. Review after 2 days.",
        "expected_symptoms": ["Diarrhea", "Vomiting"], "expected_medications": ["Oral Rehydration Salts (ORS)"], "expected_negations": ["Asthma"],
    },
    {
        "sample_id": "EN-009", "language": "en",
        "transcript": "Patient: Runny nose and cold for 3 days. Possible upper respiratory infection.\nDoctor: Cetirizine 10 mg once daily. No chest pain reported.",
        "expected_symptoms": ["Nasal congestion", "Common cold"], "expected_medications": ["Cetirizine"], "expected_negations": ["Chest pain"],
    },
    {
        "sample_id": "EN-010", "language": "en",
        "transcript": "Patient: Joint pain and back pain for 1 week. No fever.\nDoctor: Ibuprofen 400 mg twice daily after food for 3 days. Follow up after 1 week.",
        "expected_symptoms": ["Musculoskeletal pain"], "expected_medications": ["Ibuprofen"], "expected_negations": ["Fever"],
    },
    # --- 10 Hindi ---
    {
        "sample_id": "HI-001", "language": "hi",
        "transcript": "Doctor: आज आपको क्या तकलीफ़ है?\nPatient: मुझे 3 दिनों से बुखार और सिरदर्द है। मधुमेह नहीं है।\nDoctor: पैरासिटामोल 500 mg दिन में दो बार लें। 3 दिन बाद फिर दिखाएं।",
        "expected_symptoms": ["Fever", "Headache"], "expected_medications": ["Paracetamol"], "expected_negations": ["Diabetes mellitus"],
    },
    {
        "sample_id": "HI-002", "language": "hi",
        "transcript": "Patient: मुझे 4 दिनों से खांसी और गले में खराश है। बुखार नहीं है।\nDoctor: सेटिरिज़िन 10 mg रात को और आराम करें।",
        "expected_symptoms": ["Cough", "Sore throat"], "expected_medications": ["Cetirizine"], "expected_negations": ["Fever"],
    },
    {
        "sample_id": "HI-003", "language": "hi",
        "transcript": "Patient: पहले से उच्च रक्तचाप का इतिहास है। आज चक्कर आ रहे हैं।\nDoctor: BP is 140/90 mmHg. खून की जांच करवाएं।",
        "expected_symptoms": ["Dizziness"], "expected_medications": [], "expected_negations": [],
    },
    {
        "sample_id": "HI-004", "language": "hi",
        "transcript": "Patient: 2 दिनों से पेट दर्द और उल्टी है। कोई एलर्जी नहीं है।\nDoctor: पैंटोप्राजोल 40 mg खाने के बाद। 3 दिन बाद फिर दिखाएं।",
        "expected_symptoms": ["Abdominal pain", "Vomiting"], "expected_medications": ["Pantoprazole"], "expected_negations": ["No known allergies"],
    },
    {
        "sample_id": "HI-005", "language": "hi",
        "transcript": "Patient: बदन दर्द और कमजोरी 3 दिनों से है। दमा नहीं है।\nDoctor: पैरासिटामोल 500 mg दिन में तीन बार। पर्याप्त पानी पिएं।",
        "expected_symptoms": ["Body ache", "Fatigue"], "expected_medications": ["Paracetamol"], "expected_negations": ["Asthma"],
    },
    {
        "sample_id": "HI-006", "language": "hi",
        "transcript": "Patient: मुझे 2 दिनों से दस्त हो रहे हैं। सीने में दर्द नहीं है।\nDoctor: ORS और आराम की सलाह।",
        "expected_symptoms": ["Diarrhea"], "expected_medications": ["Oral Rehydration Salts (ORS)"], "expected_negations": ["Chest pain"],
    },
    {
        "sample_id": "HI-007", "language": "hi",
        "transcript": "Patient: पहले से मधुमेह है और मेटफॉर्मिन 500 mg ले रहा हूं।\nDoctor: खून की जांच करवाएं। 14 दिन बाद फिर दिखाएं।",
        "expected_symptoms": [], "expected_medications": ["Metformin"], "expected_negations": [],
    },
    {
        "sample_id": "HI-008", "language": "hi",
        "transcript": "Patient: सर्दी और खांसी 5 दिनों से है। सांस लेने में तकलीफ नहीं है।\nDoctor: सेटिरिज़िन 10 mg रात को लें।",
        "expected_symptoms": ["Common cold", "Cough"], "expected_medications": ["Cetirizine"], "expected_negations": ["Shortness of breath"],
    },
    {
        "sample_id": "HI-009", "language": "hi",
        "transcript": "Patient: संभवतः वायरल बुखार है। बुखार और सिरदर्द 2 दिनों से।\nDoctor: पैरासिटामोल 500 mg दिन में दो बार। एक्स-रे की जरूरत नहीं है।",
        "expected_symptoms": ["Fever", "Headache"], "expected_medications": ["Paracetamol"], "expected_negations": ["X-ray"],
    },
    {
        "sample_id": "HI-010", "language": "hi",
        "transcript": "Patient: थकान और चक्कर 4 दिनों से हैं। उच्च रक्तचाप नहीं है।\nDoctor: BP is 116/76 mmHg. आराम करें और पानी पिएं।",
        "expected_symptoms": ["Fatigue", "Dizziness"], "expected_medications": [], "expected_negations": ["Hypertension"],
    },
    # --- 10 Kannada ---
    {
        "sample_id": "KN-001", "language": "kn",
        "transcript": "Doctor: ಇಂದು ನಿಮಗೆ ಯಾವ ತೊಂದರೆ ಇದೆ?\nPatient: ನನಗೆ 3 ದಿನಗಳಿಂದ ಜ್ವರ ಮತ್ತು ತಲೆನೋವು ಇದೆ. ಮಧುಮೇಹ ಇಲ್ಲ.\nDoctor: ಪ್ಯಾರಸಿಟಮಾಲ್ 500 mg ದಿನಕ್ಕೆ ಎರಡು ಬಾರಿ. 3 ದಿನಗಳ ನಂತರ ಮರುಭೇಟಿ ನೀಡಿ.",
        "expected_symptoms": ["Fever", "Headache"], "expected_medications": ["Paracetamol"], "expected_negations": ["Diabetes mellitus"],
    },
    {
        "sample_id": "KN-002", "language": "kn",
        "transcript": "Patient: 4 ದಿನಗಳಿಂದ ಕೆಮ್ಮು ಮತ್ತು ಗಂಟಲು ನೋವು ಇದೆ. ಜ್ವರ ಇಲ್ಲ.\nDoctor: ಸೆಟಿರಿಜಿನ್ 10 mg ತೆಗೆದುಕೊಳ್ಳಿ ಮತ್ತು ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ.",
        "expected_symptoms": ["Cough", "Sore throat"], "expected_medications": ["Cetirizine"], "expected_negations": ["Fever"],
    },
    {
        "sample_id": "KN-003", "language": "kn",
        "transcript": "Patient: ನನಗೆ ಮಧುಮೇಹ ಇದೆ ಮತ್ತು ಮೆಟ್‌ಫಾರ್ಮಿನ್ 500 mg ತೆಗೆದುಕೊಳ್ಳುತ್ತಿದ್ದೇನೆ.\nDoctor: ರಕ್ತ ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ. 14 ದಿನಗಳ ನಂತರ ಮರುಭೇಟಿ ನೀಡಿ.",
        "expected_symptoms": [], "expected_medications": ["Metformin"], "expected_negations": [],
    },
    {
        "sample_id": "KN-004", "language": "kn",
        "transcript": "Patient: 2 ದಿನಗಳಿಂದ ಹೊಟ್ಟೆ ನೋವು ಮತ್ತು ವಾಂತಿ ಇದೆ. ಯಾವುದೇ ಅಲರ್ಜಿ ಇಲ್ಲ.\nDoctor: ಪ್ಯಾಂಟೊಪ್ರಜೋಲ್ 40 mg ಊಟದ ನಂತರ ತೆಗೆದುಕೊಳ್ಳಿ.",
        "expected_symptoms": ["Abdominal pain", "Vomiting"], "expected_medications": ["Pantoprazole"], "expected_negations": ["No known allergies"],
    },
    {
        "sample_id": "KN-005", "language": "kn",
        "transcript": "Patient: ಮೈಕೈ ನೋವು ಮತ್ತು ಆಯಾಸ 3 ದಿನಗಳಿಂದ ಇದೆ. ರಕ್ತದೊತ್ತಡ ಇಲ್ಲ.\nDoctor: ಪ್ಯಾರಸಿಟಮಾಲ್ 500 mg ದಿನಕ್ಕೆ ಎರಡು ಬಾರಿ. ಸಾಕಷ್ಟು ನೀರು ಕುಡಿಯಿರಿ.",
        "expected_symptoms": ["Body ache", "Fatigue"], "expected_medications": ["Paracetamol"], "expected_negations": ["Hypertension"],
    },
    {
        "sample_id": "KN-006", "language": "kn",
        "transcript": "Patient: 3 ದಿನಗಳಿಂದ ಶೀತ ಮತ್ತು ಕೆಮ್ಮು ಇದೆ. ಉಸಿರಾಟದ ತೊಂದರೆ ಇಲ್ಲ.\nDoctor: ಸೆಟಿರಿಜಿನ್ 10 mg ದಿನಕ್ಕೆ ಒಂದು ಬಾರಿ.",
        "expected_symptoms": ["Common cold", "Cough"], "expected_medications": ["Cetirizine"], "expected_negations": ["Shortness of breath"],
    },
    {
        "sample_id": "KN-007", "language": "kn",
        "transcript": "Patient: 2 ದಿನಗಳಿಂದ ಭೇದಿ ಇದೆ. ಎದೆ ನೋವು ಇಲ್ಲ.\nDoctor: ORS ಮತ್ತು ಸಾಕಷ್ಟು ನೀರು ಕುಡಿಯಿರಿ. ಮರುಭೇಟಿ ನೀಡಿ.",
        "expected_symptoms": ["Diarrhea"], "expected_medications": ["Oral Rehydration Salts (ORS)"], "expected_negations": ["Chest pain"],
    },
    {
        "sample_id": "KN-008", "language": "kn",
        "transcript": "Patient: ತಲೆಸುತ್ತು ಮತ್ತು ದೌರ್ಬಲ್ಯ 5 ದಿನಗಳಿಂದ ಇದೆ. ಅಸ್ತಮಾ ಇಲ್ಲ.\nDoctor: BP is 124/80 mmHg. ರಕ್ತ ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ.",
        "expected_symptoms": ["Dizziness", "Fatigue"], "expected_medications": [], "expected_negations": ["Asthma"],
    },
    {
        "sample_id": "KN-009", "language": "kn",
        "transcript": "Patient: ಜ್ವರ ಮತ್ತು ತಲೆನೋವು 2 ದಿನಗಳಿಂದ ಇದೆ.\nDoctor: ಪ್ಯಾರಸಿಟಮಾಲ್ 500 mg ದಿನಕ್ಕೆ ಮೂರು ಬಾರಿ. ವಿಶ್ರಾಂತಿ ತೆಗೆದುಕೊಳ್ಳಿ.",
        "expected_symptoms": ["Fever", "Headache"], "expected_medications": ["Paracetamol"], "expected_negations": [],
    },
    {
        "sample_id": "KN-010", "language": "kn",
        "transcript": "Patient: ಬಹುಶಃ ಗ್ಯಾಸ್ಟ್ರೈಟಿಸ್ ಇದೆ. ಹೊಟ್ಟೆ ನೋವು 3 ದಿನಗಳಿಂದ ಇದೆ.\nDoctor: ಪ್ಯಾಂಟೊಪ್ರಜೋಲ್ 40 mg ದಿನಕ್ಕೆ ಒಂದು ಬಾರಿ. 5 ದಿನಗಳ ನಂತರ ಮರುಭೇಟಿ ನೀಡಿ.",
        "expected_symptoms": ["Abdominal pain"], "expected_medications": ["Pantoprazole"], "expected_negations": [],
    },
]


def main() -> None:
    (BASE / "synthetic_consultations").mkdir(parents=True, exist_ok=True)
    (BASE / "reference_transcripts").mkdir(parents=True, exist_ok=True)
    (BASE / "entity_annotations").mkdir(parents=True, exist_ok=True)

    full_path = BASE / "synthetic_consultations" / "consultations_30.json"
    full_path.write_text(json.dumps(SAMPLES, ensure_ascii=False, indent=2), encoding="utf-8")

    # Separate reference transcripts and annotations
    refs = [{"sample_id": s["sample_id"], "language": s["language"], "transcript": s["transcript"]} for s in SAMPLES]
    (BASE / "reference_transcripts" / "references.json").write_text(json.dumps(refs, ensure_ascii=False, indent=2), encoding="utf-8")

    anns = [
        {
            "sample_id": s["sample_id"],
            "language": s["language"],
            "expected_symptoms": s["expected_symptoms"],
            "expected_medications": s["expected_medications"],
            "expected_negations": s["expected_negations"],
        }
        for s in SAMPLES
    ]
    (BASE / "entity_annotations" / "annotations.json").write_text(json.dumps(anns, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(SAMPLES)} synthetic consultation samples.")


if __name__ == "__main__":
    main()
