"""Analytics and Administration API endpoints backed by real database records."""
from collections import defaultdict
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user, record_audit, require_roles
from app.models import (
    AudioRecording,
    AuditLog,
    ClinicalNote,
    Consultation,
    ConsultationStatus,
    JobStatus,
    NoteStatus,
    Patient,
    ProcessingJob,
    Role,
    RoleName,
    Transcription,
    User,
)
from app.schemas.schemas import AdminUserUpdateRequest, DashboardAnalyticsOut

router = APIRouter(tags=["Analytics & Administration"])


def _scope_consultations(db: Session, user: User):
    q = db.query(Consultation)
    if user.role and user.role.name == RoleName.DOCTOR.value:
        q = q.filter(Consultation.doctor_id == user.id)
    return q


def _scope_patients(db: Session, user: User):
    q = db.query(Patient).filter(Patient.is_archived.is_(False))
    if user.role and user.role.name == RoleName.DOCTOR.value:
        q = q.filter(Patient.created_by_id == user.id)
    return q


@router.get("/analytics/dashboard", response_model=DashboardAnalyticsOut)
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patients = _scope_patients(db, current_user).all()
    consults = (
        _scope_consultations(db, current_user)
        .options(joinedload(Consultation.patient))
        .order_by(Consultation.consultation_date.desc())
        .all()
    )
    consult_ids = [c.id for c in consults]

    completed_consults = sum(1 for c in consults if c.status == ConsultationStatus.APPROVED.value)
    pending_reviews = sum(1 for c in consults if c.status == ConsultationStatus.PENDING_REVIEW.value)

    if consult_ids:
        draft_notes = db.query(func.count(ClinicalNote.id)).filter(
            ClinicalNote.consultation_id.in_(consult_ids),
            ClinicalNote.status == NoteStatus.DRAFT.value,
        ).scalar() or 0
        approved_notes = db.query(func.count(ClinicalNote.id)).filter(
            ClinicalNote.consultation_id.in_(consult_ids),
            ClinicalNote.status == NoteStatus.APPROVED.value,
        ).scalar() or 0
        avg_audio = db.query(func.avg(AudioRecording.duration_seconds)).filter(
            AudioRecording.consultation_id.in_(consult_ids),
            AudioRecording.duration_seconds.isnot(None),
        ).scalar() or 0.0
        if avg_audio == 0.0:
            avg_audio = db.query(func.avg(Transcription.audio_duration_seconds)).filter(
                Transcription.consultation_id.in_(consult_ids),
                Transcription.audio_duration_seconds.isnot(None),
            ).scalar() or 0.0
    else:
        draft_notes = 0
        approved_notes = 0
        avg_audio = 0.0

    failed_jobs = db.query(func.count(ProcessingJob.id)).filter(ProcessingJob.status == JobStatus.FAILED.value).scalar() or 0

    lang_labels = {"en": "English", "hi": "Hindi", "kn": "Kannada"}
    lang_counts: Dict[str, int] = defaultdict(int)
    status_counts: Dict[str, int] = defaultdict(int)
    monthly_counts: Dict[str, int] = defaultdict(int)

    for c in consults:
        lang_counts[c.primary_language] += 1
        status_counts[c.status] += 1
        month_key = c.consultation_date.strftime("%Y-%m")
        monthly_counts[month_key] += 1

    completion_rate = round((completed_consults / len(consults)) * 100.0, 1) if consults else 0.0

    recent_patients = sorted(patients, key=lambda p: p.last_accessed_at, reverse=True)[:5]

    return DashboardAnalyticsOut(
        total_patients=len(patients),
        total_consultations=len(consults),
        completed_consultations=completed_consults,
        pending_reviews=pending_reviews,
        draft_notes=draft_notes,
        approved_notes=approved_notes,
        failed_jobs=failed_jobs,
        avg_audio_duration_seconds=round(float(avg_audio), 1),
        completion_rate_percent=completion_rate,
        language_breakdown=[
            {"language": code, "label": lang_labels.get(code, code.upper()), "count": cnt}
            for code, cnt in sorted(lang_counts.items())
        ],
        status_breakdown=[
            {"status": st, "label": st.replace("_", " ").title(), "count": cnt}
            for st, cnt in sorted(status_counts.items())
        ],
        monthly_consultations=[
            {"month": m, "count": cnt}
            for m, cnt in sorted(monthly_counts.items())
        ],
        recent_patients=[
            {
                "id": p.id,
                "patient_code": p.patient_code,
                "full_name": p.full_name,
                "age": p.age,
                "gender": p.gender,
                "last_accessed_at": p.last_accessed_at.isoformat(),
            }
            for p in recent_patients
        ],
        recent_consultations=[
            {
                "id": c.id,
                "consultation_code": c.consultation_code,
                "patient_name": c.patient.full_name if c.patient else "Unknown",
                "primary_language": c.primary_language,
                "status": c.status,
                "consultation_date": c.consultation_date.isoformat(),
            }
            for c in consults[:6]
        ],
    )


@router.get("/analytics/languages")
def get_language_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = get_dashboard_analytics(current_user=current_user, db=db)
    return {"languages": data.language_breakdown}


@router.get("/analytics/consultations")
def get_consultation_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = get_dashboard_analytics(current_user=current_user, db=db)
    return {
        "monthly": data.monthly_consultations,
        "status_breakdown": data.status_breakdown,
        "completion_rate_percent": data.completion_rate_percent,
        "avg_audio_duration_seconds": data.avg_audio_duration_seconds,
    }


# ==================== ADMINISTRATION ====================

@router.get("/admin/users")
def admin_list_users(
    _admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    users = db.query(User).options(joinedload(User.role), joinedload(User.doctor_profile)).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.name if u.role else "",
            "is_active": u.is_active,
            "is_email_verified": u.is_email_verified,
            "department": u.doctor_profile.department if u.doctor_profile else None,
            "specialization": u.doctor_profile.specialization if u.doctor_profile else None,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.put("/admin/users/{user_id}")
def admin_update_user(
    user_id: str,
    payload: AdminUserUpdateRequest,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if payload.role is not None:
        role = db.query(Role).filter(Role.name == payload.role).first()
        if not role:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role name.")
        target.role_id = role.id
    if payload.is_active is not None:
        if target.id == admin.id and not payload.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own account.")
        target.is_active = payload.is_active
    record_audit(db, user=admin, action="admin.user_update", resource_type="user", resource_id=target.id, details=payload.model_dump(exclude_unset=True))
    db.commit()
    return {"message": "User updated successfully."}


@router.get("/admin/audit-logs")
def admin_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    _admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).options(joinedload(AuditLog.user)).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "user_name": l.user.full_name if l.user else "System",
            "user_role": l.user_role,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "details": l.details,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/admin/system-status")
def admin_system_status(
    _admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    failed = db.query(ProcessingJob).filter(ProcessingJob.status == JobStatus.FAILED.value).order_by(ProcessingJob.created_at.desc()).limit(20).all()
    total_jobs = db.query(func.count(ProcessingJob.id)).scalar() or 0
    completed_jobs = db.query(func.count(ProcessingJob.id)).filter(ProcessingJob.status == JobStatus.COMPLETED.value).scalar() or 0
    return {
        "status": "healthy",
        "app_env": settings.APP_ENV,
        "database_backend": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
        "asr_provider": settings.ASR_PROVIDER,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.LLM_MODEL,
        "chatbot_enabled": settings.CHATBOT_ENABLED,
        "max_audio_size_mb": settings.MAX_AUDIO_SIZE_MB,
        "counts": {
            "users": db.query(func.count(User.id)).scalar() or 0,
            "patients": db.query(func.count(Patient.id)).scalar() or 0,
            "consultations": db.query(func.count(Consultation.id)).scalar() or 0,
            "clinical_notes": db.query(func.count(ClinicalNote.id)).scalar() or 0,
            "total_jobs": total_jobs,
            "completed_jobs": completed_jobs,
            "failed_jobs": len(failed),
        },
        "failed_jobs": [
            {
                "id": j.id,
                "consultation_id": j.consultation_id,
                "job_type": j.job_type,
                "error_message": j.error_message,
                "created_at": j.created_at.isoformat(),
            }
            for j in failed
        ],
    }
