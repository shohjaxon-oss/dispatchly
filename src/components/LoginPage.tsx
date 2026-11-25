import { useState } from 'react';
import { Moon, Sun, ShieldAlert, Lock } from 'lucide-react';
import { BrandLogo } from './BrandLogo';
import { IS_DEMO_MODE } from '../lib/env';

interface Props {
  onLogin: (email: string) => void;
  darkMode: boolean;
  onToggleDarkMode: () => void;
}

export function LoginPage({ onLogin, darkMode, onToggleDarkMode }: Props) {
  const [email, setEmail] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!IS_DEMO_MODE) return;
    onLogin(email.trim() || 'demo@yolbars.local');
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

          {!IS_DEMO_MODE ? (
            <div
              data-testid="auth-not-connected"
              className="mt-8 rounded-2xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/30 p-5 space-y-3"
            >
              <div className="flex items-center gap-2 text-amber-900 dark:text-amber-200 font-bold text-sm">
                <Lock size={16} aria-hidden="true" />
                <span>Sign-in not connected yet</span>
              </div>
              <p className="text-xs text-amber-800 dark:text-amber-300 leading-relaxed">
                Real authentication (JWT, MFA, and tenant RBAC) is scheduled for Steps 02–03. Fake client-side sign-in has been removed.
              </p>
              <div className="space-y-2 pt-1 opacity-60 pointer-events-none select-none">
                <input
                  type="email"
                  disabled
                  placeholder="Work email (not connected yet)"
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 px-4 py-2.5 text-xs bg-white dark:bg-slate-900"
                />
                <button
                  type="button"
                  disabled
                  className="w-full rounded-xl py-2.5 px-4 text-xs font-semibold bg-slate-300 dark:bg-slate-700 text-slate-600 dark:text-slate-300"
                >
                  Sign-in unavailable until backend Step 02–03
                </button>
              </div>
            </div>
          ) : (
            <>
              <div className="mt-6 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 flex items-center gap-2">
                <ShieldAlert size={15} className="shrink-0" aria-hidden="true" />
                <span>Demo mode is active. This signs into a local simulated workspace only.</span>
              </div>

              <form onSubmit={handleSubmit} className="mt-4 space-y-3">
                <div>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="demo@yolbars.local"
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 px-4 py-3 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 outline-none transition-colors focus:border-blue-600 bg-slate-50/50 dark:bg-slate-900"
                  />
                </div>

                <button
                  type="submit"
                  className="w-full rounded-xl py-3 px-4 text-sm font-semibold transition-all bg-[#1D68FE] hover:bg-[#1554D1] text-white"
                >
                  Enter Demo Workspace
                </button>
              </form>
            </>
          )}
        </div>

        <div className="w-full h-full min-h-[420px] rounded-3xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-8 flex flex-col justify-center">
          <div className="max-w-md mx-auto space-y-4">
            <span className="inline-block px-2.5 py-1 rounded-full bg-blue-50 dark:bg-blue-950/60 text-[#1D68FE] text-[11px] font-bold uppercase tracking-wider">
              Platform Status
            </span>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">
              Truth-First Build Baseline (Step 01)
            </h2>
            <ul className="space-y-2.5 text-xs text-slate-600 dark:text-slate-300">
              <li className="flex items-start gap-2">
                <span className="font-bold text-slate-900 dark:text-white">Steps 02–03:</span>
                <span>FastAPI + PostgreSQL backend, JWT/MFA auth, tenant isolation, real load CRUD.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="font-bold text-slate-900 dark:text-white">Steps 04–05:</span>
                <span>Inbound email pipeline &amp; structured LLM extraction with golden-set evals.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="font-bold text-slate-900 dark:text-white">Steps 06–07:</span>
                <span>Official FMCSA verification with provenance &amp; Telegram driver bot.</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
