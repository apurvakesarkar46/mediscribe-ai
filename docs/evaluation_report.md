# Evaluation Report — Synthetic Validation Dataset (30 Samples)

Measured using `scripts/evaluate_dataset.py` on **30 fictional, synthetic consultation transcripts** (10 English, 10 Hindi, 10 Kannada). Raw JSON output is stored in `dataset/evaluation/measured_results.json`.

> **Important:** These numbers reflect **synthetic text transcripts** processed by the rule-grounded multilingual NLP and SOAP services. They do **not** represent real-world clinical accuracy or audio ASR WER/CER. Before clinical deployment, run `compute_wer()` and `compute_cer()` against real physician-reviewed audio recordings using `faster-whisper`.

## Measured Results (Actual Script Output)

| Metric | Value | Details |
| :--- | :---: | :--- |
| Total synthetic samples | 30 | 10 English, 10 Hindi, 10 Kannada |
| Language Identification Accuracy | **1.0000 (30/30)** | EN: 10/10, HI: 10/10, KN: 10/10 |
| Symptom Extraction (P / R / F1) | **1.00 / 1.00 / 1.00** | TP=48, FP=0, FN=0 |
| Medication Extraction (P / R / F1) | **1.00 / 1.00 / 1.00** | TP=27, FP=0, FN=0 |
| Negation Detection (P / R / F1) | **1.00 / 1.00 / 1.00** | TP=23, FP=0, FN=0 |
| SOAP Section Completeness | **1.0000 (30/30)** | All S/O/A/P + Chief Complaint populated |

## Known Limitations
- Synthetic dataset vocabulary overlaps cleanly with the multilingual clinical lexicon. Real OPD speech includes code-switching (Hinglish/Kanglish), abbreviations, typos, and overlapping speakers.
- Audio WER/CER evaluation requires installing `requirements-ml.txt` (`faster-whisper`) and supplying labeled audio files.
