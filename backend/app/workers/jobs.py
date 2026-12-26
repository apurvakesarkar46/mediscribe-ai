"""Background job tracking helper for audio, transcription, NLP, SOAP, and PDF tasks."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models import JobStatus, ProcessingJob


def create_job(
    db: Session,
    *,
    consultation_id: Optional[str],
    job_type: str,
    metadata_json: Optional[dict] = None,
) -> ProcessingJob:
    job = ProcessingJob(
        consultation_id=consultation_id,
        job_type=job_type,
        status=JobStatus.RUNNING.value,
        attempts=1,
        metadata_json=metadata_json or {},
        started_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.flush()
    return job


def complete_job(db: Session, job: ProcessingJob, metadata_update: Optional[dict] = None) -> None:
    job.status = JobStatus.COMPLETED.value
    job.completed_at = datetime.now(timezone.utc)
    if metadata_update:
        meta = dict(job.metadata_json or {})
        meta.update(metadata_update)
        job.metadata_json = meta
    db.flush()


def fail_job(db: Session, job: ProcessingJob, error_message: str) -> None:
    job.status = JobStatus.FAILED.value
    job.error_message = error_message[:1000]
    job.completed_at = datetime.now(timezone.utc)
    db.flush()
