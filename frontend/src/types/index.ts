export type RoleName = 'administrator' | 'doctor' | 'clinical_reviewer';

export interface DoctorProfile {
  specialization?: string | null;
  registration_number?: string | null;
  department?: string | null;
  phone?: string | null;
  hospital_name?: string | null;
  preferred_language: string;
  bio?: string | null;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: RoleName;
  is_active: boolean;
  is_email_verified: boolean;
  last_login_at?: string | null;
  created_at: string;
  doctor_profile?: DoctorProfile | null;
}

export interface Patient {
  id: string;
  patient_code: string;
  full_name: string;
  date_of_birth?: string | null;
  age?: number | null;
  gender?: string | null;
  contact_phone?: string | null;
  contact_email?: string | null;
  address?: string | null;
  medical_history?: string | null;
  known_allergies?: string | null;
  existing_medications?: string | null;
  clinical_notes?: string | null;
  is_archived: boolean;
  created_by_id: string;
  last_accessed_at: string;
  created_at: string;
  updated_at: string;
  consultation_count: number;
}

export interface AudioRecording {
  id: string;
  consultation_id: string;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  duration_seconds?: number | null;
  sample_rate?: number | null;
  source: string;
  validation_status: string;
  created_at: string;
}

export interface Consultation {
  id: string;
  consultation_code: string;
  patient_id: string;
  doctor_id: string;
  patient_name?: string | null;
  patient_code?: string | null;
  doctor_name?: string | null;
  consultation_date: string;
  consultation_type: string;
  primary_language: string;
  chief_complaint_summary?: string | null;
  recording_status: string;
  status: string;
  consent_obtained: boolean;
  has_transcript: boolean;
  has_entities: boolean;
  has_note: boolean;
  note_status?: string | null;
  has_report: boolean;
  created_at: string;
  updated_at: string;
  audio_recordings: AudioRecording[];
}

export interface TranscriptSegment {
  id?: string;
  segment_index: number;
  speaker: 'Doctor' | 'Patient' | 'Unknown' | string;
  speaker_confirmed: boolean;
  start_time: number;
  end_time: number;
  text: string;
  confidence?: number | null;
  is_uncertain: boolean;
}

export interface Transcription {
  id: string;
  consultation_id: string;
  audio_recording_id?: string | null;
  version: number;
  engine_name: string;
  detected_language: string;
  requested_language?: string | null;
  language_confidence?: number | null;
  original_text: string;
  edited_text?: string | null;
  avg_confidence?: number | null;
  has_low_confidence: boolean;
  audio_duration_seconds?: number | null;
  status: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  segments: TranscriptSegment[];
}

export interface ExtractedEntity {
  id: string;
  consultation_id: string;
  category: string;
  text: string;
  normalized_text?: string | null;
  negation: boolean;
  temporality: string;
  certainty: string;
  associated_duration?: string | null;
  associated_dosage?: string | null;
  associated_frequency?: string | null;
  source_context?: string | null;
  confidence?: number | null;
  created_at: string;
}

export interface MedicationItem {
  name?: string | null;
  dosage?: string | null;
  frequency?: string | null;
  duration?: string | null;
}

export interface ReviewRecord {
  id: string;
  clinical_note_id: string;
  reviewer_id: string;
  reviewer_name?: string | null;
  decision: string;
  comments?: string | null;
  reviewed_at: string;
}

export interface ClinicalNoteVersion {
  id: string;
  version_number: number;
  edited_by_id: string;
  change_summary?: string | null;
  content_snapshot_json: Record<string, any>;
  created_at: string;
}

export interface ClinicalNote {
  id: string;
  consultation_id: string;
  created_by_id: string;
  status: string;
  llm_provider: string;
  llm_model: string;
  chief_complaint?: string | null;
  history_of_present_illness?: string | null;
  subjective?: string | null;
  objective?: string | null;
  assessment?: string | null;
  plan?: string | null;
  consultation_summary?: string | null;
  medications_json?: MedicationItem[];
  allergies_text?: string | null;
  relevant_history?: string | null;
  follow_up?: string | null;
  safety_flags_json?: string[];
  source_transcript_snapshot?: string | null;
  original_generated_json?: Record<string, any> | null;
  version: number;
  approved_by_id?: string | null;
  approved_at?: string | null;
  created_at: string;
  updated_at: string;
  reviews: ReviewRecord[];
  versions: ClinicalNoteVersion[];
}

export interface GeneratedReport {
  id: string;
  consultation_id: string;
  clinical_note_id?: string | null;
  filename: string;
  approval_status_at_generation: string;
  file_size_bytes: number;
  created_at: string;
}

export interface DashboardAnalytics {
  total_patients: number;
  total_consultations: number;
  completed_consultations: number;
  pending_reviews: number;
  draft_notes: number;
  approved_notes: number;
  failed_jobs: number;
  avg_audio_duration_seconds: number;
  completion_rate_percent: number;
  language_breakdown: { language: string; label: string; count: number }[];
  status_breakdown: { status: string; label: string; count: number }[];
  monthly_consultations: { month: string; count: number }[];
  recent_patients: {
    id: string;
    patient_code: string;
    full_name: string;
    age?: number | null;
    gender?: string | null;
    last_accessed_at: string;
  }[];
  recent_consultations: {
    id: string;
    consultation_code: string;
    patient_name: string;
    primary_language: string;
    status: string;
    consultation_date: string;
  }[];
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  provider?: string | null;
  sources_json?: { type: string; label: string }[] | null;
  created_at: string;
}

export interface ChatConversation {
  id: string;
  title: string;
  patient_id?: string | null;
  consultation_id?: string | null;
  created_at: string;
  updated_at: string;
  message_count: number;
  messages?: ChatMessage[];
}
