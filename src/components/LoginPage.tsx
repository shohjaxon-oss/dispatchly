import React, { useState } from 'react';
import { Moon, Sun, Lock, LogIn, UserPlus } from 'lucide-react';
import { BrandLogo } from './BrandLogo';
import { useAuth } from '../context/AuthContext';
import { toast } from 'sonner';

interface Props {
  onLogin?: (email: string) => void;
  darkMode: boolean;
  onToggleDarkMode: () => void;
}

export function LoginPage({ onLogin, darkMode, onToggleDarkMode }: Props) {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [orgName, setOrgName] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
        toast.success('Signed in successfully');
        if (onLogin) onLogin(email);
      } else {
        await register(email, password, fullName, orgName);
        toast.success('Organization registered successfully');
        if (onLogin) onLogin(email);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Authentication failed';
      toast.error(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex-1 bg-white dark:bg-[#0B0F17] text-slate-900 dark:text-slate-100 flex flex-col font-sans">
      <header className="w-full flex items-center justify-between px-8 py-5 border-b border-transparent">
        <BrandLogo size="md" />

        <button
          onClick={onToggleDarkMode}
          className="p-2 text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          title="Toggle theme"
          aria-label="Toggle theme"
        >
          {darkMode ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </header>

      <div className="flex-1 max-w-[1440px] w-full mx-auto grid grid-cols-1 lg:grid-cols-2 gap-8 px-6 lg:px-12 py-6 items-center">
        <div className="max-w-md w-full mx-auto flex flex-col justify-center">
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 dark:text-white leading-[1.2]">
            YOLBARS — US Freight Dispatch Workstation
          </h1>

          <p className="mt-4 text-sm text-slate-500 dark:text-slate-400 leading-relaxed">
            AI-assisted freight intake, broker verification, and driver coordination for US-freight dispatch teams.
          </p>

          <div
            data-testid="auth-not-connected"
            className="mt-6 rounded-2xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/30 p-4 space-y-2"
          >
            <div className="flex items-center gap-2 text-amber-900 dark:text-amber-200 font-bold text-xs">
              <Lock size={14} aria-hidden="true" />
              <span>Sign-in not connected yet</span>
            </div>
            <p className="text-[11px] text-amber-800 dark:text-amber-300 leading-relaxed">
              Step 02–03 FastAPI backend on localhost:8000. Connect your server to authenticate live.
            </p>
          </div>

          <div className="mt-6 flex border-b border-slate-200 dark:border-slate-800 text-sm font-semibold">
            <button
              onClick={() => setMode('login')}
              className={`pb-2 mr-6 flex items-center gap-1.5 transition-colors ${
                mode === 'login'
                  ? 'border-b-2 border-blue-600 text-blue-600 dark:text-blue-400'
                  : 'text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              <LogIn size={15} />
              Sign In
            </button>
            <button
              onClick={() => setMode('register')}
              className={`pb-2 flex items-center gap-1.5 transition-colors ${
                mode === 'register'
                  ? 'border-b-2 border-blue-600 text-blue-600 dark:text-blue-400'
                  : 'text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              <UserPlus size={15} />
              Register Org
            </button>
          </div>

          <form onSubmit={handleSubmit} className="mt-4 space-y-3">
            {mode === 'register' && (
              <>
                <div>
                  <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                    Full Name
                  </label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Alisher Navoiy"
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm bg-slate-50/50 dark:bg-slate-900 text-slate-900 dark:text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                    Organization Name
                  </label>
                  <input
                    type="text"
                    required
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    placeholder="Samarkand Freight Logistics"
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm bg-slate-50/50 dark:bg-slate-900 text-slate-900 dark:text-white"
                  />
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Work Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="dispatcher@yolbars.local"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm bg-slate-50/50 dark:bg-slate-900 text-slate-900 dark:text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm bg-slate-50/50 dark:bg-slate-900 text-slate-900 dark:text-white"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl py-2.5 px-4 text-sm font-semibold transition-all bg-[#1D68FE] hover:bg-[#1554D1] text-white disabled:opacity-50 mt-2"
            >
              {submitting ? 'Authenticating...' : mode === 'login' ? 'Sign In' : 'Create Organization'}
            </button>
          </form>
        </div>

        <div className="w-full h-full min-h-[420px] rounded-3xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-8 flex flex-col justify-center">
          <div className="max-w-md mx-auto space-y-4">
            <span className="inline-block px-2.5 py-1 rounded-full bg-blue-50 dark:bg-blue-950/60 text-[#1D68FE] text-[11px] font-bold uppercase tracking-wider">
              Platform Status
            </span>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">
              Domain Model &amp; Live API (Step 03)
            </h2>
            <ul className="space-y-2.5 text-xs text-slate-600 dark:text-slate-300">
              <li className="flex items-start gap-2">
                <span className="font-bold text-slate-900 dark:text-white">Live Backend:</span>
                <span>FastAPI + PostgreSQL, 10 tenant-isolated domain tables, state machine transitions.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="font-bold text-slate-900 dark:text-white">Real Auth:</span>
                <span>JWT access &amp; refresh token flow, RFC 6238 TOTP MFA, RBAC permissions.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="font-bold text-slate-900 dark:text-white">Zero Fake Data:</span>
                <span>Removed all mock data from localStorage; all data backed by REST API.</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
