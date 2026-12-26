import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Loader2, KeyRound, MailCheck } from 'lucide-react';
import { AuthLayout } from '../layouts/AuthLayout';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { api, getApiError } from '../services/api';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await login(email, password);
      showToast('Signed in successfully.', 'success');
      navigate('/dashboard');
    } catch (err) {
      setError(getApiError(err, 'Invalid email or password.'));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (demoEmail: string, demoPwd: string) => {
    setEmail(demoEmail);
    setPassword(demoPwd);
  };

  return (
    <AuthLayout title="Sign in" subtitle="Access your protected MediScribe AI workspace">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>
        )}
        <div>
          <label className="ms-label" htmlFor="login-email">Email</label>
          <input
            id="login-email"
            type="email"
            required
            className="ms-input"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="doctor@mediscribe.demo"
          />
        </div>
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="ms-label !mb-0" htmlFor="login-password">Password</label>
            <Link to="/forgot-password" className="text-xs font-medium text-medical-600 hover:underline">
              Forgot password?
            </Link>
          </div>
          <input
            id="login-password"
            type="password"
            required
            className="ms-input"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter password"
          />
        </div>
        <button type="submit" disabled={submitting} className="ms-btn-primary w-full">
          {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
          Sign in
        </button>
      </form>

      {/* Synthetic Demo Quick-Fill */}
      <div className="mt-6 rounded-xl border border-medical-100 bg-medical-50/70 p-3.5">
        <div className="text-[11px] font-semibold uppercase tracking-wide text-medical-800 mb-2">
          Synthetic Demo Credentials
        </div>
        <div className="grid grid-cols-3 gap-2">
          <button
            type="button"
            onClick={() => fillDemo('doctor@mediscribe.demo', 'DoctorPassword123!')}
            className="rounded-lg bg-white border border-medical-200 px-2 py-1.5 text-xs font-medium text-medical-700 hover:bg-medical-100 transition"
          >
            Doctor
          </button>
          <button
            type="button"
            onClick={() => fillDemo('reviewer@mediscribe.demo', 'ReviewerPassword123!')}
            className="rounded-lg bg-white border border-medical-200 px-2 py-1.5 text-xs font-medium text-medical-700 hover:bg-medical-100 transition"
          >
            Reviewer
          </button>
          <button
            type="button"
            onClick={() => fillDemo('admin@mediscribe.demo', 'AdminPassword123!')}
            className="rounded-lg bg-white border border-medical-200 px-2 py-1.5 text-xs font-medium text-medical-700 hover:bg-medical-100 transition"
          >
            Admin
          </button>
        </div>
      </div>

      <p className="mt-5 text-center text-sm text-slate-600">
        New clinician?{' '}
        <Link to="/register" className="font-semibold text-medical-600 hover:underline">
          Create an account
        </Link>
      </p>
    </AuthLayout>
  );
};

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    specialization: 'General Medicine',
    department: 'OPD',
    registration_number: '',
    preferred_language: 'en',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await register({
        ...form,
        registration_number: form.registration_number.trim() || undefined,
      });
      showToast('Account created! Welcome to MediScribe AI.', 'success');
      navigate('/dashboard');
    } catch (err) {
      setError(getApiError(err, 'Registration failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout title="Doctor Registration" subtitle="Create your clinical documentation account">
      <form onSubmit={handleSubmit} className="space-y-3.5">
        {error && (
          <div className="rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>
        )}
        <div>
          <label className="ms-label">Full Name</label>
          <input required className="ms-input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Dr. Full Name" />
        </div>
        <div>
          <label className="ms-label">Email</label>
          <input type="email" required className="ms-input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="you@clinic.org" />
        </div>
        <div>
          <label className="ms-label">Password (min 8 chars, letters + digits)</label>
          <input type="password" required minLength={8} className="ms-input" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="StrongPass123" />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="ms-label">Specialization</label>
            <input className="ms-input" value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })} />
          </div>
          <div>
            <label className="ms-label">Primary Language</label>
            <select className="ms-input" value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}>
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="kn">Kannada</option>
            </select>
          </div>
        </div>
        <div>
          <label className="ms-label">Registration No. (optional)</label>
          <input className="ms-input" value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} placeholder="e.g. KMC-12345" />
        </div>
        <button type="submit" disabled={submitting} className="ms-btn-primary w-full mt-1">
          {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
          Create Account
        </button>
      </form>
      <p className="mt-5 text-center text-sm text-slate-600">
        Already registered?{' '}
        <Link to="/login" className="font-semibold text-medical-600 hover:underline">Sign in</Link>
      </p>
    </AuthLayout>
  );
};

export const ForgotPasswordPage: React.FC = () => {
  const { showToast } = useToast();
  const [email, setEmail] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [step, setStep] = useState<'request' | 'reset' | 'done'>('request');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.post('/auth/forgot-password', { email });
      if (res.data.dev_reset_token) {
        setToken(res.data.dev_reset_token);
      }
      showToast(res.data.message, 'info');
      setStep('reset');
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await api.post('/auth/reset-password', { token, new_password: newPassword });
      showToast('Password reset successfully.', 'success');
      setStep('done');
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout title="Reset Password" subtitle="Recover access to your MediScribe AI account">
      {error && <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>}
      {step === 'request' && (
        <form onSubmit={handleRequest} className="space-y-4">
          <div>
            <label className="ms-label">Registered Email</label>
            <input type="email" required className="ms-input" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="doctor@mediscribe.demo" />
          </div>
          <button type="submit" disabled={loading} className="ms-btn-primary w-full">
            <KeyRound className="h-4 w-4" />
            Request Reset Token
          </button>
        </form>
      )}
      {step === 'reset' && (
        <form onSubmit={handleReset} className="space-y-4">
          <div className="rounded-xl bg-medical-50 border border-medical-100 p-3 text-xs text-medical-800">
            In development mode, the reset token is pre-filled below. In production, it is sent via email.
          </div>
          <div>
            <label className="ms-label">Reset Token</label>
            <input required className="ms-input font-mono text-xs" value={token} onChange={(e) => setToken(e.target.value)} />
          </div>
          <div>
            <label className="ms-label">New Password</label>
            <input type="password" required minLength={8} className="ms-input" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          </div>
          <button type="submit" disabled={loading} className="ms-btn-primary w-full">
            Update Password
          </button>
        </form>
      )}
      {step === 'done' && (
        <div className="text-center space-y-4 py-2">
          <MailCheck className="h-10 w-10 text-emerald-600 mx-auto" />
          <p className="text-sm text-slate-700">Your password has been updated. You can now sign in.</p>
          <Link to="/login" className="ms-btn-primary w-full">Back to Sign In</Link>
        </div>
      )}
      <p className="mt-5 text-center text-sm text-slate-600">
        <Link to="/login" className="text-medical-600 font-medium hover:underline">Return to Login</Link>
      </p>
    </AuthLayout>
  );
};
