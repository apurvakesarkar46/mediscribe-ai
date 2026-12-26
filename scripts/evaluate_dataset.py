"""Evaluate MediScribe AI NLP, Language Detection, and SOAP Completeness on the 30 synthetic samples.

Reports actual measured metrics (never fabricated). Also provides WER/CER functions
for evaluating real ASR outputs against reference transcripts.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.llm.soap_service import llm_service  # noqa: E402
from app.services.nlp.medical_nlp import medical_nlp_service  # noqa: E402
from app.services.transcription.asr_service import detect_script_language  # noqa: E402


def _levenshtein(a, b):
    dp = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev = dp[0]
        dp[0] = i
        for j, y in enumerate(b, 1):
            cur = dp[j]
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (x != y))
            prev = cur
    return dp[-1]


def compute_wer(reference: str, hypothesis: str) -> float:
    r_words = reference.strip().split()
    h_words = hypothesis.strip().split()
    if not r_words:
        return 0.0
    return round(_levenshtein(r_words, h_words) / len(r_words), 4)


def compute_cer(reference: str, hypothesis: str) -> float:
    r_chars = list(reference.strip())
    h_chars = list(hypothesis.strip())
    if not r_chars:
        return 0.0
    return round(_levenshtein(r_chars, h_chars) / len(r_chars), 4)


def _prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4)}


def main() -> None:
    dataset_path = ROOT / "dataset" / "synthetic_consultations" / "consultations_30.json"
    samples = json.loads(dataset_path.read_text(encoding="utf-8"))

    lang_correct = 0
    sym_tp = sym_fp = sym_fn = 0
    med_tp = med_fp = med_fn = 0
    neg_tp = neg_fp = neg_fn = 0
    soap_complete = 0
    by_lang = {"en": {"count": 0, "lang_ok": 0}, "hi": {"count": 0, "lang_ok": 0}, "kn": {"count": 0, "lang_ok": 0}}

    for s in samples:
        lang = s["language"]
        by_lang[lang]["count"] += 1
        pred_lang, _ = detect_script_language(s["transcript"])
        if pred_lang == lang:
            lang_correct += 1
            by_lang[lang]["lang_ok"] += 1

        ents = medical_nlp_service.extract(s["transcript"], lang)
        pred_sym = {e.normalized_text for e in ents if e.category == "symptom" and not e.negation}
        exp_sym = set(s["expected_symptoms"])
        sym_tp += len(pred_sym & exp_sym)
        sym_fp += len(pred_sym - exp_sym)
        sym_fn += len(exp_sym - pred_sym)

        pred_med = {e.normalized_text for e in ents if e.category == "medication" and not e.negation}
        exp_med = set(s["expected_medications"])
        med_tp += len(pred_med & exp_med)
        med_fp += len(pred_med - exp_med)
        med_fn += len(exp_med - pred_med)

        pred_neg = {e.normalized_text for e in ents if e.negation}
        exp_neg = set(s["expected_negations"])
        neg_tp += len(pred_neg & exp_neg)
        neg_fp += len(pred_neg - exp_neg)
        neg_fn += len(exp_neg - pred_neg)

        soap, _, _ = llm_service.generate_soap(transcript=s["transcript"], entities=ents)
        if all([soap.chief_complaint, soap.subjective, soap.objective, soap.assessment, soap.plan]):
            soap_complete += 1

    report = {
        "dataset_type": "synthetic_fictional_30_samples",
        "total_samples": len(samples),
        "note": "Measured on synthetic text transcripts. Real-world audio ASR WER/CER requires running faster-whisper against recorded clinical audio.",
        "language_identification_accuracy": round(lang_correct / len(samples), 4),
        "per_language_id": by_lang,
        "nlp_metrics": {
            "symptom_extraction": _prf(sym_tp, sym_fp, sym_fn),
            "medication_extraction": _prf(med_tp, med_fp, med_fn),
            "negation_detection": _prf(neg_tp, neg_fp, neg_fn),
        },
        "soap_completeness_rate": round(soap_complete / len(samples), 4),
    }

    out_dir = ROOT / "dataset" / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "measured_results.json"
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
