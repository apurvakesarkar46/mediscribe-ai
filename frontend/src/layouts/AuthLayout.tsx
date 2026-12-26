import React from 'react';
import { Link } from 'react-router-dom';
import { Activity, ShieldCheck, Languages, FileCheck2 } from 'lucide-react';

export const AuthLayout: React.FC<{
  title: string;
  subtitle: string;
  children: React.ReactNode;
}> = ({ title, subtitle, children }) => (
  <div className="min-h-screen grid lg:grid-cols-2 bg-[#F6F9FC]">
    {/* Left brand panel */}
    <div className="hidden lg:flex flex-col justify-between bg-medical-900 text-white p-12 relative overflow-hidden">
      <div className="absolute -top-24 -right-24 h-72 w-72 rounded-full bg-medical-600/30 blur-3xl" />
      <div className="absolute -bottom-24 -left-24 h-72 w-72 rounded-full bg-sky-500/20 blur-3xl" />

      <Link to="/" className="relative flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-medical-600 text-white">
          <Activity className="h-5 w-5" />
        </div>
        <div>
          <div className="text-lg font-bold tracking-tight">MediScribe AI</div>
          <div className="text-xs text-blue-200">OPD Clinical Documentation Platform</div>
        </div>
      </Link>

      <div className="relative space-y-6 max-w-md">
        <h2 className="text-3xl font-bold leading-tight tracking-tight">
          Structured SOAP notes from multilingual OPD consultations.
        </h2>
        <p className="text-sm text-blue-100 leading-relaxed">
          Record or upload consultations in English, Hindi, or Kannada. Extract negated and temporal
          medical entities, draft grounded SOAP notes, review safely, and export clean PDF reports.
        </p>
        <div className="space-y-3 pt-2">
          <div className="flex items-center gap-3 text-sm text-blue-100">
            <Languages className="h-4 w-4 text-sky-300 shrink-0" />
            <span>English, Hindi &amp; Kannada ASR + Medical NLP</span>
          </div>
          <div className="flex items-center gap-3 text-sm text-blue-100">
            <FileCheck2 className="h-4 w-4 text-sky-300 shrink-0" />
            <span>Doctor-in-the-loop SOAP editor &amp; audit trail</span>
          </div>
          <div className="flex items-center gap-3 text-sm text-blue-100">
            <ShieldCheck className="h-4 w-4 text-sky-300 shrink-0" />
            <span>JWT RBAC, consent records &amp; private storage</span>
          </div>
        </div>
      </div>

      <p className="relative text-xs text-blue-300">
        Clinical documentation support tool — not an autonomous diagnostic system. Synthetic demo data only.
      </p>
    </div>

    {/* Right form panel */}
    <div className="flex flex-col items-center justify-center p-6 sm:p-10">
      <div className="w-full max-w-md">
        <div className="lg:hidden flex items-center gap-2.5 mb-8 justify-center">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-medical-600 text-white">
            <Activity className="h-5 w-5" />
          </div>
          <span className="text-lg font-bold text-slate-900">MediScribe AI</span>
        </div>
        <div className="ms-card p-8">
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">{title}</h1>
          <p className="mt-1.5 text-sm text-slate-500">{subtitle}</p>
          <div className="mt-6">{children}</div>
        </div>
      </div>
    </div>
  </div>
);
