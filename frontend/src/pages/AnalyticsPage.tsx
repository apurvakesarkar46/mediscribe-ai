import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getApiError } from '../services/api';
import { DashboardAnalytics } from '../types';

const COLORS = ['#0F62FE', '#0EA5E9', '#10B981', '#F59E0B', '#6366F1', '#EF4444'];

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<DashboardAnalytics>('/analytics/dashboard')
      .then((res) => setData(res.data))
      .catch((err) => setError(getApiError(err)));
  }, []);

  if (error) return <div className="ms-card p-6 text-rose-700">{error}</div>;
  if (!data) return <div className="p-8 text-sm text-slate-500">Loading analytics from database…</div>;

  const docComparison = [
    { name: 'Approved Notes', count: data.approved_notes },
    { name: 'Pending Reviews', count: data.pending_reviews },
    { name: 'Draft Notes', count: data.draft_notes },
    { name: 'Failed Jobs', count: data.failed_jobs },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Clinical Analytics</h1>
        <p className="text-sm text-slate-500 mt-0.5">Live metrics computed directly from database records</p>
      </div>

      <div className="grid sm:grid-cols-4 gap-4">
        <div className="ms-card p-5">
          <div className="text-xs font-semibold uppercase text-slate-500">Completion Rate</div>
          <div className="text-3xl font-bold text-medical-600 mt-1 tabular-nums">{data.completion_rate_percent}%</div>
        </div>
        <div className="ms-card p-5">
          <div className="text-xs font-semibold uppercase text-slate-500">Avg Audio Duration</div>
          <div className="text-3xl font-bold text-slate-900 mt-1 tabular-nums">{data.avg_audio_duration_seconds}s</div>
        </div>
        <div className="ms-card p-5">
          <div className="text-xs font-semibold uppercase text-slate-500">Approved Notes</div>
          <div className="text-3xl font-bold text-emerald-600 mt-1 tabular-nums">{data.approved_notes}</div>
        </div>
        <div className="ms-card p-5">
          <div className="text-xs font-semibold uppercase text-slate-500">Failed Jobs</div>
          <div className="text-3xl font-bold text-rose-600 mt-1 tabular-nums">{data.failed_jobs}</div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="ms-card p-6">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Consultations by Month</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.monthly_consultations}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" name="Consultations" fill="#0F62FE" radius={[8, 8, 0, 0]} maxBarSize={52} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="ms-card p-6">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Consultations by Language</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.language_breakdown} dataKey="count" nameKey="label" outerRadius={86} label>
                  {data.language_breakdown.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="ms-card p-6">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Documentation &amp; Review Status</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={docComparison} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
                <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0EA5E9" radius={[0, 8, 8, 0]} maxBarSize={32} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="ms-card p-6">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Consultation Workflow Breakdown</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.status_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 10 }} interval={0} angle={-15} textAnchor="end" height={60} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#6366F1" radius={[8, 8, 0, 0]} maxBarSize={44} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
