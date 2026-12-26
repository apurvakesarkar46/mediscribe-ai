"""Patient management endpoints with search, isolation, archiving, and history."""
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, record_audit
from app.models import Consultation, Patient, RoleName, User
from app.schemas.schemas import ConsultationOut, PatientCreate, PatientOut, PatientUpdate
from app.utils.ids import generate_patient_code

router = APIRouter(prefix="/patients", tags=["Patients"])


def _can_access_patient(user: User, patient: Patient) -> bool:
    role = user.role.name if user.role else ""
    if role in {RoleName.ADMIN.value, RoleName.REVIEWER.value}:
        return True
    return patient.created_by_id == user.id


def _patient_to_out(db: Session, patient: Patient) -> PatientOut:
    c_count = db.query(func.count(Consultation.id)).filter(Consultation.patient_id == patient.id).scalar() or 0
    data = PatientOut.model_validate(patient)
    data.consultation_count = c_count
    return data


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Prevent accidental exact duplicate active patient created by same doctor
    if payload.contact_phone:
        dup = (
            db.query(Patient)
            .filter(
                Patient.full_name.ilike(payload.full_name.strip()),
                Patient.contact_phone == payload.contact_phone.strip(),
                Patient.is_archived.is_(False),
                Patient.created_by_id == current_user.id,
            )
            .first()
        )
        if dup:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A patient with the same name and phone already exists ({dup.patient_code}).",
            )

    code = generate_patient_code()
    while db.query(Patient).filter(Patient.patient_code == code).first():
        code = generate_patient_code()

    patient = Patient(
        patient_code=code,
        full_name=payload.full_name.strip(),
        date_of_birth=payload.date_of_birth,
        age=payload.age,
        gender=payload.gender,
        contact_phone=payload.contact_phone.strip() if payload.contact_phone else None,
        contact_email=str(payload.contact_email) if payload.contact_email else None,
        address=payload.address,
        medical_history=payload.medical_history,
        known_allergies=payload.known_allergies,
        existing_medications=payload.existing_medications,
        clinical_notes=payload.clinical_notes,
        created_by_id=current_user.id,
    )
    db.add(patient)
    db.flush()
    record_audit(db, user=current_user, action="patient.create", resource_type="patient", resource_id=patient.id, request=request)
    db.commit()
    db.refresh(patient)
    return _patient_to_out(db, patient)


@router.get("", response_model=List[PatientOut])
def list_patients(
    search: Optional[str] = Query(None),
    include_archived: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Patient)
    role = current_user.role.name if current_user.role else ""
    if role == RoleName.DOCTOR.value:
        q = q.filter(Patient.created_by_id == current_user.id)
    if not include_archived:
        q = q.filter(Patient.is_archived.is_(False))
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Patient.full_name.ilike(term),
                Patient.patient_code.ilike(term),
                Patient.contact_phone.ilike(term),
            )
        )
    patients = q.order_by(Patient.updated_at.desc()).offset(skip).limit(limit).all()
    return [_patient_to_out(db, p) for p in patients]


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
    if not _can_access_patient(current_user, patient):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access to patient record.")
    patient.last_accessed_at = datetime.now(timezone.utc)
    db.commit()
    return _patient_to_out(db, patient)


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: str,
    payload: PatientUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
    if not _can_access_patient(current_user, patient):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized to modify patient record.")

    update_data = payload.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        setattr(patient, k, v)
    record_audit(db, user=current_user, action="patient.update", resource_type="patient", resource_id=patient.id, request=request)
    db.commit()
    db.refresh(patient)
    return _patient_to_out(db, patient)


@router.get("/{patient_id}/consultations", response_model=List[ConsultationOut])
def get_patient_consultations(
    patient_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
    if not _can_access_patient(current_user, patient):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access.")

    from app.api.consultations import serialize_consultation

    consults = (
        db.query(Consultation)
        .filter(Consultation.patient_id == patient.id)
        .order_by(Consultation.consultation_date.desc())
        .all()
    )
    return [serialize_consultation(c) for c in consults]
