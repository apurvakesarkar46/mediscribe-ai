import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  Bot,
  Loader2,
  Plus,
  Send,
  Trash2,
  FileText,
  User,
} from 'lucide-react';
import { api, getApiError } from '../services/api';
import { ChatConversation, ChatMessage, Consultation, Patient } from '../types';
import { useToast } from '../context/ToastContext';
import { MarkdownLite } from '../components/MarkdownLite';

const SUGGESTED_PROMPTS = [
  'Summarize the SOAP note for this consultation',
  'What allergies are documented for this patient?',
  'List all documented medications and dosages',
  'What symptoms and negations were extracted?',
  'Explain the OPD workflow in MediScribe AI',
];

export const ChatbotPage: React.FC = () => {
  const { showToast } = useToast();
  const [conversations, setConversations] = useState<ChatConversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [consultations, setConsultations] = useState<Consultation[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [selectedConsultId, setSelectedConsultId] = useState('');
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [disclaimer, setDisclaimer] = useState(
    'Clinical documentation assistant only — not a substitute for professional medical judgment. Verify all details against the patient record.'
  );
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadConversations = async () => {
    const res = await api.get<ChatConversation[]>('/chat/conversations');
    setConversations(res.data);
  };

  useEffect(() => {
    loadConversations();
    api.get<Patient[]>('/patients').then((r) => setPatients(r.data));
    api.get<Consultation[]>('/consultations').then((r) => setConsultations(r.data));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const openConversation = async (convId: string) => {
    try {
      const res = await api.get<ChatConversation>(`/chat/conversations/${convId}`);
      setActiveId(res.data.id);
      setMessages(res.data.messages || []);
      setSelectedPatientId(res.data.patient_id || '');
      setSelectedConsultId(res.data.consultation_id || '');
    } catch (err) {
      showToast(getApiError(err), 'error');
    }
  };

  const startNewChat = () => {
    setActiveId(null);
    setMessages([]);
  };

  const deleteConversation = async (convId: string) => {
    try {
      await api.delete(`/chat/conversations/${convId}`);
      if (activeId === convId) startNewChat();
      await loadConversations();
      showToast('Chat deleted.', 'info');
    } catch (err) {
      showToast(getApiError(err), 'error');
    }
  };

  const handleSend = async (promptText?: string) => {
    const msg = (promptText ?? input).trim();
    if (!msg || sending) return;
    setInput('');
    setSending(true);
    try {
      const res = await api.post('/chat', {
        message: msg,
        conversation_id: activeId || undefined,
        patient_id: selectedPatientId || undefined,
        consultation_id: selectedConsultId || undefined,
      });
      setActiveId(res.data.conversation_id);
      setDisclaimer(res.data.disclaimer);
      setMessages((prev) => [...prev, res.data.user_message, res.data.assistant_message]);
      await loadConversations();
    } catch (err) {
      showToast(getApiError(err, 'Unable to send message.'), 'error');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">AI Clinical Chatbot Assistant</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Attach a patient or consultation to ask grounded questions about allergies, medications, entities, or SOAP drafts
          </p>
        </div>
        <button onClick={startNewChat} className="ms-btn-primary">
          <Plus className="h-4 w-4" />
          New Chat
        </button>
      </div>

      <div className="grid lg:grid-cols-12 gap-5 h-[calc(100vh-220px)] min-h-[560px]">
        {/* History sidebar */}
        <div className="lg:col-span-3 ms-card flex flex-col overflow-hidden">
          <div className="border-b border-slate-100 px-4 py-3 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Conversations ({conversations.length})
          </div>
          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {conversations.length === 0 ? (
              <p className="p-4 text-center text-xs text-slate-400">No chat history yet.</p>
            ) : (
              conversations.map((c) => (
                <div
                  key={c.id}
                  className={`group flex items-center justify-between gap-2 rounded-xl px-3 py-2.5 text-sm cursor-pointer transition ${
                    activeId === c.id ? 'bg-medical-50 text-medical-800 font-medium' : 'text-slate-600 hover:bg-slate-50'
                  }`}
                  onClick={() => openConversation(c.id)}
                >
                  <span className="truncate flex-1 text-xs">{c.title}</span>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteConversation(c.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-rose-600 p-0.5"
                    aria-label="Delete conversation"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Main Chat Panel */}
        <div className="lg:col-span-9 ms-card flex flex-col overflow-hidden">
          {/* Context selector bar */}
          <div className="flex flex-col sm:flex-row gap-3 border-b border-slate-100 bg-slate-50/70 px-4 py-3">
            <div className="flex-1">
              <label className="block text-[10px] font-semibold uppercase tracking-wide text-slate-500 mb-1">
                Attach Patient Context (Optional)
              </label>
              <select
                className="ms-input !py-1.5 text-xs"
                value={selectedPatientId}
                onChange={(e) => setSelectedPatientId(e.target.value)}
              >
                <option value="">No specific patient</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.full_name} ({p.patient_code})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex-1">
              <label className="block text-[10px] font-semibold uppercase tracking-wide text-slate-500 mb-1">
                Attach Consultation Context (Optional)
              </label>
              <select
                className="ms-input !py-1.5 text-xs"
                value={selectedConsultId}
                onChange={(e) => {
                  setSelectedConsultId(e.target.value);
                  const found = consultations.find((c) => c.id === e.target.value);
                  if (found) setSelectedPatientId(found.patient_id);
                }}
              >
                <option value="">No specific consultation</option>
                {consultations.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.consultation_code} — {c.patient_name} ({c.primary_language.toUpperCase()})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Disclaimer */}
          <div className="flex items-center gap-2 border-b border-amber-100 bg-amber-50/90 px-4 py-2 text-xs text-amber-800">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
            <span>{disclaimer}</span>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4 bg-[#F9FBFD]">
            {messages.length === 0 && (
              <div className="max-w-xl mx-auto text-center space-y-5 pt-8">
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-medical-50 text-medical-600">
                  <Bot className="h-6 w-6" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-slate-900">How can I help with your OPD documentation?</h2>
                  <p className="text-sm text-slate-500 mt-1">
                    Select a patient or consultation above for chart-grounded answers, or ask a general workflow question.
                  </p>
                </div>
                <div className="flex flex-wrap justify-center gap-2">
                  {SUGGESTED_PROMPTS.map((q) => (
                    <button
                      key={q}
                      onClick={() => handleSend(q)}
                      className="rounded-full border border-medical-200 bg-white px-3.5 py-2 text-xs font-medium text-medical-700 hover:bg-medical-50 shadow-sm transition"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m) => (
              <div key={m.id} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                {m.role === 'assistant' && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-medical-600 text-white">
                    <Bot className="h-4 w-4" />
                  </div>
                )}
                <div
                  className={`max-w-[78%] rounded-2xl px-4 py-3 shadow-sm ${
                    m.role === 'user'
                      ? 'bg-medical-600 text-white rounded-br-sm'
                      : 'bg-white border border-slate-200 text-slate-800 rounded-bl-sm'
                  }`}
                >
                  {m.role === 'assistant' ? <MarkdownLite content={m.content} /> : <p className="text-sm">{m.content}</p>}

                  {m.role === 'assistant' && m.sources_json && m.sources_json.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-slate-100 pt-2">
                      {m.sources_json.map((s, idx) => (
                        <span key={idx} className="inline-flex items-center gap-1 rounded-md bg-medical-50 px-2 py-0.5 text-[10px] font-medium text-medical-700">
                          <FileText className="h-3 w-3" /> {s.label}
                        </span>
                      ))}
                    </div>
                  )}
                  {m.role === 'assistant' && m.provider && (
                    <div className="mt-1 text-[10px] text-slate-400">Engine: {m.provider}</div>
                  )}
                </div>
                {m.role === 'user' && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-slate-600">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))}

            {sending && (
              <div className="flex items-center gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-medical-600 text-white">
                  <Bot className="h-4 w-4" />
                </div>
                <div className="flex items-center gap-2 rounded-2xl bg-white border border-slate-200 px-4 py-2.5 text-sm text-slate-500">
                  <Loader2 className="h-4 w-4 animate-spin text-medical-600" />
                  Reviewing clinical context…
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex items-center gap-2.5 border-t border-slate-200 bg-white p-3.5"
          >
            <input
              type="text"
              className="ms-input flex-1"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about allergies, medications, SOAP summary, entities, or workflow…"
            />
            <button type="submit" disabled={!input.trim() || sending} className="ms-btn-primary">
              <Send className="h-4 w-4" />
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
