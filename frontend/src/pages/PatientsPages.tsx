import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  Archive,
  ArrowLeft,
  ClipboardPlus,
  Loader2,
  Plus,
  Save,
  Search,
  User,
} from 'lucide-react';
import { api, getApiError } from '../services/api';
import { Consultation, Patient } from '../types';
import { useToast } from '../context/ToastContext';
import { LanguageBadge, StatusBadge } from '../components/StatusBadge';

export const PatientListPage: React.FC = () => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  const load = (q = '') => {
    setLoading(true);
    api
      .get<Patient[]>('/patients', { params: q ? { search: q } : {} })
      .then((res) => setPatients(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    load(search);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Patients</h1>
          <p className="text-sm text-slate-500 mt-0.5">Manage registered OPD patient profiles and clinical histories</p>
        </div>
        <Link to="/patients/new" className="ms-btn-primary">
          <Plus className="h-4 w-4" />
          Add Patient
        </Link>
      </div>

      <form onSubmit={handleSearch} className="ms-card p-3 flex gap-2">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            className="ms-input !pl-10"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by patient name, ID (PT-...), or phone…"
          />
        </div>
        <button type="submit" className="ms-btn-secondary">Search</button>
      </form>

      <div className="ms-card overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">Loading patients…</div>
        ) : patients.length === 0 ? (
          <div className="p-12 text-center space-y-3">
            <User className="h-10 w-10 text-slate-300 mx-auto" />
            <p className="text-sm text-slate-500">No patients found. Register your first synthetic patient.</p>
            <Link to="/patients/new" className="ms-btn-primary inline-flex">Add Patient</Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3.5">Patient</th>
                  <th className="px-5 py-3.5">Patient ID</th>
                  <th className="px-5 py-3.5">Age / Gender</th>
                  <th className="px-5 py-3.5">Allergies</th>
                  <th className="px-5 py-3.5 text-center">Visits</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {patients.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/80 transition">
                    <td className="px-5 py-4 font-semibold text-slate-900">{p.full_name}</td>
                    <td className="px-5 py-4 font-mono text-xs text-slate-600">{p.patient_code}</td>
                    <td className="px-5 py-4 text-slate-600">{p.age ?? 'N/A'} / {p.gender || 'N/A'}</td>
                    <td className="px-5 py-4 text-slate-600 max-w-xs truncate">{p.known_allergies || 'None recorded'}</td>
                    <td className="px-5 py-4 text-center font-semibold text-slate-700">{p.consultation_count}</td>
                    <td className="px-5 py-4 text-right space-x-2">
                      <Link to={`/patients/${p.id}`} className="text-xs font-semibold text-medical-600 hover:underline">
                        View Profile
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

export const AddPatientPage: React.FC = () => {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [form, setForm] = useState({
    full_name: '',
    age: '',
    date_of_birth: '',
    gender: 'Female',
    contact_phone: '',
    contact_email: '',
    address: '',
    medical_history: '',
    known_allergies: '',
    existing_medications: '',
    clinical_notes: '',
  });
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      const payload: Record<string, any> = {
        full_name: form.full_name.trim(),
        age: form.age ? parseInt(form.age, 10) : undefined,
        date_of_birth: form.date_of_birth || undefined,
        gender: form.gender || undefined,
        contact_phone: form.contact_phone || undefined,
        contact_email: form.contact_email || undefined,
        address: form.address || undefined,
        medical_history: form.medical_history || undefined,
        known_allergies: form.known_allergies || undefined,
        existing_medications: form.existing_medications || undefined,
        clinical_notes: form.clinical_notes || undefined,
      };
      const res = await api.post<Patient>('/patients', payload);
      showToast(`Patient ${res.data.patient_code} registered.`, 'success');
      navigate(`/patients/${res.data.id}`);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/patients" className="ms-btn-secondary !p-2">
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Register New Patient</h1>
          <p className="text-sm text-slate-500">Use synthetic patient details for demos and testing</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="ms-card p-6 space-y-5">
        {error && <div className="rounded-xl bg-rose-50 border border-rose-200 p-3 text-sm text-rose-700">{error}</div>}
        <div className="grid sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2">
            <label className="ms-label">Full Name *</label>
            <input required className="ms-input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="e.g. Vikram Sharma (Synthetic)" />
          </div>
          <div>
            <label className="ms-label">Age</label>
            <input type="number" min={0} max={130} className="ms-input" value={form.age} onChange={(e) => setForm({ ...form, age: e.target.value })} placeholder="e.g. 38" />
          </div>
          <div>
            <label className="ms-label">Gender (where clinically required)</label>
            <select className="ms-input" value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })}>
              <option value="Female">Female</option>
              <option value="Male">Male</option>
              <option value="Other">Other</option>
              <option value="Prefer not to say">Prefer not to say</option>
            </select>
          </div>
          <div>
            <label className="ms-label">Phone</label>
            <input className="ms-input" value={form.contact_phone} onChange={(e) => setForm({ ...form, contact_phone: e.target.value })} placeholder="+91-90000-00000" />
          </div>
          <div>
            <label className="ms-label">Email (optional)</label>
            <input type="email" className="ms-input" value={form.contact_email} onChange={(e) => setForm({ ...form, contact_email: e.target.value })} />
          </div>
          <div className="sm:col-span-2">
            <label className="ms-label">Medical History</label>
            <textarea rows={2} className="ms-input" value={form.medical_history} onChange={(e) => setForm({ ...form, medical_history: e.target.value })} placeholder="Known chronic conditions, surgeries…" />
          </div>
          <div>
            <label className="ms-label">Known Allergies</label>
            <input className="ms-input" value={form.known_allergies} onChange={(e) => setForm({ ...form, known_allergies: e.target.value })} placeholder="e.g. No known drug allergies" />
          </div>
          <div>
            <label className="ms-label">Existing Medications</label>
            <input className="ms-input" value={form.existing_medications} onChange={(e) => setForm({ ...form, existing_medications: e.target.value })} placeholder="e.g. Metformin 500 mg BD" />
          </div>
          <div className="sm:col-span-2">
            <label className="ms-label">Additional Clinical Notes</label>
            <textarea rows={2} className="ms-input" value={form.clinical_notes} onChange={(e) => setForm({ ...form, clinical_notes: e.target.value })} />
          </div>
        </div>
        <div className="flex justify-end gap-3 pt-2">
          <Link to="/patients" className="ms-btn-secondary">Cancel</Link>
          <button type="submit" disabled={saving} className="ms-btn-primary">
            {saving && <Loader2 className="h-4 w-4 animate-spin" />}
            Register Patient
          </button>
        </div>
      </form>
    </div>
  );
};

export const PatientProfilePage: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [patient, setPatient] = useState<Patient | null>(null);
  const [consultations, setConsultations] = useState<Consultation[]>([]);
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState<Partial<Patient>>({});
  const [loading, setLoading] = useState(true);

  const load = async () => {
    if (!id) return;
    setLoading(true);
    try {
      const [pRes, cRes] = await Promise.all([
        api.get<Patient>(`/patients/${id}`),
        api.get<Consultation[]>(`/patients/${id}/consultations`),
      ]);
      setPatient(pRes.data);
      setForm(pRes.data);
      setConsultations(cRes.data);
    } catch (err) {
      showToast(getApiError(err, 'Unable to load patient.'), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const handleSave = async () => {
    if (!id) return;
    try {
      const res = await api.put<Patient>(`/patients/${id}`, {
        full_name: form.full_name,
        age: form.age,
        gender: form.gender,
        contact_phone: form.contact_phone,
        medical_history: form.medical_history,
        known_allergies: form.known_allergies,
        existing_medications: form.existing_medications,
        clinical_notes: form.clinical_notes,
      });
      setPatient(res.data);
      setEditing(false);
      showToast('Patient record updated.', 'success');
    } catch (err) {
      showToast(getApiError(err), 'error');
    }
  };

  const handleArchive = async () => {
    if (!id) return;
    try {
      await api.put(`/patients/${id}`, { is_archived: true });
      showToast('Patient archived per retention policy.', 'info');
      navigate('/patients');
    } catch (err) {
      showToast(getApiError(err), 'error');
    }
  };

  if (loading) return <div className="p-8 text-sm text-slate-500">Loading patient profile…</div>;
  if (!patient) return <div className="ms-card p-6 text-rose-700">Patient not found.</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link to="/patients" className="ms-btn-secondary !p-2">
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{patient.full_name}</h1>
            <p className="text-xs font-mono text-slate-500 mt-0.5">{patient.patient_code} · {patient.age ?? 'N/A'}y · {patient.gender || 'N/A'}</p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => setEditing((v) => !v)} className="ms-btn-secondary">
            {editing ? 'Cancel Edit' : 'Edit Profile'}
          </button>
          <button onClick={handleArchive} className="ms-btn-secondary text-rose-600 hover:bg-rose-50">
            <Archive className="h-4 w-4" />
            Archive
          </button>
          <Link to={`/consultations/new?patientId=${patient.id}`} className="ms-btn-primary">
            <ClipboardPlus className="h-4 w-4" />
            Start Consultation
          </Link>
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="ms-card p-6 space-y-4">
          <h2 className="text-base font-semibold text-slate-900">Clinical Profile</h2>
          {editing ? (
            <div className="space-y-3">
              <div>
                <label className="ms-label">Known Allergies</label>
                <input className="ms-input" value={form.known_allergies || ''} onChange={(e) => setForm({ ...form, known_allergies: e.target.value })} />
              </div>
              <div>
                <label className="ms-label">Medical History</label>
                <textarea rows={3} className="ms-input" value={form.medical_history || ''} onChange={(e) => setForm({ ...form, medical_history: e.target.value })} />
              </div>
              <div>
                <label className="ms-label">Existing Medications</label>
                <textarea rows={2} className="ms-input" value={form.existing_medications || ''} onChange={(e) => setForm({ ...form, existing_medications: e.target.value })} />
              </div>
              <button onClick={handleSave} className="ms-btn-primary w-full">
                <Save className="h-4 w-4" />
                Save Changes
              </button>
            </div>
          ) : (
            <dl className="space-y-3 text-sm">
              <div>
                <dt className="text-xs font-semibold uppercase text-slate-400">Contact</dt>
                <dd className="text-slate-800 mt-0.5">{patient.contact_phone || 'Not provided'}</dd>
              </div>
              <div>
                <dt className="text-xs font-semibold uppercase text-slate-400">Known Allergies</dt>
                <dd className="text-slate-800 mt-0.5">{patient.known_allergies || 'None recorded'}</dd>
              </div>
              <div>
                <dt className="text-xs font-semibold uppercase text-slate-400">Medical History</dt>
                <dd className="text-slate-800 mt-0.5">{patient.medical_history || 'None recorded'}</dd>
              </div>
              <div>
                <dt className="text-xs font-semibold uppercase text-slate-400">Existing Medications</dt>
                <dd className="text-slate-800 mt-0.5">{patient.existing_medications || 'None recorded'}</dd>
              </div>
            </dl>
          )}
        </div>

        <div className="ms-card p-6 lg:col-span-2">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Consultation History ({consultations.length})</h2>
          {consultations.length === 0 ? (
            <p className="py-10 text-center text-sm text-slate-400">No OPD consultations recorded for this patient yet.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {consultations.map((c) => (
                <Link key={c.id} to={`/consultations/${c.id}`} className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 py-4 hover:bg-slate-50 -mx-2 px-2 rounded-xl transition">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-sm font-semibold text-slate-900">{c.consultation_code}</span>
                      <LanguageBadge code={c.primary_language} />
                    </div>
                    <p className="text-xs text-slate-500 mt-1">{c.chief_complaint_summary || c.consultation_type} · {new Date(c.consultation_date).toLocaleDateString()}</p>
                  </div>
                  <StatusBadge status={c.status} />
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
