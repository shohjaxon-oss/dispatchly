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
    <div className="flex-1 bg-[var(--color-bg)] text-[var(--color-ink)] flex flex-col font-sans">
      <header className="w-full flex items-center justify-between px-8 py-5 border-b border-[var(--color-border)]">
        <BrandLogo size="md" />

        <button
          onClick={onToggleDarkMode}
          className="p-2 text-[var(--color-grey)] hover:text-[var(--color-ink)] rounded-full hover:bg-[var(--color-hover)] transition-colors"
          title="Toggle theme"
          aria-label="Toggle theme"
        >
          {darkMode ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </header>

      <div className="flex-1 max-w-[1440px] w-full mx-auto grid grid-cols-1 lg:grid-cols-2 gap-8 px-6 lg:px-12 py-6 items-center">
        <div className="max-w-md w-full mx-auto flex flex-col justify-center">
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-[var(--color-ink)] leading-[1.2]">
            DISPATCHLY — US Freight Dispatch Workstation
          </h1>

          <p className="mt-4 text-sm text-[var(--color-grey)] leading-relaxed">
            AI-assisted freight intake, broker verification, and driver coordination for US-freight dispatch teams.
          </p>

          <div
            data-testid="auth-live-status"
            className="mt-6 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-sub)] p-4 space-y-2"
          >
            <div className="flex items-center gap-2 text-[var(--color-ink)] font-bold text-xs">
              <Lock size={14} aria-hidden="true" />
              <span>Live Workspace Authentication</span>
            </div>
            <p className="text-[11px] text-[var(--color-grey)] leading-relaxed">
              Sign in or register your dispatch organization to access loads, FMCSA verification, invoicing, and driver workflows.
            </p>
          </div>

          <div className="mt-6 flex border-b border-[var(--color-border)] text-sm font-semibold">
            <button
              onClick={() => setMode('login')}
              className={`pb-2 mr-6 flex items-center gap-1.5 transition-colors ${
                mode === 'login'
                  ? 'border-b-2 border-[var(--color-ink)] text-[var(--color-ink)]'
                  : 'text-[var(--color-grey)] hover:text-[var(--color-ink)]'
              }`}
            >
              <LogIn size={15} />
              Sign In
            </button>
            <button
              onClick={() => setMode('register')}
              className={`pb-2 flex items-center gap-1.5 transition-colors ${
                mode === 'register'
                  ? 'border-b-2 border-[var(--color-ink)] text-[var(--color-ink)]'
                  : 'text-[var(--color-grey)] hover:text-[var(--color-ink)]'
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
                  <label className="block text-xs font-medium text-[var(--color-ink)] mb-1">
                    Full Name
                  </label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Alisher Navoiy"
                    className="w-full rounded-xl border border-[var(--color-border)] px-4 py-2 text-sm bg-[var(--color-bg)] text-[var(--color-ink)] outline-none focus:border-[var(--color-ink)]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[var(--color-ink)] mb-1">
                    Organization Name
                  </label>
                  <input
                    type="text"
                    required
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    placeholder="Samarkand Freight Logistics"
                    className="w-full rounded-xl border border-[var(--color-border)] px-4 py-2 text-sm bg-[var(--color-bg)] text-[var(--color-ink)] outline-none focus:border-[var(--color-ink)]"
                  />
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-medium text-[var(--color-ink)] mb-1">
                Work Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="dispatcher@dispatchly.local"
                className="w-full rounded-xl border border-[var(--color-border)] px-4 py-2 text-sm bg-[var(--color-bg)] text-[var(--color-ink)] outline-none focus:border-[var(--color-ink)]"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[var(--color-ink)] mb-1">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full rounded-xl border border-[var(--color-border)] px-4 py-2 text-sm bg-[var(--color-bg)] text-[var(--color-ink)] outline-none focus:border-[var(--color-ink)]"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl py-2.5 px-4 text-sm font-semibold transition-opacity bg-[var(--color-ink)] text-[var(--color-bg)] hover:opacity-85 disabled:opacity-50 mt-2"
            >
              {submitting ? 'Authenticating…' : mode === 'login' ? 'Sign In' : 'Create Organization'}
            </button>
          </form>
        </div>

        <div className="w-full h-full min-h-[420px] rounded-3xl bg-[var(--color-bg-sub)] border border-[var(--color-border)] p-8 flex flex-col justify-center">
          <div className="max-w-md mx-auto space-y-4">
            <span className="inline-block px-2.5 py-1 rounded-full bg-[var(--color-active)] text-[var(--color-ink)] text-[11px] font-bold uppercase tracking-wider border border-[var(--color-border)]">
              Platform Status
            </span>
            <h2 className="text-xl font-bold text-[var(--color-ink)]">
              Domain Model &amp; Live API (Step 03)
            </h2>
            <ul className="space-y-2.5 text-xs text-[var(--color-grey)]">
              <li className="flex items-start gap-2">
                <span className="font-bold text-[var(--color-ink)]">Live Backend:</span>
                <span>FastAPI + PostgreSQL, 10 tenant-isolated domain tables, state machine transitions.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="font-bold text-[var(--color-ink)]">Real Auth:</span>
                <span>JWT access &amp; refresh token flow, RFC 6238 TOTP MFA, RBAC permissions.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="font-bold text-[var(--color-ink)]">Zero Fake Data:</span>
                <span>Removed all mock data from localStorage; all data backed by REST API.</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
