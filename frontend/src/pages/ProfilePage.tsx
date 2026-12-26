import React, { useState } from 'react';
import { Loader2, Save, UserCircle2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { api, getApiError } from '../services/api';

export const ProfilePage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { showToast } = useToast();
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    specialization: user?.doctor_profile?.specialization || '',
    registration_number: user?.doctor_profile?.registration_number || '',
    department: user?.doctor_profile?.department || '',
    phone: user?.doctor_profile?.phone || '',
    hospital_name: user?.doctor_profile?.hospital_name || '',
    preferred_language: user?.doctor_profile?.preferred_language || 'en',
    bio: user?.doctor_profile?.bio || '',
  });
  const [saving, setSaving] = useState(false);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put('/auth/me', form);
      await refreshUser();
      showToast('Profile updated successfully.', 'success');
    } catch (err) {
      showToast(getApiError(err), 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div className="flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-medical-50 text-medical-600">
          <UserCircle2 className="h-7 w-7" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Doctor Profile</h1>
          <p className="text-sm text-slate-500">{user?.email} · <span className="capitalize">{user?.role?.replace('_', ' ')}</span></p>
        </div>
      </div>

      <form onSubmit={handleSave} className="ms-card p-6 space-y-4">
        <div className="grid sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2">
            <label className="ms-label">Full Name</label>
            <input required className="ms-input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          </div>
          <div>
            <label className="ms-label">Specialization</label>
            <input className="ms-input" value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })} />
          </div>
          <div>
            <label className="ms-label">Department</label>
            <input className="ms-input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} />
          </div>
          <div>
            <label className="ms-label">Registration Number</label>
            <input className="ms-input" value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} />
          </div>
          <div>
            <label className="ms-label">Preferred Language</label>
            <select className="ms-input" value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}>
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="kn">Kannada</option>
            </select>
          </div>
          <div>
            <label className="ms-label">Hospital / Clinic</label>
            <input className="ms-input" value={form.hospital_name} onChange={(e) => setForm({ ...form, hospital_name: e.target.value })} />
          </div>
          <div>
            <label className="ms-label">Phone</label>
            <input className="ms-input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          </div>
          <div className="sm:col-span-2">
            <label className="ms-label">Bio / Notes</label>
            <textarea rows={3} className="ms-input" value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
          </div>
        </div>
        <div className="flex justify-end pt-2">
          <button type="submit" disabled={saving} className="ms-btn-primary">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Profile
          </button>
        </div>
      </form>
    </div>
  );
};
