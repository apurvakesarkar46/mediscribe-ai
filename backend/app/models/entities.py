"""SQLAlchemy ORM models for MediScribe AI (all 16 core tables + Chatbot tables)."""
from datetime import datetime, timezone
import enum
import uuid

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class RoleName(str, enum.Enum):
    ADMIN = "administrator"
    DOCTOR = "doctor"
    REVIEWER = "clinical_reviewer"


class ConsultationStatus(str, enum.Enum):
    CREATED = "created"
    RECORDING = "recording"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    TRANSCRIPTION_COMPLETED = "transcription_completed"
    DOCUMENTATION_GENERATED = "documentation_generated"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    FAILED = "failed"


class NoteStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class JobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_email_verified = Column(Boolean, default=False, nullable=False)
    verification_token = Column(String(255), nullable=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    role = relationship("Role", back_populates="users")
    doctor_profile = relationship("DoctorProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    consultations = relationship("Consultation", back_populates="doctor")
    audit_logs = relationship("AuditLog", back_populates="user")
    chat_conversations = relationship("ChatConversation", back_populates="user", cascade="all, delete-orphan")


class DoctorProfile(Base):
    __tablename__ = "doctor_profiles"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    specialization = Column(String(120), nullable=True, default="General Medicine")
    registration_number = Column(String(80), unique=True, nullable=True)
    department = Column(String(120), nullable=True, default="OPD")
    phone = Column(String(30), nullable=True)
    hospital_name = Column(String(160), nullable=True, default="MediScribe Demo Clinic")
    preferred_language = Column(String(16), nullable=False, default="en")
    bio = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user = relationship("User", back_populates="doctor_profile")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(String(36), primary_key=True, default=_uuid)
    patient_code = Column(String(32), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False, index=True)
    date_of_birth = Column(Date, nullable=True)
    age = Column(Integer, nullable=True)
    gender = Column(String(32), nullable=True)
    contact_phone = Column(String(32), nullable=True)
    contact_email = Column(String(255), nullable=True)
    address = Column(Text, nullable=True)
    medical_history = Column(Text, nullable=True)
    known_allergies = Column(Text, nullable=True)
    existing_medications = Column(Text, nullable=True)
    clinical_notes = Column(Text, nullable=True)
    is_archived = Column(Boolean, default=False, nullable=False, index=True)
    created_by_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    last_accessed_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    consultations = relationship("Consultation", back_populates="patient", cascade="all, delete-orphan")
    consent_records = relationship("ConsentRecord", back_populates="patient", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_patients_name_code", "full_name", "patient_code"),
    )


class Consultation(Base):
    __tablename__ = "consultations"

    id = Column(String(36), primary_key=True, default=_uuid)
    consultation_code = Column(String(32), unique=True, nullable=False, index=True)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    consultation_date = Column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)
    consultation_type = Column(String(64), nullable=False, default="OPD General")
    primary_language = Column(String(16), nullable=False, default="en", index=True)
    chief_complaint_summary = Column(String(255), nullable=True)
    recording_status = Column(String(40), nullable=False, default="none")
    status = Column(String(40), nullable=False, default=ConsultationStatus.CREATED.value, index=True)
    consent_obtained = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    patient = relationship("Patient", back_populates="consultations")
    doctor = relationship("User", back_populates="consultations")
    audio_recordings = relationship("AudioRecording", back_populates="consultation", cascade="all, delete-orphan")
    transcriptions = relationship("Transcription", back_populates="consultation", cascade="all, delete-orphan")
    extracted_entities = relationship("ExtractedClinicalEntity", back_populates="consultation", cascade="all, delete-orphan")
    clinical_notes = relationship("ClinicalNote", back_populates="consultation", cascade="all, delete-orphan")
    generated_reports = relationship("GeneratedReport", back_populates="consultation", cascade="all, delete-orphan")
    processing_jobs = relationship("ProcessingJob", back_populates="consultation", cascade="all, delete-orphan")
    consent_records = relationship("ConsentRecord", back_populates="consultation", cascade="all, delete-orphan")


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id = Column(String(36), primary_key=True, default=_uuid)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=True, index=True)
    recorded_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    consent_type = Column(String(64), nullable=False, default="audio_recording_and_ai_processing")
    consent_given = Column(Boolean, nullable=False, default=True)
    consent_method = Column(String(40), nullable=False, default="verbal_confirmed")
    notes = Column(Text, nullable=True)
    recorded_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    patient = relationship("Patient", back_populates="consent_records")
    consultation = relationship("Consultation", back_populates="consent_records")


class AudioRecording(Base):
    __tablename__ = "audio_recordings"

    id = Column(String(36), primary_key=True, default=_uuid)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), unique=True, nullable=False)
    storage_path = Column(String(512), nullable=False)
    content_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    duration_seconds = Column(Float, nullable=True)
    sample_rate = Column(Integer, nullable=True)
    source = Column(String(32), nullable=False, default="upload")  # upload | browser_recording
    validation_status = Column(String(40), nullable=False, default="validated")
    checksum_sha256 = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    consultation = relationship("Consultation", back_populates="audio_recordings")


class Transcription(Base):
    __tablename__ = "transcriptions"

    id = Column(String(36), primary_key=True, default=_uuid)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False, index=True)
    audio_recording_id = Column(String(36), ForeignKey("audio_recordings.id", ondelete="SET NULL"), nullable=True)
    version = Column(Integer, nullable=False, default=1)
    engine_name = Column(String(80), nullable=False, default="local-demo")
    detected_language = Column(String(16), nullable=False, default="en")
    requested_language = Column(String(16), nullable=True)
    language_confidence = Column(Float, nullable=True)
    original_text = Column(Text, nullable=False)
    edited_text = Column(Text, nullable=True)
    avg_confidence = Column(Float, nullable=True)
    has_low_confidence = Column(Boolean, default=False, nullable=False)
    audio_duration_seconds = Column(Float, nullable=True)
    status = Column(String(40), nullable=False, default="completed")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    consultation = relationship("Consultation", back_populates="transcriptions")
    segments = relationship("TranscriptSegment", back_populates="transcription", cascade="all, delete-orphan", order_by="TranscriptSegment.segment_index")


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"

    id = Column(String(36), primary_key=True, default=_uuid)
    transcription_id = Column(String(36), ForeignKey("transcriptions.id", ondelete="CASCADE"), nullable=False, index=True)
    segment_index = Column(Integer, nullable=False)
    speaker = Column(String(32), nullable=False, default="Unknown")  # Doctor | Patient | Unknown
    speaker_confirmed = Column(Boolean, default=False, nullable=False)
    start_time = Column(Float, nullable=False, default=0.0)
    end_time = Column(Float, nullable=False, default=0.0)
    text = Column(Text, nullable=False)
    confidence = Column(Float, nullable=True)
    is_uncertain = Column(Boolean, default=False, nullable=False)

    transcription = relationship("Transcription", back_populates="segments")

    __table_args__ = (
        UniqueConstraint("transcription_id", "segment_index", name="uq_transcript_segment_idx"),
    )


class ExtractedClinicalEntity(Base):
    __tablename__ = "extracted_clinical_entities"

    id = Column(String(36), primary_key=True, default=_uuid)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False, index=True)
    transcription_id = Column(String(36), ForeignKey("transcriptions.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(50), nullable=False, index=True)
    text = Column(String(255), nullable=False)
    normalized_text = Column(String(255), nullable=True)
    negation = Column(Boolean, default=False, nullable=False)
    temporality = Column(String(32), nullable=False, default="present")  # present | historical | future | unknown
    certainty = Column(String(32), nullable=False, default="confirmed")  # confirmed | possible | uncertain | denied
    associated_duration = Column(String(120), nullable=True)
    associated_dosage = Column(String(120), nullable=True)
    associated_frequency = Column(String(120), nullable=True)
    source_context = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True, default=0.8)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    consultation = relationship("Consultation", back_populates="extracted_entities")


class ClinicalNote(Base):
    __tablename__ = "clinical_notes"

    id = Column(String(36), primary_key=True, default=_uuid)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    status = Column(String(40), nullable=False, default=NoteStatus.DRAFT.value, index=True)
    llm_provider = Column(String(64), nullable=False, default="local-extractive")
    llm_model = Column(String(80), nullable=False, default="rule-grounded-v1")
    chief_complaint = Column(Text, nullable=True)
    history_of_present_illness = Column(Text, nullable=True)
    subjective = Column(Text, nullable=True)
    objective = Column(Text, nullable=True)
    assessment = Column(Text, nullable=True)
    plan = Column(Text, nullable=True)
    consultation_summary = Column(Text, nullable=True)
    medications_json = Column(JSON, nullable=True)
    allergies_text = Column(Text, nullable=True)
    relevant_history = Column(Text, nullable=True)
    follow_up = Column(Text, nullable=True)
    safety_flags_json = Column(JSON, nullable=True)
    source_transcript_snapshot = Column(Text, nullable=True)
    original_generated_json = Column(JSON, nullable=True)
    version = Column(Integer, nullable=False, default=1)
    approved_by_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    consultation = relationship("Consultation", back_populates="clinical_notes")
    versions = relationship("ClinicalNoteVersion", back_populates="clinical_note", cascade="all, delete-orphan", order_by="ClinicalNoteVersion.version_number")
    reviews = relationship("ReviewRecord", back_populates="clinical_note", cascade="all, delete-orphan", order_by="ReviewRecord.reviewed_at.desc()")


class ClinicalNoteVersion(Base):
    __tablename__ = "clinical_note_versions"

    id = Column(String(36), primary_key=True, default=_uuid)
    clinical_note_id = Column(String(36), ForeignKey("clinical_notes.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    edited_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    change_summary = Column(String(255), nullable=True)
    content_snapshot_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    clinical_note = relationship("ClinicalNote", back_populates="versions")


class ReviewRecord(Base):
    __tablename__ = "review_records"

    id = Column(String(36), primary_key=True, default=_uuid)
    clinical_note_id = Column(String(36), ForeignKey("clinical_notes.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    decision = Column(String(32), nullable=False)  # approved | rejected | commented
    comments = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    clinical_note = relationship("ClinicalNote", back_populates="reviews")


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(String(36), primary_key=True, default=_uuid)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False, index=True)
    clinical_note_id = Column(String(36), ForeignKey("clinical_notes.id", ondelete="SET NULL"), nullable=True)
    generated_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    storage_path = Column(String(512), nullable=False)
    approval_status_at_generation = Column(String(40), nullable=False, default="draft")
    file_size_bytes = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    consultation = relationship("Consultation", back_populates="generated_reports")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    user_role = Column(String(40), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False, index=True)
    resource_id = Column(String(64), nullable=True)
    details = Column(JSON, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="audit_logs")


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    id = Column(String(36), primary_key=True, default=_uuid)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=True, index=True)
    job_type = Column(String(50), nullable=False, index=True)  # transcription | nlp | soap | pdf
    status = Column(String(32), nullable=False, default=JobStatus.QUEUED.value, index=True)
    attempts = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=3)
    error_message = Column(Text, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    consultation = relationship("Consultation", back_populates="processing_jobs")


# --- Chatbot Module Tables ---

class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False, default="New Clinical Assistant Chat")
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user = relationship("User", back_populates="chat_conversations")
    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="ChatMessage.created_at")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=_uuid)
    conversation_id = Column(String(36), ForeignKey("chat_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    provider = Column(String(64), nullable=True)
    sources_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    conversation = relationship("ChatConversation", back_populates="messages")
