import React from 'react';

const STATUS_STYLES: Record<string, string> = {
  approved: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  pending_review: 'bg-amber-50 text-amber-700 border-amber-200',
  draft: 'bg-slate-100 text-slate-700 border-slate-200',
  documentation_generated: 'bg-sky-50 text-sky-700 border-sky-200',
  transcription_completed: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  uploaded: 'bg-blue-50 text-blue-700 border-blue-200',
  processing: 'bg-blue-50 text-blue-700 border-blue-200',
  created: 'bg-slate-50 text-slate-600 border-slate-200',
  rejected: 'bg-rose-50 text-rose-700 border-rose-200',
  failed: 'bg-rose-50 text-rose-700 border-rose-200',
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const key = (status || 'created').toLowerCase();
  const cls = STATUS_STYLES[key] || STATUS_STYLES.created;
  const label = key.replace(/_/g, ' ');
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${cls}`}>
      {label}
    </span>
  );
};

export const LanguageBadge: React.FC<{ code: string }> = ({ code }) => {
  const map: Record<string, string> = {
    en: 'English',
    hi: 'Hindi',
    kn: 'Kannada',
    auto: 'Auto',
  };
  return (
    <span className="inline-flex items-center rounded-md bg-medical-50 px-2 py-0.5 text-xs font-medium text-medical-700 border border-medical-100">
      {map[code?.toLowerCase()] || code?.toUpperCase() || 'EN'}
    </span>
  );
};
