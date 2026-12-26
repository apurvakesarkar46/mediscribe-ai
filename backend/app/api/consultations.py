"""OPD Consultation management and secure audio upload/recording endpoints."""
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import get_current_user, record_audit
from app.models import (
    AudioRecording,
    ConsentRecord,
    Consultation,
    ConsultationStatus,
    Patient,
    RoleName,
    User,
)
from app.schemas.schemas import (
    AudioRecordingOut,
    ConsultationCreate,
    ConsultationOut,
    ConsultationUpdate,
)
from app.services.audio.audio_service import AudioValidationError, validate_and_save_audio
from app.utils.ids import generate_consultation_code

router = APIRouter(tags=["Consultations & Audio"])


def can_access_consultation(user: User, consult: Consultation) -> bool:
    role = user.role.name if user.role else ""
    if role in {RoleName.ADMIN.value, RoleName.REVIEWER.value}:
        return True
    return consult.doctor_id == user.id


def serialize_consultation(consult: Consultation) -> ConsultationOut:
    latest_note = sorted(consult.clinical_notes, key=lambda n: n.created_at, reverse=True)[0] if consult.clinical_notes else None
    return ConsultationOut(
        id=consult.id,
        consultation_code=consult.consultation_code,
        patient_id=consult.patient_id,
        doctor_id=consult.doctor_id,
        patient_name=consult.patient.full_name if consult.patient else None,
        patient_code=consult.patient.patient_code if consult.patient else None,
        doctor_name=consult.doctor.full_name if consult.doctor else None,
        consultation_date=consult.consultation_date,
        consultation_type=consult.consultation_type,
        primary_language=consult.primary_language,
        chief_complaint_summary=consult.chief_complaint_summary,
        recording_status=consult.recording_status,
        status=consult.status,
        consent_obtained=consult.consent_obtained,
        has_transcript=len(consult.transcriptions) > 0,
        has_entities=len(consult.extracted_entities) > 0,
        has_note=latest_note is not None,
        note_status=latest_note.status if latest_note else None,
        has_report=len(consult.generated_reports) > 0,
        created_at=consult.created_at,
        updated_at=consult.updated_at,
        audio_recordings=[AudioRecordingOut.model_validate(a) for a in consult.audio_recordings],
    )


def _load_consult(db: Session, consultation_id: str) -> Consultation:
    consult = (
        db.query(Consultation)
        .options(
            joinedload(Consultation.patient),
            joinedload(Consultation.doctor),
            joinedload(Consultation.audio_recordings),
            joinedload(Consultation.transcriptions),
            joinedload(Consultation.extracted_entities),
            joinedload(Consultation.clinical_notes),
            joinedload(Consultation.generated_reports),
        )
        .filter(Consultation.id == consultation_id)
        .first()
    )
    if not consult:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consultation not found.")
    return consult


@router.post("/consultations", response_model=ConsultationOut, status_code=status.HTTP_201_CREATED)
def create_consultation(
    payload: ConsultationCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    role = current_user.role.name if current_user.role else ""
    if role == RoleName.DOCTOR.value and patient.created_by_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access to this patient.")

    code = generate_consultation_code()
    while db.query(Consultation).filter(Consultation.consultation_code == code).first():
        code = generate_consultation_code()

    consult = Consultation(
        consultation_code=code,
        patient_id=patient.id,
        doctor_id=current_user.id,
        consultation_date=datetime.now(timezone.utc),
        consultation_type=payload.consultation_type,
        primary_language=payload.primary_language,
        chief_complaint_summary=payload.chief_complaint_summary,
        recording_status="none",
        status=ConsultationStatus.CREATED.value,
        consent_obtained=payload.consent_obtained,
    )
    db.add(consult)
    db.flush()

    if payload.consent_obtained:
        db.add(
            ConsentRecord(
                patient_id=patient.id,
                consultation_id=consult.id,
                recorded_by_id=current_user.id,
                consent_given=True,
                consent_method=payload.consent_method,
                notes=payload.consent_notes,
            )
        )

    record_audit(db, user=current_user, action="consultation.create", resource_type="consultation", resource_id=consult.id, request=request)
    db.commit()
    return serialize_consultation(_load_consult(db, consult.id))


@router.get("/consultations", response_model=List[ConsultationOut])
def list_consultations(
    status_filter: Optional[str] = Query(None, alias="status"),
    language: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Consultation).options(
        joinedload(Consultation.patient),
        joinedload(Consultation.doctor),
        joinedload(Consultation.audio_recordings),
        joinedload(Consultation.transcriptions),
        joinedload(Consultation.extracted_entities),
        joinedload(Consultation.clinical_notes),
        joinedload(Consultation.generated_reports),
    )
    role = current_user.role.name if current_user.role else ""
    if role == RoleName.DOCTOR.value:
        q = q.filter(Consultation.doctor_id == current_user.id)
    if status_filter:
        q = q.filter(Consultation.status == status_filter)
    if language:
        q = q.filter(Consultation.primary_language == language)
    consults = q.order_by(Consultation.consultation_date.desc()).offset(skip).limit(limit).all()
    if search and search.strip():
        term = search.strip().lower()
        consults = [
            c for c in consults
            if term in c.consultation_code.lower()
            or (c.patient and term in c.patient.full_name.lower())
            or (c.patient and term in c.patient.patient_code.lower())
            or (c.chief_complaint_summary and term in c.chief_complaint_summary.lower())
        ]
    return [serialize_consultation(c) for c in consults]


@router.get("/consultations/{consultation_id}", response_model=ConsultationOut)
def get_consultation(
    consultation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    return serialize_consultation(consult)


@router.put("/consultations/{consultation_id}", response_model=ConsultationOut)
def update_consultation(
    consultation_id: str,
    payload: ConsultationUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(consult, k, v)
    record_audit(db, user=current_user, action="consultation.update", resource_type="consultation", resource_id=consult.id, request=request)
    db.commit()
    return serialize_consultation(_load_consult(db, consult.id))


async def _handle_audio_save(
    consultation_id: str,
    file: UploadFile,
    source: str,
    request: Request,
    current_user: User,
    db: Session,
) -> AudioRecordingOut:
    consult = _load_consult(db, consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    raw = await file.read()
    try:
        saved = validate_and_save_audio(
            filename=file.filename or "recording.webm",
            content_type=file.content_type or "application/octet-stream",
            raw_bytes=raw,
        )
    except AudioValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    rec = AudioRecording(
        consultation_id=consult.id,
        uploaded_by_id=current_user.id,
        original_filename=file.filename or "recording.webm",
        stored_filename=saved.stored_filename,
        storage_path=saved.storage_path,
        content_type=file.content_type or "application/octet-stream",
        file_size_bytes=saved.file_size_bytes,
        duration_seconds=saved.duration_seconds,
        sample_rate=saved.sample_rate,
        source=source,
        validation_status="validated",
        checksum_sha256=saved.checksum_sha256,
    )
    db.add(rec)
    consult.recording_status = "uploaded"
    consult.status = ConsultationStatus.UPLOADED.value
    record_audit(db, user=current_user, action="audio.upload", resource_type="consultation", resource_id=consult.id, details={"source": source, "size": saved.file_size_bytes}, request=request)
    db.commit()
    db.refresh(rec)
    return AudioRecordingOut.model_validate(rec)


@router.post("/consultations/{consultation_id}/audio", response_model=AudioRecordingOut, status_code=status.HTTP_201_CREATED)
async def upload_audio(
    consultation_id: str,
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await _handle_audio_save(consultation_id, file, "upload", request, current_user, db)


@router.post("/consultations/{consultation_id}/recordings", response_model=AudioRecordingOut, status_code=status.HTTP_201_CREATED)
async def upload_recording(
    consultation_id: str,
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await _handle_audio_save(consultation_id, file, "browser_recording", request, current_user, db)


@router.get("/audio/{audio_id}/status", response_model=AudioRecordingOut)
def get_audio_status(
    audio_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(AudioRecording).filter(AudioRecording.id == audio_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio recording not found.")
    consult = _load_consult(db, rec.consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    return AudioRecordingOut.model_validate(rec)


@router.get("/audio/{audio_id}/stream")
def stream_audio(
    audio_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(AudioRecording).filter(AudioRecording.id == audio_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio recording not found.")
    consult = _load_consult(db, rec.consultation_id)
    if not can_access_consultation(current_user, consult):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")
    path = Path(rec.storage_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored audio file is missing.")
    return FileResponse(str(path), media_type=rec.content_type, filename=rec.original_filename)
