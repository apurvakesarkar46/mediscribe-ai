import React, { useEffect, useRef, useState } from 'react';
import { MessageSquare, Send, X, Maximize2, Bot, AlertTriangle, Loader2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { api, getApiError } from '../services/api';
import { ChatMessage } from '../types';
import { MarkdownLite } from './MarkdownLite';

const QUICK_PROMPTS = [
  'How do I upload audio?',
  'Explain SOAP format',
  'Supported languages',
];

export const ChatbotWidget: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState('');
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, open]);

  const sendMessage = async (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg || sending) return;
    setError(null);
    setInput('');
    setSending(true);
    try {
      const res = await api.post('/chat', {
        message: msg,
        conversation_id: conversationId || undefined,
      });
      setConversationId(res.data.conversation_id);
      setMessages((prev) => [...prev, res.data.user_message, res.data.assistant_message]);
    } catch (err) {
      setError(getApiError(err, 'Failed to reach assistant.'));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="fixed bottom-5 right-5 z-50">
      {open && (
        <div className="mb-3 flex h-[500px] w-[360px] max-w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl">
          {/* Header */}
          <div className="flex items-center justify-between bg-medical-600 px-4 py-3 text-white">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/15">
                <Bot className="h-4 w-4" />
              </div>
              <div>
                <h3 className="text-sm font-semibold leading-tight">MediScribe Assistant</h3>
                <p className="text-[11px] text-blue-100">Clinical documentation helper</p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                onClick={() => {
                  setOpen(false);
                  navigate('/chatbot');
                }}
                title="Open full chatbot workspace"
                className="rounded-lg p-1.5 hover:bg-white/15 transition"
              >
                <Maximize2 className="h-4 w-4" />
              </button>
              <button
                onClick={() => setOpen(false)}
                title="Close chat"
                className="rounded-lg p-1.5 hover:bg-white/15 transition"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Disclaimer */}
          <div className="flex items-center gap-2 border-b border-amber-100 bg-amber-50 px-3 py-1.5 text-[11px] text-amber-800">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
            <span>Documentation aid only — not for autonomous diagnosis.</span>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3.5 space-y-3 bg-slate-50/60">
            {messages.length === 0 && (
              <div className="space-y-3 pt-2">
                <div className="rounded-xl bg-white border border-slate-200 p-3 text-sm text-slate-600 shadow-sm">
                  Hi! I can help you with SOAP guidelines, multilingual transcription, or navigating OPD workflows.
                  Open the full view to attach a patient or consultation record.
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {QUICK_PROMPTS.map((q) => (
                    <button
                      key={q}
                      onClick={() => sendMessage(q)}
                      className="rounded-full border border-medical-200 bg-medical-50 px-3 py-1 text-xs font-medium text-medical-700 hover:bg-medical-100 transition"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m) => (
              <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm shadow-sm ${
                    m.role === 'user'
                      ? 'bg-medical-600 text-white rounded-br-sm'
                      : 'bg-white border border-slate-200 text-slate-800 rounded-bl-sm'
                  }`}
                >
                  {m.role === 'assistant' ? <MarkdownLite content={m.content} /> : m.content}
                  {m.provider && m.role === 'assistant' && (
                    <div className="mt-1.5 text-[10px] text-slate-400">{m.provider}</div>
                  )}
                </div>
              </div>
            ))}

            {sending && (
              <div className="flex justify-start">
                <div className="flex items-center gap-2 rounded-2xl bg-white border border-slate-200 px-3.5 py-2 text-xs text-slate-500">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-medical-600" />
                  Thinking…
                </div>
              </div>
            )}
            {error && <div className="rounded-lg bg-rose-50 border border-rose-200 px-3 py-2 text-xs text-rose-700">{error}</div>}
            <div ref={bottomRef} />
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex items-center gap-2 border-t border-slate-200 bg-white p-2.5"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask MediScribe Assistant…"
              className="flex-1 rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-medical-600 focus:outline-none"
            />
            <button
              type="submit"
              disabled={!input.trim() || sending}
              className="flex h-9 w-9 items-center justify-center rounded-xl bg-medical-600 text-white hover:bg-medical-700 disabled:opacity-40 transition"
              aria-label="Send message"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      )}

      <button
        onClick={() => setOpen((v) => !v)}
        className="ml-auto flex h-13 w-13 items-center justify-center gap-2 rounded-full bg-medical-600 px-4 py-3 text-sm font-medium text-white shadow-lg shadow-medical-600/25 hover:bg-medical-700 transition"
        aria-label="Toggle Clinical AI Chatbot"
      >
        {open ? <X className="h-5 w-5" /> : <MessageSquare className="h-5 w-5" />}
        {!open && <span className="hidden sm:inline">AI Assistant</span>}
      </button>
    </div>
  );
};
