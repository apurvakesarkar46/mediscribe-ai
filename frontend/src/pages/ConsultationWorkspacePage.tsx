import React, { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  FileText,
  Loader2,
  Mic,
  Pause,
  Play,
  Printer,
  Save,
  Sparkles,
  Square,
  Upload,
  XCircle,
} from 'lucide-react';
import { api, getApiError } from '../services/api';
import {
  ClinicalNote,
  Consultation,
  ExtractedEntity,
  GeneratedReport,
  Transcription,
} from '../types';
import { useToast } from '../context/ToastContext';
import { LanguageBadge, StatusBadge } from '../components/StatusBadge';

type TabKey = 'audio' | 'transcript' | 'nlp' | 'soap' | 'reports';

export const ConsultationWorkspacePage: React.FC = () => {
  const { id } = useParams();
  const { showToast } = useToast();
  const [tab, setTab] = useState<TabKey>('audio');
  const [consult, setConsult] = useState<Consultation | null>(null);
  const [transcript, setTranscript] = useState<Transcription | null>(null);
  const [entities, setEntities] = useState<ExtractedEntity[]>([]);
  const [notes, setNotes] = useState<ClinicalNote[]>([]);
  const [reports, setReports] = useState<GeneratedReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');

  // Audio recorder state
  const [recState, setRecState] = useState<'idle' | 'recording' | 'paused'>('idle');
  const [recSeconds, setRecSeconds] = useState(0);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [recordedUrl, setRecordedUrl] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const mediaRecRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);

  // Manual transcript / editing state
  const [manualText, setManualText] = useState('');
  const [editTranscript, setEditTranscript] = useState('');
  const [langChoice, setLangChoice] = useState('auto');

  // SOAP editing & review state
  const activeNote = notes[0] || null;
  const [noteForm, setNoteForm] = useState<Partial<ClinicalNote>>({});
  const [showCompare, setShowCompare] = useState(false);
  const [reviewComment, setReviewComment] = useState('');

  const loadAll = async () => {
    if (!id) return;
    setLoading(true);
    try {
      const cRes = await api.get<Consultation>(`/consultations/${id}`);
      setConsult(cRes.data);
      setLangChoice(cRes.data.primary_language || 'auto');

      await Promise.allSettled([
        api.get<Transcription>(`/consultations/${id}/transcript`).then((r) => {
          setTranscript(r.data);
          setEditTranscript(r.data.edited_text || r.data.original_text);
        }),
        api.get<ExtractedEntity[]>(`/consultations/${id}/entities`).then((r) => setEntities(r.data)),
        api.get<ClinicalNote[]>(`/consultations/${id}/notes`).then((r) => {
          setNotes(r.data);
          if (r.data[0]) setNoteForm(r.data[0]);
        }),
        api.get<GeneratedReport[]>(`/consultations/${id}/reports`).then((r) => setReports(r.data)),
      ]);
    } catch (err) {
      showToast(getApiError(err, 'Unable to load consultation.'), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
      if (recordedUrl) URL.revokeObjectURL(recordedUrl);
    };
  }, [id]);

  // --- Audio Recording ---
  const startTimer = () => {
    if (timerRef.current) window.clearInterval(timerRef.current);
    timerRef.current = window.setInterval(() => setRecSeconds((s) => s + 1), 1000);
  };
  const stopTimer = () => {
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      chunksRef.current = [];
      mr.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      mr.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
        setRecordedBlob(blob);
        if (recordedUrl) URL.revokeObjectURL(recordedUrl);
        setRecordedUrl(URL.createObjectURL(blob));
        stream.getTracks().forEach((t) => t.stop());
      };
      mr.start();
      mediaRecRef.current = mr;
      setRecSeconds(0);
      setRecState('recording');
      startTimer();
    } catch {
      showToast('Microphone access unavailable. You can upload an audio file or enter transcript text directly.', 'error');
    }
  };

  const pauseRecording = () => {
    mediaRecRef.current?.pause();
    setRecState('paused');
    stopTimer();
  };

  const resumeRecording = () => {
    mediaRecRef.current?.resume();
    setRecState('recording');
    startTimer();
  };

  const stopRecording = () => {
    mediaRecRef.current?.stop();
    setRecState('idle');
    stopTimer();
  };

  const uploadBlob = async (fileOrBlob: File | Blob, endpoint: 'audio' | 'recordings', filename: string) => {
    if (!id) return;
    setBusy('upload');
    setUploadProgress(0);
    const fd = new FormData();
    fd.append('file', fileOrBlob, filename);
    try {
      await api.post(`/consultations/${id}/${endpoint}`, fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (ev) => {
          if (ev.total) setUploadProgress(Math.round((ev.loaded / ev.total) * 100));
        },
      });
      showToast('Audio uploaded and validated successfully.', 'success');
      setRecordedBlob(null);
      await loadAll();
    } catch (err) {
      showToast(getApiError(err, 'Audio upload failed.'), 'error');
    } finally {
      setBusy('');
      setUploadProgress(0);
    }
  };

  // --- Pipeline Actions ---
  const handleTranscribe = async (useManual = false) => {
    if (!id) return;
    setBusy('transcribe');
    try {
      const res = await api.post<Transcription>(`/consultations/${id}/transcribe`, {
        language: langChoice,
        manual_transcript_text: useManual ? manualText : undefined,
      });
      setTranscript(res.data);
      setEditTranscript(res.data.edited_text || res.data.original_text);
      showToast(`Transcription complete (${res.data.detected_language.toUpperCase()}).`, 'success');
      await loadAll();
      setTab('transcript');
    } catch (err) {
      showToast(getApiError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleSaveTranscript = async () => {
    if (!id || !transcript) return;
    setBusy('save-tr');
    try {
      const res = await api.put<Transcription>(`/consultations/${id}/transcript`, {
        edited_text: editTranscript,
        segments: transcript.segments,
      });
      setTranscript(res.data);
      showToast('Transcript corrections saved.', 'success');
    } catch (err) {
      showToast(getApiError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleSpeakerChange = (idx: number, speaker: string) => {
    if (!transcript) return;
    const updated = transcript.segments.map((s) =>
      s.segment_index === idx ? { ...s, speaker, speaker_confirmed: true } : s
    );
    setTranscript({ ...transcript, segments: updated });
  };

  const handleExtractEntities = async () => {
    if (!id) return;
    setBusy('nlp');
    try {
      const res = await api.post<ExtractedEntity[]>(`/consultations/${id}/extract-entities`, {
        language: langChoice === 'auto' ? undefined : langChoice,
      });
      setEntities(res.data);
      showToast(`Extracted ${res.data.length} clinical entities.`, 'success');
      setTab('nlp');
      await loadAll();
    } catch (err) {
      showToast(getApiError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleGenerateSoap = async () => {
    if (!id) return;
    setBusy('soap');
    try {
      const res = await api.post<ClinicalNote>(`/consultations/${id}/generate-notes`);
      setNotes((prev) => [res.data, ...prev]);
      setNoteForm(res.data);
      showToast('SOAP documentation draft generated.', 'success');
      setTab('soap');
      await loadAll();
    } catch (err) {
      showToast(getApiError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleSaveNote = async (submitForReview = false) => {
    if (!activeNote) return;
    setBusy('save-note');
    try {
      const res = await api.put<ClinicalNote>(`/notes/${activeNote.id}`, {
        chief_complaint: noteForm.chief_complaint,
        history_of_present_illness: noteForm.history_of_present_illness,
        subjective: noteForm.subjective,
        objective: noteForm.objective,
        assessment: noteForm.assessment,
        plan: noteForm.plan,
        allergies_text: noteForm.allergies_text,
        relevant_history: noteForm.relevant_history,
        follow_up: noteForm.follow_up,
        submit_for_review: submitForReview,
        change_summary: submitForReview ? 'Submitted for clinical review' : 'Doctor edit',
      });
      setNotes((prev) => [res.data, ...prev.slice(1)]);
      setNoteForm(res.data);
      showToast(submitForReview ? 'Note submitted for review.' : 'Draft saved with version history.', 'success');
      await loadAll();
    } catch (err) {
      showToast(getApiError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleDecision = async (decision: 'approve' | 'reject') => {
    if (!activeNote) return;
    setBusy(decision);
    try {
      const res = await api.post<ClinicalNote>(`/notes/${activeNote.id}/${decision}`, {
        comments: reviewComment || undefined,
      });
      setNotes((prev) => [res.data, ...prev.slice(1)]);
      setNoteForm(res.data);
      setReviewComment('');
      showToast(`Documentation ${decision === 'approve' ? 'approved' : 'rejected'}.`, decision === 'approve' ? 'success' : 'info');
      await loadAll();
    } catch (err) {
      showToast(getApiError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleGeneratePdf = async () => {
    if (!id) return;
    setBusy('pdf');
    try {
      await api.post<GeneratedReport>(`/consultations/${id}/generate-pdf`);
      showToast('OPD PDF report generated.', 'success');
      setTab('reports');
      await loadAll();
    } catch (err) {
      showToast(getApiError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleDownloadReport = async (rep: GeneratedReport) => {
    try {
      const res = await api.get(`/reports/${rep.id}`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = rep.filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showToast(getApiError(err, 'Failed to download PDF.'), 'error');
    }
  };

  if (loading) return <div className="p-8 text-sm text-slate-500">Loading consultation workspace…</div>;
  if (!consult) return <div className="ms-card p-6 text-rose-700">Consultation not found.</div>;

  const tabs: { key: TabKey; label: string; done: boolean }[] = [
    { key: 'audio', label: '1. Audio / Input', done: consult.audio_recordings.length > 0 || consult.has_transcript },
    { key: 'transcript', label: '2. Transcription', done: consult.has_transcript },
    { key: 'nlp', label: '3. NLP Entities', done: entities.length > 0 },
    { key: 'soap', label: '4. SOAP & Review', done: !!activeNote },
    { key: 'reports', label: '5. PDF Reports', done: reports.length > 0 },
  ];

  const formatTimer = (secs: number) => `${String(Math.floor(secs / 60)).padStart(2, '0')}:${String(secs % 60).padStart(2, '0')}`;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link to="/consultations" className="ms-btn-secondary !p-2">
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold text-slate-900">{consult.patient_name}</h1>
              <span className="font-mono text-xs bg-slate-100 px-2 py-0.5 rounded text-slate-600">{consult.consultation_code}</span>
              <LanguageBadge code={consult.primary_language} />
              <StatusBadge status={consult.status} />
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              {consult.consultation_type} · {new Date(consult.consultation_date).toLocaleString()} · Consent:{' '}
              {consult.consent_obtained ? 'Confirmed' : 'Pending'}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={handleExtractEntities} disabled={!!busy || !transcript} className="ms-btn-secondary !py-2 text-xs">
            {busy === 'nlp' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5 text-medical-600" />}
            Extract Entities
          </button>
          <button onClick={handleGenerateSoap} disabled={!!busy || !transcript} className="ms-btn-secondary !py-2 text-xs">
            {busy === 'soap' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileText className="h-3.5 w-3.5 text-medical-600" />}
            Generate SOAP
          </button>
          <button onClick={handleGeneratePdf} disabled={!!busy || !activeNote} className="ms-btn-primary !py-2 text-xs">
            {busy === 'pdf' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
            Export PDF
          </button>
        </div>
      </div>

      {/* Stepper Tabs */}
      <div className="flex gap-2 overflow-x-auto pb-1">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium whitespace-nowrap border transition ${
              tab === t.key
                ? 'bg-medical-600 text-white border-medical-600 shadow-sm'
                : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {t.done && <CheckCircle2 className={`h-4 w-4 ${tab === t.key ? 'text-blue-200' : 'text-emerald-600'}`} />}
            {t.label}
          </button>
        ))}
      </div>

      {/* TAB 1: AUDIO & INPUT */}
      {tab === 'audio' && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="ms-card p-6 space-y-5">
            <h2 className="text-base font-semibold text-slate-900">Record Consultation Audio</h2>
            <div className="rounded-2xl bg-medical-50/70 border border-medical-100 p-6 text-center space-y-4">
              <div className="font-mono text-4xl font-bold text-medical-900 tabular-nums">{formatTimer(recSeconds)}</div>
              <p className="text-xs text-slate-600 capitalize">Status: {recState}</p>
              <div className="flex justify-center gap-2.5">
                {recState === 'idle' && (
                  <button onClick={startRecording} className="ms-btn-primary">
                    <Mic className="h-4 w-4" /> Start Recording
                  </button>
                )}
                {recState === 'recording' && (
                  <>
                    <button onClick={pauseRecording} className="ms-btn-secondary"><Pause className="h-4 w-4" /> Pause</button>
                    <button onClick={stopRecording} className="ms-btn-danger"><Square className="h-4 w-4" /> Stop</button>
                  </>
                )}
                {recState === 'paused' && (
                  <>
                    <button onClick={resumeRecording} className="ms-btn-primary"><Play className="h-4 w-4" /> Resume</button>
                    <button onClick={stopRecording} className="ms-btn-danger"><Square className="h-4 w-4" /> Stop</button>
                  </>
                )}
              </div>
              {recordedUrl && (
                <div className="pt-3 space-y-3">
                  <audio controls src={recordedUrl} className="w-full" />
                  <button
                    disabled={busy === 'upload'}
                    onClick={() => recordedBlob && uploadBlob(recordedBlob, 'recordings', `opd_${Date.now()}.webm`)}
                    className="ms-btn-primary w-full"
                  >
                    <Upload className="h-4 w-4" /> Save Recording to Consultation
                  </button>
                </div>
              )}
            </div>

            <div className="border-t border-slate-100 pt-5 space-y-3">
              <h3 className="text-sm font-semibold text-slate-900">Or Upload Existing Audio File</h3>
              <p className="text-xs text-slate-500">Supported: WAV, MP3, M4A, WebM, OGG (validated server-side)</p>
              <input
                type="file"
                accept=".wav,.mp3,.m4a,.webm,.ogg,audio/*"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) uploadBlob(f, 'audio', f.name);
                }}
                className="block w-full text-sm text-slate-600 file:mr-4 file:rounded-xl file:border-0 file:bg-medical-50 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-medical-700 hover:file:bg-medical-100"
              />
              {uploadProgress > 0 && (
                <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                  <div className="bg-medical-600 h-2 transition-all" style={{ width: `${uploadProgress}%` }} />
                </div>
              )}
            </div>
          </div>

          <div className="ms-card p-6 space-y-5">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Run Speech Recognition</h2>
              <p className="text-xs text-slate-500 mt-1">Uploaded recordings: {consult.audio_recordings.length}</p>
            </div>
            {consult.audio_recordings.length > 0 && (
              <div className="space-y-2">
                {consult.audio_recordings.map((a) => (
                  <div key={a.id} className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs flex justify-between items-center">
                    <span className="font-medium text-slate-800 truncate">{a.original_filename}</span>
                    <span className="text-slate-500 ml-2 shrink-0">
                      {(a.file_size_bytes / 1024).toFixed(1)} KB {a.duration_seconds ? `· ${a.duration_seconds}s` : ''}
                    </span>
                  </div>
                ))}
              </div>
            )}
            <div className="flex gap-3 items-end">
              <div className="flex-1">
                <label className="ms-label">Transcription Language</label>
                <select className="ms-input" value={langChoice} onChange={(e) => setLangChoice(e.target.value)}>
                  <option value="auto">Auto-detect</option>
                  <option value="en">English</option>
                  <option value="hi">Hindi (हिन्दी)</option>
                  <option value="kn">Kannada (ಕನ್ನಡ)</option>
                </select>
              </div>
              <button
                onClick={() => handleTranscribe(false)}
                disabled={busy === 'transcribe' || consult.audio_recordings.length === 0}
                className="ms-btn-primary"
              >
                {busy === 'transcribe' && <Loader2 className="h-4 w-4 animate-spin" />}
                Transcribe Audio
              </button>
            </div>

            <div className="border-t border-slate-100 pt-5 space-y-3">
              <label className="ms-label">Direct Consultation Transcript Input (EN / HI / KN)</label>
              <textarea
                rows={5}
                className="ms-input text-xs leading-relaxed"
                value={manualText}
                onChange={(e) => setManualText(e.target.value)}
                placeholder={'Doctor: What symptoms are you experiencing?\nPatient: I have had fever for 3 days and headache since yesterday. No history of diabetes.\nDoctor: BP is 120/80 mmHg. Paracetamol 500 mg twice daily for 3 days.'}
              />
              <button
                onClick={() => handleTranscribe(true)}
                disabled={busy === 'transcribe' || !manualText.trim()}
                className="ms-btn-secondary w-full"
              >
                Use Text Transcript &amp; Segment Speakers
              </button>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: TRANSCRIPTION */}
      {tab === 'transcript' && (
        <div className="space-y-6">
          {!transcript ? (
            <div className="ms-card p-10 text-center text-sm text-slate-500">
              No transcript yet. Go to <strong>Audio / Input</strong> to transcribe or enter consultation text.
            </div>
          ) : (
            <>
              {transcript.has_low_confidence && (
                <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
                  <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
                  <div>
                    <strong>Review required:</strong> Low-confidence or fallback ASR segments detected (`{transcript.engine_name}`). Verify all medical terms, dosages, and negations against the original audio.
                  </div>
                </div>
              )}

              <div className="grid lg:grid-cols-2 gap-6">
                <div className="ms-card p-6 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-semibold text-slate-900">Editable Transcript</h2>
                    <LanguageBadge code={transcript.detected_language} />
                  </div>
                  <p className="text-xs text-slate-500">Engine: {transcript.engine_name} · Version {transcript.version} · Avg confidence: {transcript.avg_confidence ?? 'N/A'}</p>
                  <textarea rows={10} className="ms-input text-sm leading-relaxed" value={editTranscript} onChange={(e) => setEditTranscript(e.target.value)} />
                  <div className="flex flex-wrap gap-2">
                    <button onClick={handleSaveTranscript} disabled={busy === 'save-tr'} className="ms-btn-secondary">
                      <Save className="h-4 w-4" /> Save Corrections
                    </button>
                    <button onClick={handleExtractEntities} disabled={busy === 'nlp'} className="ms-btn-primary">
                      <Sparkles className="h-4 w-4" /> Run Medical NLP
                    </button>
                  </div>
                </div>

                <div className="ms-card p-6 space-y-4">
                  <h2 className="text-base font-semibold text-slate-900">Speaker Segmentation</h2>
                  <p className="text-xs text-slate-500">Unconfirmed labels are heuristic. Click to confirm or change Doctor / Patient.</p>
                  <div className="space-y-3 max-h-[380px] overflow-y-auto pr-1">
                    {transcript.segments.map((s) => (
                      <div key={s.segment_index} className={`rounded-xl border p-3 ${s.is_uncertain ? 'border-amber-200 bg-amber-50/40' : 'border-slate-200 bg-slate-50/60'}`}>
                        <div className="flex items-center justify-between gap-2 mb-1.5">
                          <div className="flex items-center gap-2">
                            <select
                              value={s.speaker}
                              onChange={(e) => handleSpeakerChange(s.segment_index, e.target.value)}
                              className="rounded-lg border border-slate-200 bg-white px-2 py-0.5 text-xs font-semibold text-medical-700"
                            >
                              <option value="Doctor">Doctor</option>
                              <option value="Patient">Patient</option>
                              <option value="Unknown">Unknown</option>
                            </select>
                            <span className="text-[11px] text-slate-400">
                              {s.speaker_confirmed ? 'Confirmed' : 'Unconfirmed'}
                            </span>
                          </div>
                          <span className="font-mono text-[11px] text-slate-400">{s.start_time}s – {s.end_time}s</span>
                        </div>
                        <p className="text-sm text-slate-800">{s.text}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {/* TAB 3: NLP ENTITIES */}
      {tab === 'nlp' && (
        <div className="ms-card p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Extracted Medical Entities ({entities.length})</h2>
              <p className="text-xs text-slate-500 mt-0.5">Negation, temporality, uncertainty, duration, dosage, and frequency preserved</p>
            </div>
            <div className="flex gap-2">
              <button onClick={handleExtractEntities} disabled={!!busy || !transcript} className="ms-btn-secondary !py-2 text-xs">Re-run NLP</button>
              <button onClick={handleGenerateSoap} disabled={!!busy || !transcript} className="ms-btn-primary !py-2 text-xs">Generate SOAP Note</button>
            </div>
          </div>

          {entities.length === 0 ? (
            <div className="py-12 text-center text-sm text-slate-400">No entities extracted yet. Click Re-run NLP above.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Normalized Term</th>
                    <th className="px-4 py-3">Status / Context</th>
                    <th className="px-4 py-3">Details</th>
                    <th className="px-4 py-3">Source Snippet</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {entities.map((e) => (
                    <tr key={e.id} className="hover:bg-slate-50/60">
                      <td className="px-4 py-3">
                        <span className="rounded-md bg-medical-50 px-2 py-0.5 text-xs font-semibold text-medical-700 capitalize">
                          {e.category.replace('_', ' ')}
                        </span>
                      </td>
                      <td className="px-4 py-3 font-semibold text-slate-900">{e.normalized_text || e.text}</td>
                      <td className="px-4 py-3 space-x-1">
                        {e.negation && <span className="rounded-full bg-rose-50 border border-rose-200 px-2 py-0.5 text-[11px] font-semibold text-rose-700">Negated / Denied</span>}
                        {!e.negation && e.certainty === 'possible' && <span className="rounded-full bg-amber-50 border border-amber-200 px-2 py-0.5 text-[11px] font-semibold text-amber-700">Uncertain</span>}
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600 capitalize">{e.temporality}</span>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        {[e.associated_dosage, e.associated_frequency, e.associated_duration].filter(Boolean).join(' · ') || '—'}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500 max-w-xs truncate">{e.source_context}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: SOAP EDITOR & REVIEW */}
      {tab === 'soap' && (
        <div className="space-y-6">
          {!activeNote ? (
            <div className="ms-card p-10 text-center space-y-3">
              <p className="text-sm text-slate-500">No SOAP note generated yet for this consultation.</p>
              <button onClick={handleGenerateSoap} disabled={!!busy || !transcript} className="ms-btn-primary">
                Generate Grounded SOAP Draft
              </button>
            </div>
          ) : (
            <>
              <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
                <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
                <div>
                  <strong>Clinical Verification Notice:</strong> AI-generated draft (`{activeNote.llm_provider}` / `{activeNote.llm_model}`, v{activeNote.version}). Verify all sections against the transcript before approving.
                </div>
              </div>

              <div className="ms-card p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <h2 className="text-lg font-bold text-slate-900">SOAP Clinical Note</h2>
                    <StatusBadge status={activeNote.status} />
                  </div>
                  <button onClick={() => setShowCompare((v) => !v)} className="ms-btn-secondary !py-1.5 text-xs">
                    {showCompare ? 'Hide Original AI Draft' : 'Compare vs AI Draft'}
                  </button>
                </div>

                {showCompare && activeNote.original_generated_json && (
                  <div className="rounded-xl border border-medical-200 bg-medical-50/60 p-4 text-xs space-y-1.5">
                    <div className="font-semibold text-medical-900">Original AI-Generated Snapshot (Read-only)</div>
                    <p><strong>S:</strong> {activeNote.original_generated_json.subjective}</p>
                    <p><strong>O:</strong> {activeNote.original_generated_json.objective}</p>
                    <p><strong>A:</strong> {activeNote.original_generated_json.assessment}</p>
                    <p><strong>P:</strong> {activeNote.original_generated_json.plan}</p>
                  </div>
                )}

                <div className="grid sm:grid-cols-2 gap-4">
                  <div className="sm:col-span-2">
                    <label className="ms-label">Chief Complaint</label>
                    <input className="ms-input" value={noteForm.chief_complaint || ''} onChange={(e) => setNoteForm({ ...noteForm, chief_complaint: e.target.value })} />
                  </div>
                  <div className="sm:col-span-2">
                    <label className="ms-label">S — Subjective</label>
                    <textarea rows={3} className="ms-input" value={noteForm.subjective || ''} onChange={(e) => setNoteForm({ ...noteForm, subjective: e.target.value })} />
                  </div>
                  <div className="sm:col-span-2">
                    <label className="ms-label">O — Objective</label>
                    <textarea rows={2} className="ms-input" value={noteForm.objective || ''} onChange={(e) => setNoteForm({ ...noteForm, objective: e.target.value })} />
                  </div>
                  <div>
                    <label className="ms-label">A — Assessment</label>
                    <textarea rows={3} className="ms-input" value={noteForm.assessment || ''} onChange={(e) => setNoteForm({ ...noteForm, assessment: e.target.value })} />
                  </div>
                  <div>
                    <label className="ms-label">P — Plan</label>
                    <textarea rows={3} className="ms-input" value={noteForm.plan || ''} onChange={(e) => setNoteForm({ ...noteForm, plan: e.target.value })} />
                  </div>
                  <div>
                    <label className="ms-label">Allergies</label>
                    <input className="ms-input" value={noteForm.allergies_text || ''} onChange={(e) => setNoteForm({ ...noteForm, allergies_text: e.target.value })} />
                  </div>
                  <div>
                    <label className="ms-label">Follow-up</label>
                    <input className="ms-input" value={noteForm.follow_up || ''} onChange={(e) => setNoteForm({ ...noteForm, follow_up: e.target.value })} />
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
                  <button onClick={() => handleSaveNote(false)} disabled={!!busy} className="ms-btn-secondary">
                    <Save className="h-4 w-4" /> Save Draft (New Version)
                  </button>
                  <button onClick={() => handleSaveNote(true)} disabled={!!busy} className="ms-btn-primary">
                    Submit for Review
                  </button>
                </div>

                {/* Review & Approval Panel */}
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 space-y-3">
                  <h3 className="text-sm font-semibold text-slate-900">Doctor / Reviewer Approval</h3>
                  <textarea
                    rows={2}
                    className="ms-input text-xs"
                    value={reviewComment}
                    onChange={(e) => setReviewComment(e.target.value)}
                    placeholder="Optional reviewer comments or requested corrections…"
                  />
                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => handleDecision('approve')} disabled={!!busy} className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700 transition">
                      <CheckCircle2 className="h-4 w-4" /> Approve Documentation
                    </button>
                    <button onClick={() => handleDecision('reject')} disabled={!!busy} className="ms-btn-danger !py-2">
                      <XCircle className="h-4 w-4" /> Reject
                    </button>
                  </div>
                  {activeNote.reviews.length > 0 && (
                    <div className="pt-2 space-y-1.5 border-t border-slate-200">
                      {activeNote.reviews.map((r) => (
                        <div key={r.id} className="text-xs text-slate-600 flex justify-between gap-2">
                          <span><strong className="capitalize">{r.decision}</strong> by {r.reviewer_name || 'Reviewer'}: {r.comments}</span>
                          <span className="text-slate-400 shrink-0">{new Date(r.reviewed_at).toLocaleString()}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {/* TAB 5: PDF REPORTS */}
      {tab === 'reports' && (
        <div className="ms-card p-6 space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Generated OPD PDF Reports</h2>
              <p className="text-xs text-slate-500 mt-0.5">Stored securely outside public directories and served only to authorized clinicians</p>
            </div>
            <div className="flex gap-2">
              <button onClick={() => window.print()} className="ms-btn-secondary !py-2 text-xs">
                <Printer className="h-3.5 w-3.5" /> Print Page
              </button>
              <button onClick={handleGeneratePdf} disabled={!!busy || !activeNote} className="ms-btn-primary !py-2 text-xs">
                <Download className="h-3.5 w-3.5" /> Generate New PDF
              </button>
            </div>
          </div>

          {reports.length === 0 ? (
            <div className="py-10 text-center text-sm text-slate-400">No PDF reports exported yet. Generate SOAP notes first, then click Generate New PDF.</div>
          ) : (
            <div className="divide-y divide-slate-100">
              {reports.map((rep) => (
                <div key={rep.id} className="flex items-center justify-between py-3.5 gap-4">
                  <div>
                    <div className="text-sm font-semibold text-slate-900 font-mono">{rep.filename}</div>
                    <div className="text-xs text-slate-500 mt-0.5 flex items-center gap-2">
                      <span>{(rep.file_size_bytes / 1024).toFixed(1)} KB</span>
                      <span>· {new Date(rep.created_at).toLocaleString()}</span>
                      <StatusBadge status={rep.approval_status_at_generation} />
                    </div>
                  </div>
                  <button onClick={() => handleDownloadReport(rep)} className="ms-btn-secondary !py-1.5 text-xs">
                    <Download className="h-3.5 w-3.5" /> Download PDF
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
