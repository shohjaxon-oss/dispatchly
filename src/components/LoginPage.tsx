import { useState } from 'react';
import { Moon, Sun, Sparkles, Check, Paperclip } from 'lucide-react';
import { NumeoLogo } from './NumeoLogo';

interface Props {
  onLogin: (email: string) => void;
  darkMode: boolean;
  onToggleDarkMode: () => void;
}

export function LoginPage({ onLogin, darkMode, onToggleDarkMode }: Props) {
  const [email, setEmail] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onLogin(email.trim() || 'iamshokhjaxon@gmail.com');
  };

  const handleOAuthLogin = (provider: string) => {
    onLogin(provider === 'google' ? 'iamshokhjaxon@gmail.com' : 'shokhjaxon@outlook.com');
  };

  return (
    <div className="min-h-screen bg-white text-slate-900 flex flex-col font-sans">
      {/* Top Navigation */}
      <header className="w-full flex items-center justify-between px-8 py-5 border-b border-transparent">
        <NumeoLogo size="md" />

        <button
          onClick={onToggleDarkMode}
          className="p-2 text-slate-500 hover:text-slate-800 rounded-full hover:bg-slate-100 transition-colors"
          title="Toggle theme"
        >
          {darkMode ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </header>

      {/* Main Split Grid */}
      <div className="flex-1 max-w-[1440px] w-full mx-auto grid grid-cols-1 lg:grid-cols-2 gap-8 px-6 lg:px-12 py-6 items-center">
        {/* Left Column: Login Form */}
        <div className="max-w-md w-full mx-auto flex flex-col justify-center">
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 leading-[1.2]">
            Numeo Spot — Everything you need to move freight faster
          </h1>

          <p className="mt-4 text-sm text-slate-500 leading-relaxed">
            Stop jumping between websites. We find the loads, talk to the brokers, and lock in your bookings for you
          </p>

          {/* Social Auth Buttons */}
          <div className="mt-8 grid grid-cols-2 gap-3">
            <button
              onClick={() => handleOAuthLogin('google')}
              className="flex items-center justify-center gap-2.5 py-3 px-4 rounded-xl border border-slate-200 bg-slate-50/70 hover:bg-slate-100 text-xs font-semibold text-slate-800 transition-colors"
            >
              <svg className="w-4 h-4 shrink-0" viewBox="0 0 24 24">
                <path
                  fill="#4285F4"
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                />
                <path
                  fill="#34A853"
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
                />
                <path
                  fill="#EA4335"
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
                />
              </svg>
              <span>Continue with Google</span>
            </button>

            <button
              onClick={() => handleOAuthLogin('microsoft')}
              className="flex items-center justify-center gap-2.5 py-3 px-4 rounded-xl border border-slate-200 bg-slate-50/70 hover:bg-slate-100 text-xs font-semibold text-slate-800 transition-colors"
            >
              <svg className="w-4 h-4 shrink-0" viewBox="0 0 23 23">
                <path fill="#f35325" d="M1 1h10v10H1z" />
                <path fill="#81bc06" d="M12 1h10v10H12z" />
                <path fill="#05a6f0" d="M1 12h10v10H1z" />
                <path fill="#ffba08" d="M12 12h10v10H12z" />
              </svg>
              <span>Continue with Microsoft</span>
            </button>
          </div>

          {/* Divider */}
          <div className="relative my-6 flex items-center justify-center">
            <div className="w-full border-t border-slate-200" />
            <span className="absolute bg-white px-3 text-xs font-medium text-slate-400">
              OR
            </span>
          </div>

          {/* Email Login Form */}
          <form onSubmit={handleSubmit} className="space-y-3">
            <div>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="company email@email.com"
                className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 outline-none transition-colors focus:border-blue-600 focus:bg-white bg-slate-50/50"
              />
            </div>

            <button
              type="submit"
              className="w-full rounded-xl py-3 px-4 text-sm font-semibold transition-all bg-blue-600 hover:bg-blue-700 text-white shadow-sm"
            >
              Continue
            </button>
          </form>

          <p className="mt-8 text-center text-xs text-slate-400">
            By continuing, you agree to the{' '}
            <a href="#" className="text-blue-600 hover:underline">
              Terms of Service
            </a>{' '}
            and{' '}
            <a href="#" className="text-blue-600 hover:underline">
              Privacy Policy
            </a>
          </p>
        </div>

        {/* Right Column: Numeo Spot Interactive Preview Container (Exact replica of Image 1) */}
        <div className="w-full h-full min-h-[580px] rounded-3xl bg-[#E8EDF7] p-6 lg:p-8 flex flex-col justify-center items-center relative overflow-hidden select-none">
          {/* Extension Window Card */}
          <div className="w-full max-w-[420px] rounded-2xl bg-white shadow-xl border border-slate-200/80 p-4 space-y-3 relative z-10">
            {/* Header */}
            <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
              <div className="flex items-center gap-1.5">
                <div className="w-5 h-5 rounded-full bg-blue-600 flex items-center justify-center text-[10px] font-bold text-white">
                  n
                </div>
                <span className="text-xs font-bold text-slate-800">Numeo Spot</span>
              </div>
              <div className="flex items-center gap-2 text-slate-400 text-xs">
                <span className="hover:text-slate-600 cursor-pointer">⤢</span>
                <span className="hover:text-slate-600 cursor-pointer">✕</span>
              </div>
            </div>

            {/* Tabs */}
            <div className="flex items-center justify-between text-xs font-medium border-b border-slate-100 pb-2">
              <div className="flex items-center gap-3">
                <span className="text-blue-600 font-semibold flex items-center gap-1">
                  Email
                  <span className="bg-blue-600 text-white rounded-full text-[10px] px-1.5 py-0.2">
                    5
                  </span>
                </span>
                <span className="text-slate-400 hover:text-slate-600 cursor-pointer">Smart Filters</span>
                <span className="text-slate-400 hover:text-slate-600 cursor-pointer">Recent Bookings</span>
              </div>
              <div className="flex items-center gap-2 text-slate-400">
                <span className="cursor-pointer hover:text-slate-600">↻</span>
                <span className="cursor-pointer hover:text-slate-600">🔍</span>
              </div>
            </div>

            {/* Filter Pills */}
            <div className="flex gap-1.5 text-[11px]">
              <span className="bg-blue-600 text-white font-medium px-2.5 py-0.5 rounded-full cursor-pointer">
                Today
              </span>
              <span className="text-slate-500 hover:bg-slate-100 px-2.5 py-0.5 rounded-full cursor-pointer">
                Previous days
              </span>
            </div>

            {/* Load Item Card 1 (Highlighted accepted load) */}
            <div className="rounded-xl border-2 border-blue-500/80 bg-white p-3 space-y-2 shadow-sm">
              <div className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-1.5 font-bold text-slate-900">
                  <span className="w-3.5 h-3.5 rounded border border-slate-300 inline-block" />
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block" />
                  <span>Boston, VA — Caledonia, TX (2)</span>
                  <Paperclip size={11} className="text-slate-400" />
                </div>
                <span className="text-[11px] text-slate-400 font-normal">12:43</span>
              </div>

              <div className="flex items-center gap-2 text-xs">
                <span className="font-semibold text-slate-700">832 mi</span>
                <span className="bg-emerald-50 text-emerald-700 font-semibold px-2 py-0.5 rounded-md flex items-center gap-1 text-[11px]">
                  <Check size={11} /> Your rate is accepted
                </span>
              </div>

              <div className="text-[11px] text-slate-500">
                To: Blue Horizon Brokerage
              </div>

              <div className="flex items-center justify-between text-[11px] text-slate-500 pt-1">
                <span className="flex items-center gap-1">
                  <Sparkles size={11} className="text-blue-600" />
                  AI found details
                </span>
                <span className="font-bold text-slate-800">100%</span>
                <div className="w-28 h-1.5 rounded-full bg-slate-100 overflow-hidden">
                  <div className="w-full h-full bg-emerald-500 rounded-full" />
                </div>
              </div>
            </div>

            {/* Second Load Card */}
            <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-2.5 space-y-1 text-xs opacity-70">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 font-medium text-slate-800">
                  <span className="w-3.5 h-3.5 rounded border border-slate-300 inline-block" />
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block" />
                  <span>Chicago IL — Milwaukee, WI</span>
                  <Paperclip size={11} className="text-slate-400" />
                </div>
                <span className="text-[11px] text-slate-400">12:43</span>
              </div>
              <div className="flex items-center gap-2 text-[11px]">
                <span>832 mi</span>
                <span className="text-emerald-700 font-medium">✔ Your rate is accepted</span>
              </div>
            </div>
          </div>

          {/* Lower Preview Drawer: Load Details */}
          <div className="w-full max-w-[360px] rounded-xl bg-white shadow-lg border border-slate-200 p-3.5 mt-3 space-y-2 text-xs relative z-10">
            <div className="flex items-center justify-between border-b border-slate-100 pb-2">
              <span className="font-bold text-slate-800 flex items-center gap-1.5">
                📦 Load Details
              </span>
              <span className="text-emerald-700 font-semibold text-[11px] flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" /> 5/5 found
              </span>
            </div>

            <div className="grid grid-cols-2 gap-1.5 text-[11px]">
              <div>
                <span className="text-slate-400">Rate:</span>
                <span className="ml-1 font-bold text-slate-900">$3,000 (RPM $2.1)</span>
              </div>
              <div>
                <span className="text-slate-400">Pickup:</span>
                <span className="ml-1 font-medium text-slate-700">Aug 21 - 14:00</span>
              </div>
              <div className="col-span-2">
                <span className="text-slate-400">Delivery:</span>
                <span className="ml-1 font-medium text-slate-700">Aug 21 (Mon), 19:00-21:00</span>
              </div>
              <div className="col-span-2">
                <span className="text-slate-400">Commodity:</span>
                <span className="ml-1 font-medium text-slate-700">Consumer goods</span>
              </div>
              <div className="col-span-2 text-[10px] text-slate-500 bg-slate-50 p-1.5 rounded">
                Notes: Commodity is finished lumber. 53 Dry Van, 44 klbs. Pickup appointment required.
              </div>
            </div>
          </div>

          {/* Floating Blue Chat Widget */}
          <div className="absolute bottom-6 right-6 w-11 h-11 rounded-full bg-blue-600 text-white flex items-center justify-center shadow-lg cursor-pointer hover:bg-blue-700 transition-colors">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
            </svg>
            <span className="absolute top-0 right-0 w-3 h-3 rounded-full bg-red-500 border-2 border-white" />
          </div>
        </div>
      </div>
    </div>
  );
}
