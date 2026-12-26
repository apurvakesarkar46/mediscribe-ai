import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  Clock,
  FileEdit,
  Plus,
  Stethoscope,
  Users,
  ArrowRight,
  Bot,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getApiError } from '../services/api';
import { DashboardAnalytics } from '../types';
import { LanguageBadge, StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';

const PIE_COLORS = ['#0F62FE', '#38BDF8', '#0EA5E9', '#6366F1'];

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<DashboardAnalytics>('/analytics/dashboard')
      .then((res) => setData(res.data))
      .catch((err) => setError(getApiError(err)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-8 w-56 bg-slate-200 rounded-lg" />
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-28 bg-white rounded-2xl border border-slate-200" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return <div className="ms-card p-6 text-rose-700">{error || 'Unable to load dashboard.'}</div>;
  }

  const statCards = [
    { label: 'Total Patients', value: data.total_patients, icon: Users, color: 'text-medical-600 bg-medical-50' },
    { label: 'Consultations', value: data.total_consultations, icon: Stethoscope, color: 'text-sky-600 bg-sky-50' },
    { label: 'Completed', value: data.completed_consultations, icon: CheckCircle2, color: 'text-emerald-600 bg-emerald-50' },
    { label: 'Pending Reviews', value: data.pending_reviews, icon: Clock, color: 'text-amber-600 bg-amber-50' },
    { label: 'Draft Notes', value: data.draft_notes, icon: FileEdit, color: 'text-indigo-600 bg-indigo-50' },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Welcome back, {user?.full_name}
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Real-time OPD documentation overview — {data.completion_rate_percent}% completion rate
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Link to="/patients/new" className="ms-btn-secondary">
            <Plus className="h-4 w-4" />
            Add Patient
          </Link>
          <Link to="/consultations/new" className="ms-btn-primary">
            <Plus className="h-4 w-4" />
            New Consultation
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {statCards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="ms-card p-5">
              <div className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ${c.color}`}>
                <Icon className="h-5 w-5" />
              </div>
              <div className="mt-3 text-2xl font-bold text-slate-900 tabular-nums">{c.value}</div>
              <div className="text-xs font-medium text-slate-500 mt-0.5">{c.label}</div>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="ms-card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Consultations by Month</h2>
            <Link to="/analytics" className="text-xs font-semibold text-medical-600 hover:underline">
              Full Analytics
            </Link>
          </div>
          {data.monthly_consultations.length === 0 ? (
            <div className="h-60 flex items-center justify-center text-sm text-slate-400">
              No consultation records yet.
            </div>
          ) : (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.monthly_consultations}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                  <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0F62FE" radius={[8, 8, 0, 0]} maxBarSize={48} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="ms-card p-5">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Language Breakdown</h2>
          {data.language_breakdown.length === 0 ? (
            <div className="h-60 flex items-center justify-center text-sm text-slate-400">No data yet.</div>
          ) : (
            <>
              <div className="h-44">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data.language_breakdown}
                      dataKey="count"
                      nameKey="label"
                      innerRadius={45}
                      outerRadius={72}
                      paddingAngle={3}
                    >
                      {data.language_breakdown.map((_, idx) => (
                        <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-1.5 mt-2">
                {data.language_breakdown.map((l, idx) => (
                  <div key={l.language} className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-2 text-slate-600">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }} />
                      {l.label}
                    </span>
                    <span className="font-semibold text-slate-900 tabular-nums">{l.count}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Recent Activity Row */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="ms-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Recent Consultations</h2>
            <Link to="/consultations" className="text-xs font-semibold text-medical-600 hover:underline flex items-center gap-1">
              View all <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {data.recent_consultations.length === 0 ? (
              <p className="py-6 text-sm text-slate-400 text-center">No consultations yet.</p>
            ) : (
              data.recent_consultations.map((c) => (
                <Link
                  key={c.id}
                  to={`/consultations/${c.id}`}
                  className="flex items-center justify-between py-3 hover:bg-slate-50 -mx-2 px-2 rounded-xl transition"
                >
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-slate-900 truncate">{c.patient_name}</div>
                    <div className="text-xs text-slate-500 mt-0.5 flex items-center gap-2">
                      <span className="font-mono">{c.consultation_code}</span>
                      <LanguageBadge code={c.primary_language} />
                    </div>
                  </div>
                  <StatusBadge status={c.status} />
                </Link>
              ))
            )}
          </div>
        </div>

        <div className="ms-card p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-semibold text-slate-900">Recently Accessed Patients</h2>
              <Link to="/patients" className="text-xs font-semibold text-medical-600 hover:underline flex items-center gap-1">
                View all <ArrowRight className="h-3 w-3" />
              </Link>
            </div>
            <div className="divide-y divide-slate-100">
              {data.recent_patients.length === 0 ? (
                <p className="py-6 text-sm text-slate-400 text-center">No patients registered yet.</p>
              ) : (
                data.recent_patients.map((p) => (
                  <Link
                    key={p.id}
                    to={`/patients/${p.id}`}
                    className="flex items-center justify-between py-3 hover:bg-slate-50 -mx-2 px-2 rounded-xl transition"
                  >
                    <div>
                      <div className="text-sm font-semibold text-slate-900">{p.full_name}</div>
                      <div className="text-xs text-slate-500 font-mono">{p.patient_code}</div>
                    </div>
                    <span className="text-xs text-slate-500">
                      {p.age ? `${p.age}y` : 'N/A'} · {p.gender || 'N/A'}
                    </span>
                  </Link>
                ))
              )}
            </div>
          </div>

          <Link
            to="/chatbot"
            className="mt-4 flex items-center justify-between rounded-xl bg-medical-50 border border-medical-100 px-4 py-3 text-sm font-medium text-medical-800 hover:bg-medical-100 transition"
          >
            <span className="flex items-center gap-2">
              <Bot className="h-4 w-4 text-medical-600" />
              Ask MediScribe AI Assistant about a patient chart
            </span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    </div>
  );
};
