"""Clinical AI Pipeline APIs: Transcription, Medical NLP, SOAP Notes, Review, and PDF Reports."""
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.api.consultations import _load_consult, can_access_consultation
from app.core.database import get_db
from app.core.dependencies import get_current_user, record_audit
from app.models import (
    ClinicalNote,
    ClinicalNoteVersion,
    ConsultationStatus,
    ExtractedClinicalEntity,
    GeneratedReport,
    NoteStatus,
    ReviewRecord,
    RoleName,
    TranscriptSegment,
    Transcription,
    User,
)
from app.schemas.schemas import (
    ClinicalNoteOut,
    ClinicalNoteUpdateRequest,
    ClinicalNoteVersionOut,
    ExtractEntitiesRequest,
    ExtractedEntityOut,
    GeneratedReportOut,
    ReviewDecisionRequest,
    ReviewRecordOut,
    TranscribeRequest,
    TranscriptSegmentSchema,
    TranscriptUpdateRequest,
    TranscriptionOut,
)
from app.services.documentation.pdf_service import generate_consultation_pdf
from app.services.llm.soap_service import llm_service
from app.services.nlp.medical_nlp import EntityCandidate, medical_nlp_service
from app.services.transcription.asr_service import transcription_service
from app.workers.jobs import complete_job, create_job, fail_job

router = APIRouter(tags=["AI Pipeline & Documentation"])


def _serialize_note(db: Session, note: ClinicalNote) -> ClinicalNoteOut:
    reviews_out = []
    for r in note.reviews:
        rev_user = db.query(User).filter(User.id == r.reviewer_id).first()
        reviews_out.append(
            ReviewRecordOut(
                id=r.id,
                clinical_note_id=r.clinical_note_id,
                reviewer_id=r.reviewer_id,
                reviewer_name=rev_user.full_name if rev_user else None,
                decision=r.decision,
                comments=r.comments,
                reviewed_at=r.reviewed_at,
            )
        )
    versions_out = [ClinicalNoteVersionOut.model_validate(v) for v in note.versions]
    return ClinicalNoteOut(
        id=note.id,
        consultation_id=note.consultation_id,
        created_by_id=note.created_by_id,
        status=note.status,
        llm_provider=note.llm_provider,
        llm_model=note.llm_model,
        chief_complaint=note.chief_complaint,
        history_of_present_illness=note.history_of_present_illness,
        subjective=note.subjective,
        objective=note.objective,
        assessment=note.assessment,
        plan=note.plan,
        consultation_summary=note.consultation_summary,
        medications_json=note.medications_json or [],
        allergies_text=note.allergies_text,
        relevant_history=note.relevant_history,
        follow_up=note.follow_up,
        safety_flags_json=note.safety_flags_json or [],
        source_transcript_snapshot=note.source_transcript_snapshot,
        original_generated_json=note.original_generated_json,
        version=note.version,
        approved_by_id=note.approved_by_id,
        approved_at=note.approved_at,
        created_at=note.created_at,
        updated_at=note.updated_at,
        reviews=reviews_out,
        versions=versions_out,
    )


def _get_active_transcription(db: Session, consultation_id: str) -> Optional[Transcription]:
    return (
        db.query(Transcription)
        .options(joinedload(Transcription.segments))
        .filter(Transcription.consultation_id == consultation_id, Transcription.is_active.is_(True))
        .order_by(Transcription.version.desc())
        .first()
    )


# ==================== TRANSCRIPTION ====================

@router.post("/consultations/{consultation_id}/transcribe", response_model=TranscriptionOut, status_code=status.HTTP_201_CREATED)
def transcribe_consultation(
    consultation_id: str,
    payload: TranscribeRequest = TranscribeRequest(),
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    latest_audio = sorted(consult.audio_recordings, key=lambda a: a.created_at, reverse=True)[0] if consult.audio_recordings else None
    if not latest_audio and not payload.manual_transcript_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload or record consultation audio, or provide transcript text.",
        )

    job = create_job(db, consultation_id=consult.id, job_type="transcription")
    consult.status = ConsultationStatus.PROCESSING.value
    db.flush()

    try:
        result = transcription_service.transcribe(
            audio_path=latest_audio.storage_path if latest_audio else None,
            requested_language=payload.language or consult.primary_language,
            audio_duration_seconds=latest_audio.duration_seconds if latest_audio else None,
            manual_transcript_text=payload.manual_transcript_text,
        )
        # Deactivate prior versions
        prev_count = db.query(Transcription).filter(Transcription.consultation_id == consult.id).count()
        db.query(Transcription).filter(Transcription.consultation_id == consult.id).update({"is_active": False})

        tr = Transcription(
            consultation_id=consult.id,
            audio_recording_id=latest_audio.id if latest_audio else None,
            version=prev_count + 1,
            engine_name=result.engine_name,
            detected_language=result.detected_language,
            requested_language=payload.language or consult.primary_language,
            language_confidence=result.language_confidence,
            original_text=result.full_text,
            avg_confidence=result.avg_confidence,
            has_low_confidence=result.has_low_confidence,
            audio_duration_seconds=result.audio_duration_seconds,
            status="completed",
            is_active=True,
        )
        db.add(tr)
        db.flush()

        for seg in result.segments:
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

        consult.status = ConsultationStatus.TRANSCRIPTION_COMPLETED.value
        consult.primary_language = result.detected_language or consult.primary_language
        complete_job(db, job, {"engine": result.engine_name, "language": result.detected_language})
        record_audit(db, user=current_user, action="transcription.create", resource_type="consultation", resource_id=consult.id, details={"engine": result.engine_name}, request=request)
        db.commit()
    except Exception as exc:
        fail_job(db, job, str(exc))
        consult.status = ConsultationStatus.FAILED.value
        db.commit()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Transcription failed: {exc}")

    return TranscriptionOut.model_validate(_get_active_transcription(db, consult.id))


@router.get("/consultations/{consultation_id}/transcript", response_model=TranscriptionOut)
def get_transcript(
    consultation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    tr = _get_active_transcription(db, consult.id)
    if not tr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No transcript available for this consultation.")
    return TranscriptionOut.model_validate(tr)


@router.put("/consultations/{consultation_id}/transcript", response_model=TranscriptionOut)
def update_transcript(
    consultation_id: str,
    payload: TranscriptUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    tr = _get_active_transcription(db, consult.id)
    if not tr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active transcript found.")

    tr.edited_text = payload.edited_text.strip()
    if payload.segments is not None:
        db.query(TranscriptSegment).filter(TranscriptSegment.transcription_id == tr.id).delete()
        for idx, seg in enumerate(payload.segments):
            db.add(
                TranscriptSegment(
                    transcription_id=tr.id,
                    segment_index=idx,
                    speaker=seg.speaker,
                    speaker_confirmed=seg.speaker_confirmed,
                    start_time=seg.start_time,
                    end_time=seg.end_time,
                    text=seg.text,
                    confidence=seg.confidence,
                    is_uncertain=seg.is_uncertain,
                )
            )
    record_audit(db, user=current_user, action="transcription.edit", resource_type="consultation", resource_id=consult.id, request=request)
    db.commit()
    return TranscriptionOut.model_validate(_get_active_transcription(db, consult.id))


# ==================== MEDICAL NLP ====================

@router.post("/consultations/{consultation_id}/extract-entities", response_model=List[ExtractedEntityOut])
def extract_entities(
    consultation_id: str,
    payload: ExtractEntitiesRequest = ExtractEntitiesRequest(),
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    tr = _get_active_transcription(db, consult.id)
    source_text = payload.text or (tr.edited_text or tr.original_text if tr else None)
    if not source_text or not source_text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No transcript text available for NLP extraction.")

    job = create_job(db, consultation_id=consult.id, job_type="nlp")
    try:
        candidates = medical_nlp_service.extract(source_text, payload.language or consult.primary_language)
        db.query(ExtractedClinicalEntity).filter(ExtractedClinicalEntity.consultation_id == consult.id).delete()
        rows: List[ExtractedClinicalEntity] = []
        for c in candidates:
            ent = ExtractedClinicalEntity(
                consultation_id=consult.id,
                transcription_id=tr.id if tr else None,
                category=c.category,
                text=c.text,
                normalized_text=c.normalized_text,
                negation=c.negation,
                temporality=c.temporality,
                certainty=c.certainty,
                associated_duration=c.associated_duration,
                associated_dosage=c.associated_dosage,
                associated_frequency=c.associated_frequency,
                source_context=c.source_context,
                confidence=c.confidence,
            )
            db.add(ent)
            rows.append(ent)
        complete_job(db, job, {"entity_count": len(rows)})
        record_audit(db, user=current_user, action="nlp.extract", resource_type="consultation", resource_id=consult.id, details={"count": len(rows)}, request=request)
        db.commit()
    except Exception as exc:
        fail_job(db, job, str(exc))
        db.commit()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"NLP extraction failed: {exc}")

    return [ExtractedEntityOut.model_validate(r) for r in db.query(ExtractedClinicalEntity).filter(ExtractedClinicalEntity.consultation_id == consult.id).all()]


@router.get("/consultations/{consultation_id}/entities", response_model=List[ExtractedEntityOut])
def get_entities(
    consultation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    ents = db.query(ExtractedClinicalEntity).filter(ExtractedClinicalEntity.consultation_id == consult.id).order_by(ExtractedClinicalEntity.category, ExtractedClinicalEntity.created_at).all()
    return [ExtractedEntityOut.model_validate(e) for e in ents]


# ==================== SOAP NOTES & REVIEW ====================

@router.post("/consultations/{consultation_id}/generate-notes", response_model=ClinicalNoteOut, status_code=status.HTTP_201_CREATED)
def generate_notes(
    consultation_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    tr = _get_active_transcription(db, consult.id)
    if not tr:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please transcribe the consultation first.")

    transcript_text = tr.edited_text or tr.original_text
    db_entities = db.query(ExtractedClinicalEntity).filter(ExtractedClinicalEntity.consultation_id == consult.id).all()
    if not db_entities:
        # Automatically extract entities if not run yet
        candidates = medical_nlp_service.extract(transcript_text, consult.primary_language)
        for c in candidates:
            db.add(
                ExtractedClinicalEntity(
                    consultation_id=consult.id,
                    transcription_id=tr.id,
                    category=c.category,
                    text=c.text,
                    normalized_text=c.normalized_text,
                    negation=c.negation,
                    temporality=c.temporality,
                    certainty=c.certainty,
                    associated_duration=c.associated_duration,
                    associated_dosage=c.associated_dosage,
                    associated_frequency=c.associated_frequency,
                    source_context=c.source_context,
                    confidence=c.confidence,
                )
            )
        db.flush()
    else:
        candidates = [
            EntityCandidate(
                category=e.category,
                text=e.text,
                normalized_text=e.normalized_text or e.text,
                negation=e.negation,
                temporality=e.temporality,
                certainty=e.certainty,
                associated_duration=e.associated_duration,
                associated_dosage=e.associated_dosage,
                associated_frequency=e.associated_frequency,
                source_context=e.source_context or "",
                confidence=e.confidence or 0.85,
            )
            for e in db_entities
        ]

    job = create_job(db, consultation_id=consult.id, job_type="soap")
    try:
        patient_ctx = {
            "known_allergies": consult.patient.known_allergies if consult.patient else None,
            "medical_history": consult.patient.medical_history if consult.patient else None,
            "existing_medications": consult.patient.existing_medications if consult.patient else None,
        }
        soap, provider, model = llm_service.generate_soap(
            transcript=transcript_text,
            entities=candidates,
            patient_context=patient_ctx,
        )
        snap = soap.model_dump()
        note = ClinicalNote(
            consultation_id=consult.id,
            created_by_id=current_user.id,
            status=NoteStatus.DRAFT.value,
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
            source_transcript_snapshot=transcript_text,
            original_generated_json=snap,
            version=1,
        )
        db.add(note)
        db.flush()
        db.add(
            ClinicalNoteVersion(
                clinical_note_id=note.id,
                version_number=1,
                edited_by_id=current_user.id,
                change_summary=f"Generated via {provider}",
                content_snapshot_json=snap,
            )
        )
        consult.status = ConsultationStatus.DOCUMENTATION_GENERATED.value
        consult.chief_complaint_summary = soap.chief_complaint[:250] if soap.chief_complaint else consult.chief_complaint_summary
        complete_job(db, job, {"provider": provider, "model": model})
        record_audit(db, user=current_user, action="note.generate", resource_type="clinical_note", resource_id=note.id, details={"provider": provider}, request=request)
        db.commit()
    except Exception as exc:
        fail_job(db, job, str(exc))
        db.commit()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"SOAP generation failed: {exc}")

    note = db.query(ClinicalNote).options(joinedload(ClinicalNote.reviews), joinedload(ClinicalNote.versions)).filter(ClinicalNote.id == note.id).first()
    return _serialize_note(db, note)


@router.get("/consultations/{consultation_id}/notes", response_model=List[ClinicalNoteOut])
def get_consultation_notes(
    consultation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    notes = (
        db.query(ClinicalNote)
        .options(joinedload(ClinicalNote.reviews), joinedload(ClinicalNote.versions))
        .filter(ClinicalNote.consultation_id == consult.id)
        .order_by(ClinicalNote.created_at.desc())
        .all()
    )
    return [_serialize_note(db, n) for n in notes]


@router.put("/notes/{note_id}", response_model=ClinicalNoteOut)
def update_note(
    note_id: str,
    payload: ClinicalNoteUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    note = db.query(ClinicalNote).filter(ClinicalNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clinical note not found.")
    consult = _load_consult(db, note.consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    editable = [
        "chief_complaint", "history_of_present_illness", "subjective", "objective",
        "assessment", "plan", "consultation_summary", "medications_json",
        "allergies_text", "relevant_history", "follow_up",
    ]
    data = payload.model_dump(exclude_unset=True)
    for field in editable:
        if field in data:
            setattr(note, field, data[field])

    note.version += 1
    if payload.submit_for_review:
        note.status = NoteStatus.PENDING_REVIEW.value
        consult.status = ConsultationStatus.PENDING_REVIEW.value

    snapshot = {
        "chief_complaint": note.chief_complaint,
        "history_of_present_illness": note.history_of_present_illness,
        "subjective": note.subjective,
        "objective": note.objective,
        "assessment": note.assessment,
        "plan": note.plan,
        "consultation_summary": note.consultation_summary,
        "medications": note.medications_json,
        "allergies_text": note.allergies_text,
        "relevant_history": note.relevant_history,
        "follow_up": note.follow_up,
    }
    db.add(
        ClinicalNoteVersion(
            clinical_note_id=note.id,
            version_number=note.version,
            edited_by_id=current_user.id,
            change_summary=payload.change_summary or "Doctor edit",
            content_snapshot_json=snapshot,
        )
    )
    record_audit(db, user=current_user, action="note.edit", resource_type="clinical_note", resource_id=note.id, details={"version": note.version}, request=request)
    db.commit()
    note = db.query(ClinicalNote).options(joinedload(ClinicalNote.reviews), joinedload(ClinicalNote.versions)).filter(ClinicalNote.id == note.id).first()
    return _serialize_note(db, note)


@router.post("/notes/{note_id}/approve", response_model=ClinicalNoteOut)
def approve_note(
    note_id: str,
    payload: ReviewDecisionRequest = ReviewDecisionRequest(),
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    note = db.query(ClinicalNote).filter(ClinicalNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clinical note not found.")
    consult = _load_consult(db, note.consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    note.status = NoteStatus.APPROVED.value
    note.approved_by_id = current_user.id
    note.approved_at = datetime.now(timezone.utc)
    consult.status = ConsultationStatus.APPROVED.value

    db.add(
        ReviewRecord(
            clinical_note_id=note.id,
            reviewer_id=current_user.id,
            decision="approved",
            comments=payload.comments or "Approved after clinical verification.",
        )
    )
    record_audit(db, user=current_user, action="note.approve", resource_type="clinical_note", resource_id=note.id, request=request)
    db.commit()
    note = db.query(ClinicalNote).options(joinedload(ClinicalNote.reviews), joinedload(ClinicalNote.versions)).filter(ClinicalNote.id == note.id).first()
    return _serialize_note(db, note)


@router.post("/notes/{note_id}/reject", response_model=ClinicalNoteOut)
def reject_note(
    note_id: str,
    payload: ReviewDecisionRequest = ReviewDecisionRequest(),
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    note = db.query(ClinicalNote).filter(ClinicalNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clinical note not found.")
    consult = _load_consult(db, note.consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    note.status = NoteStatus.REJECTED.value
    consult.status = ConsultationStatus.REJECTED.value
    db.add(
        ReviewRecord(
            clinical_note_id=note.id,
            reviewer_id=current_user.id,
            decision="rejected",
            comments=payload.comments or "Rejected; revisions requested.",
        )
    )
    record_audit(db, user=current_user, action="note.reject", resource_type="clinical_note", resource_id=note.id, request=request)
    db.commit()
    note = db.query(ClinicalNote).options(joinedload(ClinicalNote.reviews), joinedload(ClinicalNote.versions)).filter(ClinicalNote.id == note.id).first()
    return _serialize_note(db, note)


# ==================== PDF REPORTS ====================

@router.post("/consultations/{consultation_id}/generate-pdf", response_model=GeneratedReportOut, status_code=status.HTTP_201_CREATED)
def generate_pdf_report(
    consultation_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    note = (
        db.query(ClinicalNote)
        .filter(ClinicalNote.consultation_id == consult.id)
        .order_by(ClinicalNote.created_at.desc())
        .first()
    )
    if not note:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Generate SOAP documentation before exporting a PDF.")

    doctor_profile = consult.doctor.doctor_profile if consult.doctor else None
    filename, storage_path, size = generate_consultation_pdf(
        patient={
            "full_name": consult.patient.full_name if consult.patient else "Unknown",
            "patient_code": consult.patient.patient_code if consult.patient else "N/A",
            "age": consult.patient.age if consult.patient else None,
            "gender": consult.patient.gender if consult.patient else None,
            "medical_history": consult.patient.medical_history if consult.patient else None,
            "known_allergies": consult.patient.known_allergies if consult.patient else None,
        },
        consultation={
            "consultation_code": consult.consultation_code,
            "consultation_date": consult.consultation_date.isoformat(),
            "primary_language": consult.primary_language,
        },
        doctor={
            "full_name": consult.doctor.full_name if consult.doctor else "Doctor",
            "department": doctor_profile.department if doctor_profile else "OPD",
        },
        note={
            "status": note.status,
            "version": note.version,
            "approved_at": note.approved_at.isoformat() if note.approved_at else None,
            "chief_complaint": note.chief_complaint,
            "history_of_present_illness": note.history_of_present_illness,
            "subjective": note.subjective,
            "objective": note.objective,
            "assessment": note.assessment,
            "plan": note.plan,
            "relevant_history": note.relevant_history,
            "allergies_text": note.allergies_text,
            "follow_up": note.follow_up,
            "medications_json": note.medications_json or [],
        },
    )

    report = GeneratedReport(
        consultation_id=consult.id,
        clinical_note_id=note.id,
        generated_by_id=current_user.id,
        filename=filename,
        storage_path=storage_path,
        approval_status_at_generation=note.status,
        file_size_bytes=size,
    )
    db.add(report)
    db.flush()
    record_audit(db, user=current_user, action="report.generate_pdf", resource_type="report", resource_id=report.id, request=request)
    db.commit()
    db.refresh(report)
    return GeneratedReportOut.model_validate(report)


@router.get("/consultations/{consultation_id}/reports", response_model=List[GeneratedReportOut])
def list_consultation_reports(
    consultation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    reps = db.query(GeneratedReport).filter(GeneratedReport.consultation_id == consult.id).order_by(GeneratedReport.created_at.desc()).all()
    return [GeneratedReportOut.model_validate(r) for r in reps]


@router.get("/reports/{report_id}")
def download_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rep = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    consult = _load_consult(db, rep.consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    path = Path(rep.storage_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report file missing on disk.")
    return FileResponse(str(path), media_type="application/pdf", filename=rep.filename)
