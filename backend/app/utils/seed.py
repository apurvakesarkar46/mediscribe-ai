"""Idempotent database seeding with synthetic demo users, patients, and multilingual consultations."""
from datetime import date, datetime, timedelta, timezone
import logging

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    ClinicalNote,
    ClinicalNoteVersion,
    ConsentRecord,
    Consultation,
    ConsultationStatus,
    DoctorProfile,
    ExtractedClinicalEntity,
    NoteStatus,
    Patient,
    ReviewRecord,
    Role,
    RoleName,
    TranscriptSegment,
    Transcription,
    User,
)
from app.services.llm.soap_service import llm_service
from app.services.nlp.medical_nlp import medical_nlp_service
from app.services.transcription.asr_service import segment_conversation

logger = logging.getLogger(__name__)


def seed_roles(db: Session) -> dict[str, Role]:
    specs = [
        (RoleName.ADMIN.value, "Full platform administration and audit access"),
        (RoleName.DOCTOR.value, "Create patients, record consultations, edit and approve notes"),
        (RoleName.REVIEWER.value, "Review, comment, approve, or reject clinical documentation"),
    ]
    roles: dict[str, Role] = {}
    for name, desc in specs:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=desc)
            db.add(role)
            db.flush()
        roles[name] = role
    return roles


def seed_database(db: Session) -> None:
    """Create demo roles, synthetic accounts, and fictional clinical records if absent."""
    roles = seed_roles(db)

    demo_accounts = [
        {
            "email": "admin@mediscribe.demo",
            "full_name": "Dr. Kavya Nair (Admin)",
            "password": "AdminPassword123!",
            "role": RoleName.ADMIN.value,
            "specialization": "Health Informatics",
            "reg_no": "MCI-ADM-0001",
            "department": "Administration",
        },
        {
            "email": "doctor@mediscribe.demo",
            "full_name": "Dr. Rohan Deshmukh",
            "password": "DoctorPassword123!",
            "role": RoleName.DOCTOR.value,
            "specialization": "General Medicine",
            "reg_no": "KMC-SYN-2041",
            "department": "General OPD",
        },
        {
            "email": "reviewer@mediscribe.demo",
            "full_name": "Dr. Ananya Rao",
            "password": "ReviewerPassword123!",
            "role": RoleName.REVIEWER.value,
            "specialization": "Internal Medicine",
            "reg_no": "KMC-SYN-3108",
            "department": "Clinical Quality",
        },
    ]

    users: dict[str, User] = {}
    for acc in demo_accounts:
        user = db.query(User).filter(User.email == acc["email"]).first()
        if not user:
            user = User(
                email=acc["email"],
                full_name=acc["full_name"],
                hashed_password=hash_password(acc["password"]),
                role_id=roles[acc["role"]].id,
                is_active=True,
                is_email_verified=True,
            )
            db.add(user)
            db.flush()
            profile = DoctorProfile(
                user_id=user.id,
                specialization=acc["specialization"],
                registration_number=acc["reg_no"],
                department=acc["department"],
                hospital_name="MediScribe Synthetic OPD Clinic",
                preferred_language="en",
            )
            db.add(profile)
            db.flush()
        users[acc["email"]] = user

    doctor = users["doctor@mediscribe.demo"]
    reviewer = users["reviewer@mediscribe.demo"]

    # Skip demo clinical data if already seeded
    if db.query(Patient).count() > 0:
        db.commit()
        return

    synthetic_patients = [
        {
            "code": "PT-2026-DEMO01",
            "full_name": "Aarav Kulkarni",
            "age": 34,
            "dob": date(1992, 4, 15),
            "gender": "Male",
            "phone": "+91-90000-00101",
            "history": "No prior chronic illness reported.",
            "allergies": "No known drug allergies",
            "meds": "None",
        },
        {
            "code": "PT-2026-DEMO02",
            "full_name": "Priya Verma",
            "age": 48,
            "dob": date(1978, 9, 22),
            "gender": "Female",
            "phone": "+91-90000-00102",
            "history": "Known case of hypertension for 4 years.",
            "allergies": "Penicillin (mild rash)",
            "meds": "Amlodipine 5 mg once daily",
        },
        {
            "code": "PT-2026-DEMO03",
            "full_name": "Suresh Gowda",
            "age": 56,
            "dob": date(1970, 1, 10),
            "gender": "Male",
            "phone": "+91-90000-00103",
            "history": "History of Type 2 Diabetes Mellitus.",
            "allergies": "No known allergies",
            "meds": "Metformin 500 mg twice daily",
        },
        {
            "code": "PT-2026-DEMO04",
            "full_name": "Meera Iyer",
            "age": 29,
            "dob": date(1997, 6, 3),
            "gender": "Female",
            "phone": "+91-90000-00104",
            "history": "Occasional migraine.",
            "allergies": "Sulfa drugs",
            "meds": "None regularly",
        },
    ]

    patients: list[Patient] = []
    for sp in synthetic_patients:
        p = Patient(
            patient_code=sp["code"],
            full_name=sp["full_name"],
            age=sp["age"],
            date_of_birth=sp["dob"],
            gender=sp["gender"],
            contact_phone=sp["phone"],
            medical_history=sp["history"],
            known_allergies=sp["allergies"],
            existing_medications=sp["meds"],
            created_by_id=doctor.id,
        )
        db.add(p)
        db.flush()
        patients.append(p)

    now = datetime.now(timezone.utc)
    sample_consults = [
        {
            "code": "OPD-DEMO-001",
            "patient": patients[0],
            "lang": "en",
            "type": "OPD General",
            "days_ago": 35,
            "status": ConsultationStatus.APPROVED.value,
            "note_status": NoteStatus.APPROVED.value,
            "complaint": "Fever and headache for 3 days",
            "transcript": (
                "Doctor: What symptoms are you experiencing today?\n"
                "Patient: I have had fever for 3 days and headache since yesterday. No history of diabetes or asthma.\n"
                "Doctor: Any known drug allergies?\n"
                "Patient: No known allergies.\n"
                "Doctor: BP is 118/76 mmHg, temperature is 100.4 F, pulse is 84 bpm. Likely viral fever.\n"
                "Doctor: Rest and adequate hydration advised. Paracetamol 500 mg twice daily after food for 3 days. Follow up after 3 days."
            ),
        },
        {
            "code": "OPD-DEMO-002",
            "patient": patients[1],
            "lang": "hi",
            "type": "Follow-up OPD",
            "days_ago": 14,
            "status": ConsultationStatus.PENDING_REVIEW.value,
            "note_status": NoteStatus.PENDING_REVIEW.value,
            "complaint": "Cough and sore throat (Hindi)",
            "transcript": (
                "Doctor: आज आपको क्या तकलीफ़ है?\n"
                "Patient: मुझे 4 दिनों से खांसी और गले में खराश है। बुखार नहीं है।\n"
                "Doctor: कोई उच्च रक्तचाप का इतिहास है?\n"
                "Patient: जी, पहले से बीपी है और मैं दवा ले रही हूं।\n"
                "Doctor: BP is 130/84 mmHg. आराम करें और पर्याप्त पानी पिएं। सेटिरिज़िन 10 mg रात को और पैरासिटामोल 500 mg दिन में दो बार 3 दिन के लिए। 5 दिन बाद फिर दिखाएं।"
            ),
        },
        {
            "code": "OPD-DEMO-003",
            "patient": patients[2],
            "lang": "kn",
            "type": "Chronic Care OPD",
            "days_ago": 3,
            "status": ConsultationStatus.DOCUMENTATION_GENERATED.value,
            "note_status": NoteStatus.DRAFT.value,
            "complaint": "Fatigue and dizziness (Kannada)",
            "transcript": (
                "Doctor: ಇಂದು ನಿಮಗೆ ಯಾವ ತೊಂದರೆ ಇದೆ?\n"
                "Patient: ನನಗೆ 5 ದಿನಗಳಿಂದ ಆಯಾಸ ಮತ್ತು ತಲೆಸುತ್ತು ಇದೆ. ಜ್ವರ ಇಲ್ಲ.\n"
                "Doctor: ನಿಮಗೆ ಮಧುಮೇಹ ಇದೆಯೇ?\n"
                "Patient: ಹೌದು, ಮಧುಮೇಹ ಇದೆ ಮತ್ತು ಮೆಟ್‌ಫಾರ್ಮಿನ್ 500 mg ತೆಗೆದುಕೊಳ್ಳುತ್ತಿದ್ದೇನೆ.\n"
                "Doctor: BP is 126/80 mmHg. ರಕ್ತ ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ. ವಿಶ್ರಾಂತಿ ಮತ್ತು ಸಾಕಷ್ಟು ನೀರು ಕುಡಿಯಿರಿ. 3 ದಿನಗಳ ನಂತರ ಮರುಭೇಟಿ ನೀಡಿ."
            ),
        },
    ]

    for sc in sample_consults:
        cdate = now - timedelta(days=sc["days_ago"])
        consult = Consultation(
            consultation_code=sc["code"],
            patient_id=sc["patient"].id,
            doctor_id=doctor.id,
            consultation_date=cdate,
            consultation_type=sc["type"],
            primary_language=sc["lang"],
            chief_complaint_summary=sc["complaint"],
            recording_status="uploaded",
            status=sc["status"],
            consent_obtained=True,
        )
        db.add(consult)
        db.flush()

        db.add(
            ConsentRecord(
                patient_id=sc["patient"].id,
                consultation_id=consult.id,
                recorded_by_id=doctor.id,
                consent_given=True,
                consent_method="verbal_confirmed",
                notes="Synthetic demo consultation consent record.",
            )
        )

        tr = Transcription(
            consultation_id=consult.id,
            version=1,
            engine_name="synthetic-seed",
            detected_language=sc["lang"],
            requested_language=sc["lang"],
            language_confidence=0.98,
            original_text=sc["transcript"],
            avg_confidence=0.91,
            has_low_confidence=False,
            audio_duration_seconds=42.0,
            status="completed",
            is_active=True,
        )
        db.add(tr)
        db.flush()

        for seg in segment_conversation(sc["transcript"], 42.0):
            db.add(
                TranscriptSegment(
                    transcription_id=tr.id,
                    segment_index=seg.segment_index,
                    speaker=seg.speaker,
                    speaker_confirmed=seg.speaker_confirmed,
                    start_time=seg.start_time,
                    end_time=seg.end_time,
                    text=seg.text,
                    confidence=seg.confidence,
                    is_uncertain=seg.is_uncertain,
                )
            )

        # Run actual NLP extractor
        entities = medical_nlp_service.extract(sc["transcript"], sc["lang"])
        for ent in entities:
            db.add(
                ExtractedClinicalEntity(
                    consultation_id=consult.id,
                    transcription_id=tr.id,
                    category=ent.category,
                    text=ent.text,
                    normalized_text=ent.normalized_text,
                    negation=ent.negation,
                    temporality=ent.temporality,
                    certainty=ent.certainty,
                    associated_duration=ent.associated_duration,
                    associated_dosage=ent.associated_dosage,
                    associated_frequency=ent.associated_frequency,
                    source_context=ent.source_context,
                    confidence=ent.confidence,
                )
            )

        # Run actual grounded SOAP generator
        soap, provider, model = llm_service.generate_soap(
            transcript=sc["transcript"],
            entities=entities,
            patient_context={
                "known_allergies": sc["patient"].known_allergies,
                "medical_history": sc["patient"].medical_history,
            },
        )
        note_dict = soap.model_dump()
        note = ClinicalNote(
            consultation_id=consult.id,
            created_by_id=doctor.id,
            status=sc["note_status"],
            llm_provider=provider,
            llm_model=model,
            chief_complaint=soap.chief_complaint,
            history_of_present_illness=soap.history_of_present_illness,
            subjective=soap.subjective,
            objective=soap.objective,
            assessment=soap.assessment,
            plan=soap.plan,
            consultation_summary=soap.consultation_summary,
            medications_json=soap.medications,
            allergies_text=soap.allergies_text,
            relevant_history=soap.relevant_history,
            follow_up=soap.follow_up,
            safety_flags_json=soap.safety_flags,
            source_transcript_snapshot=sc["transcript"],
            original_generated_json=note_dict,
            version=1,
            approved_by_id=reviewer.id if sc["note_status"] == NoteStatus.APPROVED.value else None,
            approved_at=cdate + timedelta(hours=2) if sc["note_status"] == NoteStatus.APPROVED.value else None,
        )
        db.add(note)
        db.flush()

        db.add(
            ClinicalNoteVersion(
                clinical_note_id=note.id,
                version_number=1,
                edited_by_id=doctor.id,
                change_summary="Initial AI-generated SOAP draft",
                content_snapshot_json=note_dict,
            )
        )

        if sc["note_status"] == NoteStatus.APPROVED.value:
            db.add(
                ReviewRecord(
                    clinical_note_id=note.id,
                    reviewer_id=reviewer.id,
                    decision="approved",
                    comments="Verified against transcript. Negative findings preserved.",
                )
            )

    db.commit()
    logger.info("Seeded MediScribe AI database with synthetic demo records.")
