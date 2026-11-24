import { useState } from 'react';
import { Mail, Edit2, Upload, Plus, CheckCircle2 } from 'lucide-react';

interface Props {
  onOpenConnectEmail?: () => void;
  connectedEmail?: string | null;
}

export function SettingsView({ onOpenConnectEmail, connectedEmail: initialEmail }: Props) {
  const [subTab, setSubTab] = useState('general');
  const [connectedEmail, setConnectedEmail] = useState<string | null>(initialEmail || null);
  const [isConnectModalOpen, setIsConnectModalOpen] = useState(false);
  const [emailInput, setEmailInput] = useState('');

  const [filteredSenders, setFilteredSenders] = useState('acme.com, ops@silkroadfreight.us');
  const [alwaysRead, setAlwaysRead] = useState('ratecons@silkroadfreight.us');

  const settingsTabs = [
    { id: 'general', label: 'General' },
    { id: 'team', label: 'Team' },
    { id: 'templates', label: 'Email templates' },
    { id: 'integrations', label: 'Integrations' },
    { id: 'ai-apps', label: 'Connected AI apps' },
    { id: 'roles', label: 'Roles' },
    { id: 'developer', label: 'Developer Settings' },
  ];

  const handleConnectEmail = (e: React.FormEvent) => {
    e.preventDefault();
    if (emailInput.trim()) {
      setConnectedEmail(emailInput.trim());
      setIsConnectModalOpen(false);
      setEmailInput('');
    }
  };

  return (
    <div className="flex-1 max-w-5xl mx-auto px-6 py-8 space-y-6 select-none overflow-y-auto">
      {/* Title */}
      <h1 className="text-2xl font-bold tracking-tight text-slate-900">
        Settings
      </h1>

      {/* Sub Tabs Row (Matches Image 6) */}
      <div className="flex items-center gap-6 border-b border-slate-200 overflow-x-auto text-xs font-semibold">
        {settingsTabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setSubTab(tab.id)}
            className={`pb-2.5 transition-all whitespace-nowrap border-b-2 ${subTab === tab.id
                ? 'text-blue-600 border-blue-600 font-bold'
                : 'text-slate-400 border-transparent hover:text-slate-700'
              }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: General Settings (Image 6) */}
      <div className="space-y-6">
        {/* Company Name Card */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs relative">
          <button className="absolute top-6 right-6 flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 bg-white text-slate-700 text-xs font-semibold hover:bg-slate-50 transition-colors">
            <Edit2 size={12} />
            <span>Edit</span>
          </button>

          <div className="flex items-start gap-5">
            {/* Upload Logo Circle */}
            <div className="w-16 h-16 rounded-2xl border-2 border-dashed border-slate-200 flex flex-col items-center justify-center text-slate-400 hover:border-blue-400 cursor-pointer transition-colors shrink-0">
              <Upload size={16} />
              <span className="text-[9px] font-medium mt-1">Upload Logo</span>
            </div>

            <div className="space-y-4 flex-1">
              <h2 className="text-lg font-bold text-slate-900">Silk Road Freight LLC</h2>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
                <div>
                  <span className="text-slate-400 block">MC#</span>
                  <span className="font-normal font-bold text-slate-800">1192834</span>
                </div>
                <div>
                  <span className="text-slate-400 block">DOT#</span>
                  <span className="font-normal font-bold text-slate-800">3582190</span>
                </div>
                <div>
                  <span className="text-slate-400 block">Phone</span>
                  <span className="font-medium text-slate-800">+1 (312) 555-0149</span>
                </div>
                <div>
                  <span className="text-slate-400 block">Location</span>
                  <span className="font-medium text-slate-800">Chicago, IL</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Connected Email Card */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Connected Email</h3>
            <p className="text-xs text-slate-400">
              Email your AI agent reads and replies from.
            </p>
          </div>

          {!connectedEmail ? (
            /* Empty State Container (Exact replica of Image 6) */
            <div className="rounded-xl border border-dashed border-slate-200 p-8 flex flex-col items-center justify-center text-center space-y-2.5">
              <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center text-slate-400">
                <Mail size={18} />
              </div>
              <h4 className="text-xs font-bold text-slate-800">No emails connected</h4>
              <p className="text-xs text-slate-400 max-w-sm">
                Connect an email so your AI agent can read and reply to broker messages.
              </p>
              <button
                onClick={() => (onOpenConnectEmail ? onOpenConnectEmail() : setIsConnectModalOpen(true))}
                className="mt-2 flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold transition-colors shadow-2xs"
              >
                <Plus size={13} />
                <span>Connect New Email</span>
              </button>
            </div>
          ) : (
            /* Connected Email Item */
            <div className="rounded-xl border border-slate-200 p-4 flex items-center justify-between bg-slate-50/50">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-full bg-blue-100 text-[#1D68FE] flex items-center justify-center">
                  <Mail size={16} />
                </div>
                <div>
                  <div className="text-xs font-bold text-slate-900">{connectedEmail}</div>
                  <div className="text-[11px] text-emerald-600 font-semibold flex items-center gap-1">
                    <CheckCircle2 size={11} /> Connected & AI Agent active
                  </div>
                </div>
              </div>

              <button
                onClick={() => setConnectedEmail(null)}
                className="text-xs text-rose-600 font-semibold hover:underline"
              >
                Disconnect
              </button>
            </div>
          )}
        </div>

        {/* Rate Confirmation Filtering Card (Exact replica of Image 6) */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Rate Confirmation Filtering</h3>
            <p className="text-xs text-slate-400">
              Add your company's own domains so their PODs and BOLs are never read as rate confirmations. Leave empty to turn the filter off.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            {/* Filtered Senders */}
            <div className="space-y-1.5">
              <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                Filtered Senders
              </label>
              <input
                type="text"
                value={filteredSenders}
                onChange={(e) => setFilteredSenders(e.target.value)}
                placeholder="e.g. acme.com, ops@acme.com"
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-800 outline-none focus:border-blue-600 shadow-xs"
              />
              <p className="text-[10px] text-slate-400 leading-relaxed">
                Subdomains count too — acme.com covers mail.acme.com. Your connected inboxes are always included. Gmail and Yahoo need an exact address, not the whole domain.
              </p>
            </div>

            {/* Always Read (Exceptions) */}
            <div className="space-y-1.5">
              <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                Always Read (Exceptions)
              </label>
              <input
                type="text"
                value={alwaysRead}
                onChange={(e) => setAlwaysRead(e.target.value)}
                placeholder="e.g. ratecons@acme.com"
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-800 outline-none focus:border-blue-600 shadow-xs"
              />
              <p className="text-[10px] text-slate-400 leading-relaxed">
                Mail sent from or to one of these addresses is still read as a rate confirmation, even if your dispatchers forward rate confirmations into. Exact addresses only, no domains.
              </p>
            </div>
          </div>
        </div>

        {/* Company Information Section */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <h3 className="text-sm font-bold text-slate-900">Company Information</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div>
              <span className="text-slate-400 block mb-1">Legal Company Name</span>
              <input
                type="text"
                defaultValue="Silk Road Freight LLC"
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-800 outline-none"
              />
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Federal Tax ID / EIN</span>
              <input
                type="text"
                defaultValue="XX-XXXX892"
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-800 outline-none"
              />
            </div>
          </div>
        </div>
      </div>

      {/* Connect Email Modal Dialog */}
      {isConnectModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4">
          <div className="max-w-md w-full rounded-2xl bg-white p-6 space-y-4 shadow-2xl border border-slate-200">
            <h3 className="text-base font-bold text-slate-900">Connect Dispatch Inbox</h3>
            <p className="text-xs text-slate-500">
              Connect your Google Workspace or Microsoft 365 dispatch email to automatically sync incoming broker freight offers.
            </p>

            <form onSubmit={handleConnectEmail} className="space-y-3">
              <input
                type="email"
                required
                value={emailInput}
                onChange={(e) => setEmailInput(e.target.value)}
                placeholder="dispatch@silkroadfreight.us"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-xs outline-none focus:border-blue-600"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setIsConnectModalOpen(false)}
                  className="px-3.5 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold shadow-xs"
                >
                  Connect
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
