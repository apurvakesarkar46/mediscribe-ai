"""Pydantic v2 request and response schemas for MediScribe AI."""
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------- Common ----------

class MessageResponse(BaseModel):
    message: str


# ---------- Auth & User ----------

class DoctorProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    specialization: Optional[str] = None
    registration_number: Optional[str] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    hospital_name: Optional[str] = None
    preferred_language: str = "en"
    bio: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_email_verified: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime
    doctor_profile: Optional[DoctorProfileOut] = None


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    specialization: Optional[str] = "General Medicine"
    registration_number: Optional[str] = None
    department: Optional[str] = "OPD"
    phone: Optional[str] = None
    hospital_name: Optional[str] = "MediScribe OPD Clinic"
    preferred_language: str = "en"

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one number.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    specialization: Optional[str] = None
    registration_number: Optional[str] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    hospital_name: Optional[str] = None
    preferred_language: Optional[str] = None
    bio: Optional[str] = None


class VerifyEmailRequest(BaseModel):
    token: str


class AdminUserUpdateRequest(BaseModel):
    role: Optional[str] = None
    is_active: Optional[bool] = None


# ---------- Patients ----------

class PatientCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    date_of_birth: Optional[date] = None
    age: Optional[int] = Field(None, ge=0, le=130)
    gender: Optional[str] = Field(None, max_length=32)
    contact_phone: Optional[str] = Field(None, max_length=32)
    contact_email: Optional[EmailStr] = None
    address: Optional[str] = None
    medical_history: Optional[str] = None
    known_allergies: Optional[str] = None
    existing_medications: Optional[str] = None
    clinical_notes: Optional[str] = None


class PatientUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    date_of_birth: Optional[date] = None
    age: Optional[int] = Field(None, ge=0, le=130)
    gender: Optional[str] = Field(None, max_length=32)
    contact_phone: Optional[str] = Field(None, max_length=32)
    contact_email: Optional[EmailStr] = None
    address: Optional[str] = None
    medical_history: Optional[str] = None
    known_allergies: Optional[str] = None
    existing_medications: Optional[str] = None
    clinical_notes: Optional[str] = None
    is_archived: Optional[bool] = None


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    patient_code: str
    full_name: str
    date_of_birth: Optional[date] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    address: Optional[str] = None
    medical_history: Optional[str] = None
    known_allergies: Optional[str] = None
    existing_medications: Optional[str] = None
    clinical_notes: Optional[str] = None
    is_archived: bool
    created_by_id: str
    last_accessed_at: datetime
    created_at: datetime
    updated_at: datetime
    consultation_count: int = 0


# ---------- Consultations ----------

class ConsultationCreate(BaseModel):
    patient_id: str
    consultation_type: str = "OPD General"
    primary_language: str = "en"
    chief_complaint_summary: Optional[str] = None
    consent_obtained: bool = False
    consent_method: str = "verbal_confirmed"
    consent_notes: Optional[str] = None

    @field_validator("primary_language")
    @classmethod
    def validate_lang(cls, v: str) -> str:
        allowed = {"en", "hi", "kn", "auto"}
        val = v.lower().strip()
        if val not in allowed:
            raise ValueError(f"Unsupported language '{v}'. Allowed: {sorted(allowed)}")
        return val


class ConsultationUpdate(BaseModel):
    consultation_type: Optional[str] = None
    primary_language: Optional[str] = None
    chief_complaint_summary: Optional[str] = None
    status: Optional[str] = None
    consent_obtained: Optional[bool] = None


class AudioRecordingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    consultation_id: str
    original_filename: str
    content_type: str
    file_size_bytes: int
    duration_seconds: Optional[float] = None
    sample_rate: Optional[int] = None
    source: str
    validation_status: str
    created_at: datetime


class ConsultationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    consultation_code: str
    patient_id: str
    doctor_id: str
    patient_name: Optional[str] = None
    patient_code: Optional[str] = None
    doctor_name: Optional[str] = None
    consultation_date: datetime
    consultation_type: str
    primary_language: str
    chief_complaint_summary: Optional[str] = None
    recording_status: str
    status: str
    consent_obtained: bool
    has_transcript: bool = False
    has_entities: bool = False
    has_note: bool = False
    note_status: Optional[str] = None
    has_report: bool = False
    created_at: datetime
    updated_at: datetime
    audio_recordings: List[AudioRecordingOut] = Field(default_factory=list)


# ---------- Transcription ----------

class TranscriptSegmentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: Optional[str] = None
    segment_index: int
    speaker: str = "Unknown"
    speaker_confirmed: bool = False
    start_time: float = 0.0
    end_time: float = 0.0
    text: str
    confidence: Optional[float] = None
    is_uncertain: bool = False


class TranscribeRequest(BaseModel):
    language: Optional[str] = None  # en | hi | kn | auto
    manual_transcript_text: Optional[str] = None


class TranscriptUpdateRequest(BaseModel):
    edited_text: str
    segments: Optional[List[TranscriptSegmentSchema]] = None


class TranscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    consultation_id: str
    audio_recording_id: Optional[str] = None
    version: int
    engine_name: str
    detected_language: str
    requested_language: Optional[str] = None
    language_confidence: Optional[float] = None
    original_text: str
    edited_text: Optional[str] = None
    avg_confidence: Optional[float] = None
    has_low_confidence: bool
    audio_duration_seconds: Optional[float] = None
    status: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    segments: List[TranscriptSegmentSchema] = Field(default_factory=list)


# ---------- NLP Entities ----------

class ExtractedEntityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    consultation_id: str
    transcription_id: Optional[str] = None
    category: str
    text: str
    normalized_text: Optional[str] = None
    negation: bool
    temporality: str
    certainty: str
    associated_duration: Optional[str] = None
    associated_dosage: Optional[str] = None
    associated_frequency: Optional[str] = None
    source_context: Optional[str] = None
    confidence: Optional[float] = None
    created_at: datetime


class ExtractEntitiesRequest(BaseModel):
    text: Optional[str] = None
    language: Optional[str] = None


# ---------- Clinical Notes / SOAP ----------

class SOAPStructuredOutput(BaseModel):
    """Strict Pydantic schema validating LLM-generated SOAP documentation."""
    chief_complaint: str = "Not explicitly stated in transcript."
    history_of_present_illness: str = "Not explicitly stated in transcript."
    subjective: str = "Not explicitly stated in transcript."
    objective: str = "No physical examination findings or vital signs explicitly documented in transcript."
    assessment: str = "No explicit clinical assessment stated by the doctor in transcript."
    plan: str = "No explicit treatment plan documented in transcript."
    consultation_summary: str = ""
    medications: List[Dict[str, Optional[str]]] = Field(default_factory=list)
    allergies_text: str = "Not stated in transcript."
    relevant_history: str = "Not stated in transcript."
    follow_up: str = "Not explicitly specified in transcript."
    safety_flags: List[str] = Field(default_factory=list)


class ReviewRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    clinical_note_id: str
    reviewer_id: str
    reviewer_name: Optional[str] = None
    decision: str
    comments: Optional[str] = None
    reviewed_at: datetime


class ClinicalNoteVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    version_number: int
    edited_by_id: str
    change_summary: Optional[str] = None
    content_snapshot_json: Dict[str, Any]
    created_at: datetime


class ClinicalNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    consultation_id: str
    created_by_id: str
    status: str
    llm_provider: str
    llm_model: str
    chief_complaint: Optional[str] = None
    history_of_present_illness: Optional[str] = None
    subjective: Optional[str] = None
    objective: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    consultation_summary: Optional[str] = None
    medications_json: Optional[List[Dict[str, Any]]] = None
    allergies_text: Optional[str] = None
    relevant_history: Optional[str] = None
    follow_up: Optional[str] = None
    safety_flags_json: Optional[List[str]] = None
    source_transcript_snapshot: Optional[str] = None
    original_generated_json: Optional[Dict[str, Any]] = None
    version: int
    approved_by_id: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    reviews: List[ReviewRecordOut] = Field(default_factory=list)
    versions: List[ClinicalNoteVersionOut] = Field(default_factory=list)


class ClinicalNoteUpdateRequest(BaseModel):
    chief_complaint: Optional[str] = None
    history_of_present_illness: Optional[str] = None
    subjective: Optional[str] = None
    objective: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None
    consultation_summary: Optional[str] = None
    medications_json: Optional[List[Dict[str, Any]]] = None
    allergies_text: Optional[str] = None
    relevant_history: Optional[str] = None
    follow_up: Optional[str] = None
    change_summary: Optional[str] = "Doctor edit"
    submit_for_review: bool = False


class ReviewDecisionRequest(BaseModel):
    comments: Optional[str] = None


# ---------- Reports ----------

class GeneratedReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    consultation_id: str
    clinical_note_id: Optional[str] = None
    filename: str
    approval_status_at_generation: str
    file_size_bytes: int
    created_at: datetime


# ---------- Analytics ----------

class DashboardAnalyticsOut(BaseModel):
    total_patients: int
    total_consultations: int
    completed_consultations: int
    pending_reviews: int
    draft_notes: int
    approved_notes: int
    failed_jobs: int
    avg_audio_duration_seconds: float
    completion_rate_percent: float
    language_breakdown: List[Dict[str, Any]]
    status_breakdown: List[Dict[str, Any]]
    monthly_consultations: List[Dict[str, Any]]
    recent_patients: List[Dict[str, Any]]
    recent_consultations: List[Dict[str, Any]]


# ---------- Chatbot ----------

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = None
    patient_id: Optional[str] = None
    consultation_id: Optional[str] = None


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    conversation_id: str
    role: str
    content: str
    provider: Optional[str] = None
    sources_json: Optional[List[Dict[str, Any]]] = None
    created_at: datetime


class ChatConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    patient_id: Optional[str] = None
    consultation_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ChatConversationDetailOut(ChatConversationOut):
    messages: List[ChatMessageOut] = Field(default_factory=list)


class ChatResponseOut(BaseModel):
    conversation_id: str
    conversation_title: str
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    disclaimer: str
