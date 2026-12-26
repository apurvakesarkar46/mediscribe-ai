import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Loader2, Plus, Search, Stethoscope } from 'lucide-react';
import { api, getApiError } from '../services/api';
import { Consultation, Patient } from '../types';
import { useToast } from '../context/ToastContext';
import { LanguageBadge, StatusBadge } from '../components/StatusBadge';

export const ConsultationsListPage: React.FC = () => {
  const [consultations, setConsultations] = useState<Consultation[]>([]);
  const [search, setSearch] = useState('');
  const [langFilter, setLangFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api
      .get<Consultation[]>('/consultations', {
        params: {
          search: search || undefined,
          language: langFilter || undefined,
          status: statusFilter || undefined,
        },
      })
      .then((res) => setConsultations(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [langFilter, statusFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">OPD Consultations</h1>
          <p className="text-sm text-slate-500 mt-0.5">Track recordings, transcriptions, NLP extraction, SOAP drafts, and approvals</p>
        </div>
        <Link to="/consultations/new" className="ms-btn-primary">
          <Plus className="h-4 w-4" />
          New Consultation
        </Link>
      </div>

      <div className="ms-card p-3 flex flex-col sm:flex-row gap-2">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            className="ms-input !pl-10"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && load()}
            placeholder="Search by consultation code, patient, or complaint…"
          />
        </div>
        <select className="ms-input sm:w-40" value={langFilter} onChange={(e) => setLangFilter(e.target.value)}>
          <option value="">All Languages</option>
          <option value="en">English</option>
          <option value="hi">Hindi</option>
          <option value="kn">Kannada</option>
        </select>
        <select className="ms-input sm:w-48" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="created">Created</option>
          <option value="uploaded">Audio Uploaded</option>
          <option value="transcription_completed">Transcribed</option>
          <option value="documentation_generated">SOAP Generated</option>
          <option value="pending_review">Pending Review</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
        </select>
        <button onClick={load} className="ms-btn-secondary">Filter</button>
      </div>

      <div className="ms-card overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">Loading consultations…</div>
        ) : consultations.length === 0 ? (
          <div className="p-12 text-center space-y-3">
            <Stethoscope className="h-10 w-10 text-slate-300 mx-auto" />
            <p className="text-sm text-slate-500">No consultations match your filter.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3.5">Consultation</th>
                  <th className="px-5 py-3.5">Patient</th>
                  <th className="px-5 py-3.5">Language</th>
                  <th className="px-5 py-3.5">Pipeline Progress</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {consultations.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/80 transition">
                    <td className="px-5 py-4">
                      <div className="font-mono text-xs font-semibold text-slate-900">{c.consultation_code}</div>
                      <div className="text-xs text-slate-500 mt-0.5">{new Date(c.consultation_date).toLocaleDateString()}</div>
                    </td>
                    <td className="px-5 py-4">
                      <div className="font-semibold text-slate-900">{c.patient_name || 'Unknown'}</div>
                      <div className="text-xs text-slate-500">{c.chief_complaint_summary || c.consultation_type}</div>
                    </td>
                    <td className="px-5 py-4"><LanguageBadge code={c.primary_language} /></td>
                    <td className="px-5 py-4">
                      <div className="flex gap-1.5 text-[11px] font-medium">
                        <span className={`px-2 py-0.5 rounded ${c.has_transcript ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-400'}`}>ASR</span>
                        <span className={`px-2 py-0.5 rounded ${c.has_entities ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-400'}`}>NLP</span>
                        <span className={`px-2 py-0.5 rounded ${c.has_note ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-400'}`}>SOAP</span>
                        <span className={`px-2 py-0.5 rounded ${c.has_report ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-400'}`}>PDF</span>
                      </div>
                    </td>
                    <td className="px-5 py-4"><StatusBadge status={c.status} /></td>
                    <td className="px-5 py-4 text-right">
                      <Link to={`/consultations/${c.id}`} className="text-xs font-semibold text-medical-600 hover:underline">
                        Open Workspace
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export const CreateConsultationPage: React.FC = () => {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [form, setForm] = useState({
    patient_id: params.get('patientId') || '',
    consultation_type: 'OPD General',
    primary_language: 'en',
    chief_complaint_summary: '',
    consent_obtained: false,
    consent_method: 'verbal_confirmed',
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get<Patient[]>('/patients').then((res) => {
      setPatients(res.data);
      if (!form.patient_id && res.data.length > 0) {
        setForm((f) => ({ ...f, patient_id: res.data[0].id }));
      }
    });
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.consent_obtained) {
      setError('Please confirm patient consent before recording or AI processing.');
      return;
    }
    setError('');
    setSaving(true);
    try {
      const res = await api.post<Consultation>('/consultations', form);
      showToast(`Consultation ${res.data.consultation_code} created.`, 'success');
      navigate(`/consultations/${res.data.id}`);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/consultations" className="ms-btn-secondary !p-2">
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Create OPD Consultation</h1>
          <p className="text-sm text-slate-500">Select patient, consultation language, and record consent</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="ms-card p-6 space-y-5">
        {error && <div className="rounded-xl bg-rose-50 border border-rose-200 p-3 text-sm text-rose-700">{error}</div>}
        <div>
          <label className="ms-label">Patient *</label>
          <select required className="ms-input" value={form.patient_id} onChange={(e) => setForm({ ...form, patient_id: e.target.value })}>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.full_name} ({p.patient_code})
              </option>
            ))}
          </select>
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="ms-label">Consultation Type</label>
            <select className="ms-input" value={form.consultation_type} onChange={(e) => setForm({ ...form, consultation_type: e.target.value })}>
              <option value="OPD General">OPD General</option>
              <option value="Follow-up OPD">Follow-up OPD</option>
              <option value="Chronic Care OPD">Chronic Care OPD</option>
              <option value="Pediatrics">Pediatrics</option>
              <option value="Internal Medicine">Internal Medicine</option>
            </select>
          </div>
          <div>
            <label className="ms-label">Primary Consultation Language</label>
            <select className="ms-input" value={form.primary_language} onChange={(e) => setForm({ ...form, primary_language: e.target.value })}>
              <option value="en">English</option>
              <option value="hi">Hindi (हिन्दी)</option>
              <option value="kn">Kannada (ಕನ್ನಡ)</option>
              <option value="auto">Auto-detect</option>
            </select>
          </div>
        </div>
        <div>
          <label className="ms-label">Brief Reason / Chief Complaint (optional)</label>
          <input className="ms-input" value={form.chief_complaint_summary} onChange={(e) => setForm({ ...form, chief_complaint_summary: e.target.value })} placeholder="e.g. Fever and headache for 3 days" />
        </div>
        <label className="flex items-start gap-3 rounded-xl border border-medical-200 bg-medical-50/70 p-4 cursor-pointer">
          <input
            type="checkbox"
            checked={form.consent_obtained}
            onChange={(e) => setForm({ ...form, consent_obtained: e.target.checked })}
            className="mt-0.5 h-4 w-4 rounded border-slate-300 text-medical-600 focus:ring-medical-600"
          />
          <div className="text-sm">
            <div className="font-semibold text-medical-900">Patient Consent Obtained *</div>
            <p className="text-xs text-slate-600 mt-0.5">
              I confirm that informed consent has been obtained from the patient for audio recording
              and AI-assisted clinical documentation processing.
            </p>
          </div>
        </label>
        <div className="flex justify-end gap-3 pt-2">
          <Link to="/consultations" className="ms-btn-secondary">Cancel</Link>
          <button type="submit" disabled={saving || patients.length === 0} className="ms-btn-primary">
            {saving && <Loader2 className="h-4 w-4 animate-spin" />}
            Create &amp; Open Workspace
          </button>
        </div>
      </form>
    </div>
  );
};
