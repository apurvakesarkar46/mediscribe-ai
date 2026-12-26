import React from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Bot,
  FileText,
  Languages,
  Mic,
  ShieldCheck,
  Sparkles,
  CheckCircle2,
} from 'lucide-react';

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-slate-100 bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-medical-600 text-white">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight">MediScribe AI</span>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/login" className="text-sm font-medium text-slate-600 hover:text-slate-900 px-3 py-2">
              Sign In
            </Link>
            <Link to="/register" className="ms-btn-primary !py-2">
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-6xl px-4 sm:px-6 pt-16 pb-20 lg:pt-24 lg:pb-24">
        <div className="grid lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-7 space-y-6">
            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-slate-900 leading-[1.12]">
              Turn multilingual OPD consultations into verified SOAP notes.
            </h1>
            <p className="text-lg text-slate-600 leading-relaxed max-w-2xl">
              MediScribe AI combines speech recognition, medical NLP with negation and temporality
              detection, grounded SOAP documentation, an integrated clinical chatbot assistant, and
              auditable PDF reports for English, Hindi, and Kannada consultations.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link to="/login" className="ms-btn-primary !px-6 !py-3 text-base">
                Open Doctor Portal
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/register" className="ms-btn-secondary !px-6 !py-3 text-base">
                Register Doctor Account
              </Link>
            </div>
            <div className="flex flex-wrap gap-x-6 gap-y-2 pt-3 text-sm text-slate-500">
              <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-600" /> English, Hindi &amp; Kannada</span>
              <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-600" /> Doctor-in-the-loop approval</span>
              <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-600" /> AI Chatbot Assistant</span>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-3xl border border-slate-200 bg-[#F6F9FC] p-6 shadow-soft space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200/80 pb-3">
                <span className="text-xs font-semibold uppercase tracking-wider text-medical-700">Live SOAP Preview</span>
                <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">Draft — Verify</span>
              </div>
              <div className="space-y-3 text-sm">
                <div className="rounded-xl bg-white p-3.5 border border-slate-100">
                  <div className="text-xs font-semibold text-medical-600 mb-1">S — SUBJECTIVE</div>
                  <p className="text-slate-700">Fever for 3 days, headache since yesterday. Explicitly denies diabetes or asthma.</p>
                </div>
                <div className="rounded-xl bg-white p-3.5 border border-slate-100">
                  <div className="text-xs font-semibold text-medical-600 mb-1">O — OBJECTIVE</div>
                  <p className="text-slate-700">BP: 118/76 mmHg · Temp: 100.4°F · Pulse: 84 bpm.</p>
                </div>
                <div className="rounded-xl bg-white p-3.5 border border-slate-100">
                  <div className="text-xs font-semibold text-medical-600 mb-1">P — PLAN</div>
                  <p className="text-slate-700">Paracetamol 500 mg twice daily after food for 3 days. Rest &amp; hydration. Follow up in 3 days.</p>
                </div>
              </div>
              <div className="flex items-center gap-2 rounded-xl bg-medical-50 px-3.5 py-2.5 text-xs font-medium text-medical-800">
                <Bot className="h-4 w-4 shrink-0" />
                Assistant ready to summarize allergies, meds, and history.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section className="border-t border-slate-100 bg-[#F6F9FC] py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="max-w-xl mb-12">
            <h2 className="text-3xl font-bold tracking-tight text-slate-900">End-to-end OPD documentation workflow</h2>
            <p className="mt-2 text-slate-600">Every step from patient consent to signed-off PDF export is connected to real APIs and audited in the database.</p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              { icon: Mic, title: 'Browser Recording & Upload', desc: 'Record directly with pause/resume/playback or upload WAV, MP3, M4A, and WebM with strict header validation.' },
              { icon: Languages, title: 'Multilingual Transcription', desc: 'English, Hindi, and Kannada ASR via Whisper/faster-whisper with timestamps, confidence flags, and speaker labels.' },
              { icon: Sparkles, title: 'Medical NLP Pipeline', desc: 'Extracts 11 clinical entity types with negation, temporality, uncertainty, duration, dosage, and vitals.' },
              { icon: FileText, title: 'Grounded SOAP Editor & PDF', desc: 'Pydantic-validated SOAP drafting, version comparison, doctor approval workflow, and ReportLab PDF reports.' },
              { icon: Bot, title: 'Clinical AI Chatbot', desc: 'Ask questions across an attached patient chart, allergies, medications, SOAP draft, or OPD documentation guides.' },
              { icon: ShieldCheck, title: 'Security & Audit Trail', desc: 'Argon2/bcrypt hashing, JWT refresh tokens, RBAC roles, login throttling, consent logs, and PHI-redacted logs.' },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="ms-card p-6 hover:shadow-soft transition">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-medical-50 text-medical-600 mb-4">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold text-slate-900">{f.title}</h3>
                  <p className="mt-2 text-sm text-slate-600 leading-relaxed">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-white py-8">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
          <span>MediScribe AI — Clinical Documentation Support Tool (Synthetic Demo Data Only)</span>
          <span>MIT License · Not for autonomous clinical diagnosis or treatment</span>
        </div>
      </footer>
    </div>
  );
};
