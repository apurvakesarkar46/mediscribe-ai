"""Comprehensive unit, integration, chatbot, security, and end-to-end tests for MediScribe AI."""
import io
import os
import struct
import wave
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = "sqlite:///./test_mediscribe.db"

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.main import app  # noqa: E402
from app.services.nlp.medical_nlp import medical_nlp_service  # noqa: E402
from app.services.transcription.asr_service import detect_script_language  # noqa: E402
from app.utils.seed import seed_database  # noqa: E402


def _make_wav_bytes(duration_sec: float = 0.5, sample_rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    n_frames = int(duration_sec * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<" + "h" * n_frames, *([0] * n_frames)))
    return buf.getvalue()


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    with TestClient(app) as c:
        yield c

    Base.metadata.drop_all(bind=engine)
    if os.path.exists("test_mediscribe.db"):
        os.remove("test_mediscribe.db")


def _auth_header(client: TestClient, email: str, password: str) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_health_endpoint(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["chatbot_enabled"] is True


def test_auth_validation_and_rbac(client: TestClient):
    # Invalid password
    r = client.post("/api/auth/login", json={"email": "doctor@mediscribe.demo", "password": "wrong"})
    assert r.status_code == 401

    # Invalid email format
    r = client.post("/api/auth/login", json={"email": "not-an-email", "password": "123"})
    assert r.status_code == 422

    # Unauthorized protected access
    r = client.get("/api/patients")
    assert r.status_code == 401

    # Expired token
    expired = create_access_token("fake-id", "doctor", expires_delta=timedelta(seconds=-10))
    r = client.get("/api/patients", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401

    # Doctor denied admin endpoint
    doc_h = _auth_header(client, "doctor@mediscribe.demo", "DoctorPassword123!")
    r = client.get("/api/admin/users", headers=doc_h)
    assert r.status_code == 403

    # Admin allowed admin endpoint
    adm_h = _auth_header(client, "admin@mediscribe.demo", "AdminPassword123!")
    r = client.get("/api/admin/users", headers=adm_h)
    assert r.status_code == 200
    assert len(r.json()) >= 3


def test_nlp_multilingual_and_negation():
    assert detect_script_language("Fever and headache for 3 days")[0] == "en"
    assert detect_script_language("मुझे 3 दिनों से बुखार है")[0] == "hi"
    assert detect_script_language("ನನಗೆ 3 ದಿನಗಳಿಂದ ಜ್ವರ ಇದೆ")[0] == "kn"

    ents = medical_nlp_service.extract(
        "Fever for 3 days and headache since yesterday. No history of diabetes. Paracetamol 500 mg twice daily."
    )
    sym = {e.normalized_text for e in ents if e.category == "symptom" and not e.negation}
    neg = {e.normalized_text for e in ents if e.negation}
    meds = [e for e in ents if e.category == "medication"]
    assert "Fever" in sym and "Headache" in sym
    assert "Diabetes mellitus" in neg
    assert meds and meds[0].normalized_text == "Paracetamol"
    assert meds[0].associated_dosage == "500 mg"


def test_patient_duplicate_and_isolation(client: TestClient):
    doc_h = _auth_header(client, "doctor@mediscribe.demo", "DoctorPassword123!")

    # Invalid patient data
    r = client.post("/api/patients", json={"full_name": "A", "age": -5}, headers=doc_h)
    assert r.status_code == 422

    # Valid registration
    payload = {"full_name": "Test Patient Alpha", "age": 41, "contact_phone": "+91-99999-11111"}
    r = client.post("/api/patients", json=payload, headers=doc_h)
    assert r.status_code == 201
    pt_id = r.json()["id"]

    # Duplicate rejected
    r_dup = client.post("/api/patients", json=payload, headers=doc_h)
    assert r_dup.status_code == 409

    # Register second doctor and verify isolation
    r_reg = client.post(
        "/api/auth/register",
        json={
            "email": "doctor2@mediscribe.demo",
            "full_name": "Dr. Second",
            "password": "SecondPassword123",
        },
    )
    assert r_reg.status_code == 201
    doc2_h = {"Authorization": f"Bearer {r_reg.json()['access_token']}"}
    r_unauth = client.get(f"/api/patients/{pt_id}", headers=doc2_h)
    assert r_unauth.status_code == 403


def test_full_end_to_end_workflow_and_chatbot(client: TestClient):
    h = _auth_header(client, "doctor@mediscribe.demo", "DoctorPassword123!")

    # 1. Register patient
    pr = client.post(
        "/api/patients",
        json={
            "full_name": "E2E Synthetic Patient",
            "age": 35,
            "gender": "Female",
            "known_allergies": "Penicillin rash",
            "medical_history": "Mild asthma",
        },
        headers=h,
    )
    assert pr.status_code == 201
    patient_id = pr.json()["id"]

    # 2. Create consultation with consent
    cr = client.post(
        "/api/consultations",
        json={
            "patient_id": patient_id,
            "primary_language": "en",
            "consultation_type": "OPD General",
            "consent_obtained": True,
        },
        headers=h,
    )
    assert cr.status_code == 201
    consult_id = cr.json()["id"]

    # 3. Audio validation checks
    # Unsupported format
    r_bad = client.post(
        f"/api/consultations/{consult_id}/audio",
        files={"file": ("note.txt", b"hello", "text/plain")},
        headers=h,
    )
    assert r_bad.status_code == 400
    # Empty file
    r_empty = client.post(
        f"/api/consultations/{consult_id}/audio",
        files={"file": ("empty.wav", b"", "audio/wav")},
        headers=h,
    )
    assert r_empty.status_code == 400
    # Corrupted WAV
    r_corrupt = client.post(
        f"/api/consultations/{consult_id}/audio",
        files={"file": ("bad.wav", b"not-a-real-wav", "audio/wav")},
        headers=h,
    )
    assert r_corrupt.status_code == 400
    # Valid WAV
    r_ok = client.post(
        f"/api/consultations/{consult_id}/audio",
        files={"file": ("consult.wav", _make_wav_bytes(), "audio/wav")},
        headers=h,
    )
    assert r_ok.status_code == 201

    # 4. Transcribe using realistic clinical transcript
    tr = client.post(
        f"/api/consultations/{consult_id}/transcribe",
        json={
            "language": "en",
            "manual_transcript_text": (
                "Doctor: What brings you in today?\n"
                "Patient: Fever for 3 days and cough since yesterday. No chest pain or diabetes.\n"
                "Doctor: BP is 120/78 mmHg. Paracetamol 500 mg twice daily for 3 days. Follow up after 3 days."
            ),
        },
        headers=h,
    )
    assert tr.status_code == 201
    assert tr.json()["detected_language"] == "en"

    # 5. Extract entities
    er = client.post(f"/api/consultations/{consult_id}/extract-entities", json={}, headers=h)
    assert er.status_code == 200
    assert len(er.json()) >= 4

    # 6. Generate SOAP notes
    nr = client.post(f"/api/consultations/{consult_id}/generate-notes", headers=h)
    assert nr.status_code == 201
    note_id = nr.json()["id"]
    assert "Fever" in nr.json()["chief_complaint"]
    assert "diabetes" in nr.json()["subjective"].lower()

    # 7. Edit note (creates version 2)
    ur = client.put(
        f"/api/notes/{note_id}",
        json={"follow_up": "Review in OPD after 3 days or earlier if worsening.", "change_summary": "Refined follow-up"},
        headers=h,
    )
    assert ur.status_code == 200
    assert ur.json()["version"] == 2

    # 8. Approve note
    ar = client.post(f"/api/notes/{note_id}/approve", json={"comments": "Verified in E2E test"}, headers=h)
    assert ar.status_code == 200
    assert ar.json()["status"] == "approved"

    # 9. Generate and download PDF
    pdf_r = client.post(f"/api/consultations/{consult_id}/generate-pdf", headers=h)
    assert pdf_r.status_code == 201
    rep_id = pdf_r.json()["id"]
    dl_r = client.get(f"/api/reports/{rep_id}", headers=h)
    assert dl_r.status_code == 200
    assert dl_r.content.startswith(b"%PDF")

    # 10. Ask Clinical Chatbot grounded in this consultation
    ch1 = client.post(
        "/api/chat",
        json={"message": "What allergies are recorded?", "consultation_id": consult_id},
        headers=h,
    )
    assert ch1.status_code == 200
    assert "Penicillin rash" in ch1.json()["assistant_message"]["content"]
    conv_id = ch1.json()["conversation_id"]

    ch2 = client.post(
        "/api/chat",
        json={"message": "Summarize the SOAP note", "conversation_id": conv_id},
        headers=h,
    )
    assert ch2.status_code == 200
    assert "SOAP Summary" in ch2.json()["assistant_message"]["content"]

    # Delete chat conversation
    del_r = client.delete(f"/api/chat/conversations/{conv_id}", headers=h)
    assert del_r.status_code == 200

    # 11. Reject workflow on a second note
    nr2 = client.post(f"/api/consultations/{consult_id}/generate-notes", headers=h)
    rej = client.post(f"/api/notes/{nr2.json()['id']}/reject", json={"comments": "Needs re-check"}, headers=h)
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"

    # 12. Analytics reflect real records
    an = client.get("/api/analytics/dashboard", headers=h)
    assert an.status_code == 200
    assert an.json()["total_patients"] >= 1
    assert an.json()["total_consultations"] >= 1
