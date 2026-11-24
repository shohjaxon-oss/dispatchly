import { useState } from 'react';
import { X, Mail, ExternalLink } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onConnected: (email: string) => void;
}

export function ConnectEmailModal({ isOpen, onClose, onConnected }: Props) {
  const [customMode, setCustomMode] = useState(false);
  const [customEmail, setCustomEmail] = useState('');
  const [connecting, setConnecting] = useState(false);

  if (!isOpen) return null;

  const handleProviderConnect = (provider: string) => {
    setConnecting(true);
    setTimeout(() => {
      const email = provider === 'google'
        ? 'dispatch.ops@silkroadfreight.us'
        : 'loads@silkroadfreight.us';
      onConnected(email);
      setConnecting(false);
      onClose();
    }, 600);
  };

  const handleCustomSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!customEmail.trim()) return;
    setConnecting(true);
    setTimeout(() => {
      onConnected(customEmail.trim());
      setConnecting(false);
      onClose();
    }, 600);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4 select-none">
      <div className="w-full max-w-2xl rounded-3xl bg-white shadow-2xl overflow-hidden grid grid-cols-1 md:grid-cols-2 border border-slate-200 animate-in fade-in zoom-in-95 duration-150">
        {/* Left Column (White): Action Buttons */}
        <div className="p-8 flex flex-col justify-center space-y-4">
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900">
              Connect Email
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Choose your email provider to connect your account.
            </p>
          </div>

          {!customMode ? (
            <div className="space-y-3 pt-2">
              {/* Google Button */}
              <button
                onClick={() => handleProviderConnect('google')}
                disabled={connecting}
                className="w-full flex items-center justify-center gap-3 py-3 px-4 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold transition-colors"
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
                <span>{connecting ? 'Connecting...' : 'Enable with Google'}</span>
              </button>

              {/* Microsoft Button */}
              <button
                onClick={() => handleProviderConnect('microsoft')}
                disabled={connecting}
                className="w-full flex items-center justify-center gap-3 py-3 px-4 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold transition-colors"
              >
                <svg className="w-4 h-4 shrink-0" viewBox="0 0 23 23">
                  <path fill="#f35325" d="M1 1h10v10H1z" />
                  <path fill="#81bc06" d="M12 1h10v10H12z" />
                  <path fill="#05a6f0" d="M1 12h10v10H1z" />
                  <path fill="#ffba08" d="M12 12h10v10H12z" />
                </svg>
                <span>{connecting ? 'Connecting...' : 'Enable with Microsoft'}</span>
              </button>

              {/* OR Divider */}
              <div className="relative my-3 flex items-center justify-center">
                <div className="w-full border-t border-slate-200" />
                <span className="absolute bg-white px-3 text-[11px] font-semibold text-slate-400">
                  OR
                </span>
              </div>

              {/* Other Email Service Button */}
              <button
                onClick={() => setCustomMode(true)}
                className="w-full flex items-center justify-center gap-2.5 py-3 px-4 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-800 text-xs font-semibold transition-colors"
              >
                <Mail size={15} className="text-slate-600" />
                <span>Other email service (Yahoo, etc.)</span>
              </button>
            </div>
          ) : (
            <form onSubmit={handleCustomSubmit} className="space-y-3 pt-2">
              <div>
                <label className="text-[11px] font-semibold text-slate-600 block mb-1">
                  IMAP / Custom Email Address
                </label>
                <input
                  type="email"
                  required
                  value={customEmail}
                  onChange={(e) => setCustomEmail(e.target.value)}
                  placeholder="dispatch@yourdomain.com"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-xs text-slate-800 outline-none focus:border-blue-600"
                />
              </div>

              <div className="flex gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => setCustomMode(false)}
                  className="flex-1 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Back
                </button>
                <button
                  type="submit"
                  disabled={connecting}
                  className="flex-1 py-2 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold shadow-xs"
                >
                  {connecting ? 'Connecting...' : 'Connect'}
                </button>
              </div>
            </form>
          )}
        </div>

        {/* Right Column (Soft blue #EBF3FF): AICPA SOC Seal (Matches Image 2) */}
        <div className="bg-[#EBF3FF] p-8 flex flex-col justify-between items-center text-center relative border-l border-blue-100">
          <button
            onClick={onClose}
            className="absolute top-5 right-5 p-1.5 text-slate-400 hover:text-slate-700 rounded-full hover:bg-blue-100 transition-colors"
          >
            <X size={16} />
          </button>

          <div className="flex-1 flex flex-col items-center justify-center space-y-4 pt-4">
            {/* AICPA SOC Circular Seal (Exact replica of Image 2) */}
            <div className="w-28 h-28 rounded-full border-4 border-[#0284C7] bg-white flex flex-col items-center justify-center p-2 shadow-md">
              <span className="font-extrabold text-[#0369A1] text-xs tracking-wider">
                AICPA
              </span>
              <span className="font-extrabold text-[#0284C7] text-lg leading-tight tracking-tight">
                SOC
              </span>
              <span className="text-[7px] text-slate-400 font-semibold text-center leading-tight">
                aicpa.org/soc4so<br />Service Organizations
              </span>
            </div>

            <p className="text-xs text-slate-600 font-medium max-w-xs leading-relaxed">
              We use industry-standard encryption to keep your credentials safe
            </p>
          </div>

          <a
            href="https://numeo.ai/security"
            target="_blank"
            rel="noreferrer"
            className="text-xs font-semibold text-[#1D68FE] hover:underline flex items-center gap-1"
          >
            <span>Learn more</span>
            <ExternalLink size={12} />
          </a>
        </div>
      </div>
    </div>
  );
}
