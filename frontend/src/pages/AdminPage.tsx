import React, { useEffect, useState } from 'react';
import { ShieldCheck, Activity, AlertCircle } from 'lucide-react';
import { api, getApiError } from '../services/api';
import { useToast } from '../context/ToastContext';

export const AdminPage: React.FC = () => {
  const { showToast } = useToast();
  const [users, setUsers] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [sys, setSys] = useState<any>(null);
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const [uRes, lRes, sRes] = await Promise.all([
        api.get('/admin/users'),
        api.get('/admin/audit-logs'),
        api.get('/admin/system-status'),
      ]);
      setUsers(uRes.data);
      setLogs(lRes.data);
      setSys(sRes.data);
    } catch (err) {
      setError(getApiError(err, 'Administrator access required.'));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const toggleActive = async (u: any) => {
    try {
      await api.put(`/admin/users/${u.id}`, { is_active: !u.is_active });
      showToast('User status updated.', 'success');
      await load();
    } catch (err) {
      showToast(getApiError(err), 'error');
    }
  };

  const changeRole = async (u: any, role: string) => {
    try {
      await api.put(`/admin/users/${u.id}`, { role });
      showToast('User role updated.', 'success');
      await load();
    } catch (err) {
      showToast(getApiError(err), 'error');
    }
  };

  if (error) return <div className="ms-card p-6 text-rose-700">{error}</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-medical-50 text-medical-600">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Administration</h1>
          <p className="text-sm text-slate-500">Users, RBAC roles, system health, failed jobs, and audit logs</p>
        </div>
      </div>

      {sys && (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="ms-card p-5">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase text-slate-500"><Activity className="h-4 w-4 text-emerald-600" /> System Status</div>
            <div className="text-xl font-bold text-emerald-700 mt-1 capitalize">{sys.status} ({sys.database_backend})</div>
            <div className="text-xs text-slate-500 mt-1">Env: {sys.app_env}</div>
          </div>
          <div className="ms-card p-5">
            <div className="text-xs font-semibold uppercase text-slate-500">LLM / Chatbot Engine</div>
            <div className="text-lg font-bold text-slate-900 mt-1">{sys.llm_provider}</div>
            <div className="text-xs text-slate-500 mt-1">Chatbot: {sys.chatbot_enabled ? 'Enabled' : 'Disabled'}</div>
          </div>
          <div className="ms-card p-5">
            <div className="text-xs font-semibold uppercase text-slate-500">Total Users / Patients</div>
            <div className="text-2xl font-bold text-slate-900 mt-1">{sys.counts.users} / {sys.counts.patients}</div>
          </div>
          <div className="ms-card p-5">
            <div className="text-xs font-semibold uppercase text-slate-500">Jobs (OK / Failed)</div>
            <div className="text-2xl font-bold text-slate-900 mt-1">
              {sys.counts.completed_jobs} / <span className={sys.counts.failed_jobs > 0 ? 'text-rose-600' : 'text-slate-900'}>{sys.counts.failed_jobs}</span>
            </div>
          </div>
        </div>
      )}

      {/* Users Management */}
      <div className="ms-card overflow-hidden">
        <div className="border-b border-slate-100 px-6 py-4 font-semibold text-slate-900">Users &amp; Roles</div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50/70 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-5 py-3">Name</th>
                <th className="px-5 py-3">Email</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-5 py-3.5 font-semibold text-slate-900">{u.full_name}</td>
                  <td className="px-5 py-3.5 text-slate-600">{u.email}</td>
                  <td className="px-5 py-3.5">
                    <select className="rounded-lg border border-slate-200 px-2 py-1 text-xs" value={u.role} onChange={(e) => changeRole(u, e.target.value)}>
                      <option value="doctor">Doctor</option>
                      <option value="clinical_reviewer">Clinical Reviewer</option>
                      <option value="administrator">Administrator</option>
                    </select>
                  </td>
                  <td className="px-5 py-3.5">
                    <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${u.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>
                      {u.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 text-right">
                    <button onClick={() => toggleActive(u)} className="text-xs font-semibold text-medical-600 hover:underline">
                      {u.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Failed Jobs */}
      {sys && sys.failed_jobs.length > 0 && (
        <div className="ms-card p-6 space-y-3 border-rose-200">
          <div className="flex items-center gap-2 font-semibold text-rose-700">
            <AlertCircle className="h-4 w-4" /> Failed Processing Jobs ({sys.failed_jobs.length})
          </div>
          {sys.failed_jobs.map((j: any) => (
            <div key={j.id} className="rounded-lg bg-rose-50 p-3 text-xs text-rose-800">
              <strong className="uppercase">{j.job_type}</strong>: {j.error_message}
            </div>
          ))}
        </div>
      )}

      {/* Audit Logs */}
      <div className="ms-card overflow-hidden">
        <div className="border-b border-slate-100 px-6 py-4 font-semibold text-slate-900">Recent Audit Logs ({logs.length})</div>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50/70 font-semibold uppercase text-slate-500 sticky top-0">
              <tr>
                <th className="px-5 py-3">Timestamp</th>
                <th className="px-5 py-3">User</th>
                <th className="px-5 py-3">Action</th>
                <th className="px-5 py-3">Resource</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-5 py-2.5 font-mono text-slate-500 whitespace-nowrap">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="px-5 py-2.5 font-medium text-slate-800">{l.user_name} <span className="text-slate-400">({l.user_role})</span></td>
                  <td className="px-5 py-2.5 font-mono text-medical-700">{l.action}</td>
                  <td className="px-5 py-2.5 text-slate-600">{l.resource_type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
