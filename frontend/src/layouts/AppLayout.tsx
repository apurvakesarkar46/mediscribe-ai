import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bot,
  ClipboardPlus,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  ShieldCheck,
  Stethoscope,
  UserCircle2,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ChatbotWidget } from '../components/ChatbotWidget';

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/patients', label: 'Patients', icon: Users },
    { to: '/consultations', label: 'Consultations', icon: Stethoscope },
    { to: '/consultations/new', label: 'New OPD Visit', icon: ClipboardPlus },
    { to: '/chatbot', label: 'AI Chatbot', icon: Bot },
    { to: '/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/profile', label: 'Doctor Profile', icon: UserCircle2 },
  ];

  if (user?.role === 'administrator') {
    navItems.push({ to: '/admin', label: 'Administration', icon: ShieldCheck });
  }

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex bg-[#F6F9FC]">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-white border-r border-slate-200 transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-100 px-5">
          <Link to="/dashboard" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-medical-600 text-white shadow-sm">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-bold text-slate-900 leading-none">MediScribe AI</div>
              <div className="text-[11px] font-medium text-medical-600 mt-0.5">Clinical Intelligence</div>
            </div>
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden rounded-lg p-1 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/consultations'}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? 'bg-medical-50 text-medical-700'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-100 p-4">
          <div className="rounded-xl bg-medical-50/70 border border-medical-100 p-3 mb-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-medical-800">
              <Mic className="h-3.5 w-3.5" />
              Multilingual ASR
            </div>
            <p className="mt-1 text-[11px] text-slate-600">English · Hindi · Kannada</p>
          </div>
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-slate-900">{user?.full_name}</div>
              <div className="truncate text-xs text-slate-500 capitalize">{user?.role?.replace('_', ' ')}</div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign out"
              className="rounded-lg p-2 text-slate-500 hover:bg-rose-50 hover:text-rose-600 transition"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 backdrop-blur px-4 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded-lg p-2 text-slate-600 hover:bg-slate-100"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-amber-800 bg-amber-50 border border-amber-200/80 rounded-full px-3 py-1 font-medium">
              Clinical verification required before approving AI-generated notes
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Link to="/chatbot" className="ms-btn-secondary !py-1.5 !px-3 text-xs">
              <Bot className="h-3.5 w-3.5 text-medical-600" />
              Ask Assistant
            </Link>
            <Link to="/consultations/new" className="ms-btn-primary !py-1.5 !px-3 text-xs">
              <ClipboardPlus className="h-3.5 w-3.5" />
              New Consultation
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>

      <ChatbotWidget />
    </div>
  );
};
