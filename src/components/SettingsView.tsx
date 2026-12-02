import { useEffect, useState } from 'react';
import { CheckCircle2, Copy, Mail, Plus, RefreshCw, Trash2, Users } from 'lucide-react';
import { toast } from 'sonner';
import { inviteMember } from '../api/auth';
import {
  createInboundAddress,
  InboundAddress,
  listInboundAddresses,
  revokeInboundAddress,
  rotateInboundAddress,
} from '../api/inbound';
import { DeveloperSettingsPanel } from './DeveloperSettingsPanel';

export function SettingsView() {
  const [subTab, setSubTab] = useState<string>('general');
  const [integrationSubTab, setIntegrationSubTab] = useState<string>('connected');
  const [filteredSenders, setFilteredSenders] = useState('');
  const [alwaysRead, setAlwaysRead] = useState('');

  const [addresses, setAddresses] = useState<InboundAddress[]>([]);
  const [loadingAddr, setLoadingAddr] = useState(false);
  const [newAddrDesc, setNewAddrDesc] = useState('');

  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'dispatcher' | 'supervisor' | 'viewer' | 'owner'>('dispatcher');
  const [inviting, setInviting] = useState(false);

  const settingsTabs = [
    { id: 'general', label: 'General & Inbound' },
    { id: 'team', label: 'Team' },
    { id: 'templates', label: 'Email templates' },
    { id: 'integrations', label: 'Integrations' },
    { id: 'roles', label: 'Roles' },
    { id: 'developer', label: 'Developer Settings' },
  ];

  const connectedIntegrations = [
    { id: 'telegram', name: 'Telegram Driver Bot (@dispatchlybot)', type: 'Webhook & Bot API', status: 'Connected' },
    { id: 'fmcsa', name: 'FMCSA DOT Socrata Open Data', type: 'Carrier & Broker Registry', status: 'Connected' },
    { id: 'eia', name: 'U.S. EIA Open Data API', type: 'Weekly Diesel Fuel Index', status: 'Connected' },
    { id: 'tesseract', name: 'Tesseract OCR + Poppler', type: 'Scanned PDF & Image OCR', status: 'Connected' },
  ];

  const eldsList = [
    { id: 'samsara', name: 'Samsara', type: 'Electronic Logging Device', status: 'API key required' },
    { id: 'motive', name: 'Motive', type: 'Electronic Logging Device', status: 'API key required' },
    { id: 'at-eld', name: 'AT ELD', type: 'Electronic Logging Device', status: 'API key required' },
  ];

  async function refreshAddresses() {
    setLoadingAddr(true);
    try {
      const list = await listInboundAddresses();
      setAddresses(list);
    } catch {
      // ignore on unauthenticated view
    } finally {
      setLoadingAddr(false);
    }
  }

  useEffect(() => {
    refreshAddresses();
  }, []);

  async function handleCreateAddress(e: React.FormEvent) {
    e.preventDefault();
    try {
      const created = await createInboundAddress({
        description: newAddrDesc.trim() || 'Primary Dispatch Forwarding',
      });
      setAddresses((prev) => [created, ...prev]);
      setNewAddrDesc('');
      toast.success('Inbound forwarding address created');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to create address');
    }
  }

  async function handleRotate(id: string) {
    try {
      const updated = await rotateInboundAddress(id);
      setAddresses((prev) => prev.map((a) => (a.id === id ? updated : a)));
      toast.success('Forwarding address rotated');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to rotate address');
    }
  }

  async function handleRevoke(id: string) {
    try {
      await revokeInboundAddress(id);
      setAddresses((prev) => prev.filter((a) => a.id !== id));
      toast.success('Forwarding address revoked');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to revoke address');
    }
  }

  async function handleInvite(e: React.FormEvent) {
    e.preventDefault();
    if (!inviteEmail.trim()) return;
    setInviting(true);
    try {
      const res = await inviteMember(inviteEmail.trim(), inviteRole);
      toast.success(res.message || `Invited ${inviteEmail.trim()}`);
      setInviteEmail('');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to invite team member');
    } finally {
      setInviting(false);
    }
  }

  return (
    <div className="flex-1 max-w-5xl mx-auto w-full px-6 py-8 space-y-6 select-none overflow-y-auto">
      <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
        Settings
      </h1>

      <div className="flex items-center gap-6 border-b border-slate-200 dark:border-slate-800 overflow-x-auto text-xs font-semibold">
        {settingsTabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setSubTab(tab.id)}
            className={`pb-2.5 transition-all whitespace-nowrap border-b-2 ${subTab === tab.id
                ? 'text-[#131B2B] dark:text-white border-[#131B2B] dark:border-white font-bold'
                : 'text-slate-400 border-transparent hover:text-slate-700 dark:hover:text-slate-200'
              }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {subTab === 'general' && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-4">
            <div className="flex items-center justify-between gap-4 flex-wrap">
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                  Inbound Email Forwarding Addresses
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Forward broker rate confirmations &amp; load offers to any active address below.
                </p>
              </div>
              <form onSubmit={handleCreateAddress} className="flex items-center gap-2">
                <input
                  type="text"
                  value={newAddrDesc}
                  onChange={(e) => setNewAddrDesc(e.target.value)}
                  placeholder="Label (e.g. Rate Cons)"
                  className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#131B2B] text-white text-xs font-semibold hover:bg-[#2a3140]"
                >
                  <Plus size={14} />
                  <span>Create Address</span>
                </button>
              </form>
            </div>

            {loadingAddr ? (
              <p className="text-xs text-slate-400">Loading forwarding addresses...</p>
            ) : addresses.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 dark:border-slate-700 p-6 text-center space-y-1">
                <Mail size={18} className="mx-auto text-slate-400" />
                <p className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                  No forwarding addresses created yet
                </p>
                <p className="text-xs text-slate-400">
                  Click &ldquo;Create Address&rdquo; above to generate your first tenant forwarding email.
                </p>
              </div>
            ) : (
              <div className="space-y-2">
                {addresses.map((addr) => (
                  <div
                    key={addr.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 dark:border-slate-800 px-4 py-3 text-xs"
                  >
                    <div className="space-y-0.5">
                      <div className="font-mono font-semibold text-slate-900 dark:text-white">
                        {addr.email_address}
                      </div>
                      <div className="text-[11px] text-slate-400">
                        {addr.description || 'Dispatch Forwarding'} · {addr.messages_count} messages
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          navigator.clipboard.writeText(addr.email_address);
                          toast.success('Copied forwarding address');
                        }}
                        className="p-2 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800"
                        title="Copy"
                      >
                        <Copy size={13} />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleRotate(addr.id)}
                        className="p-2 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800"
                        title="Rotate"
                      >
                        <RefreshCw size={13} />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleRevoke(addr.id)}
                        className="p-2 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800"
                        title="Revoke"
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-4">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Rate Confirmation Filtering
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-1">
                <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  FILTERED SENDERS
                </label>
                <input
                  type="text"
                  value={filteredSenders}
                  onChange={(e) => setFilteredSenders(e.target.value)}
                  placeholder="domain.example"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
                />
              </div>
              <div className="space-y-1">
                <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  ALWAYS READ (EXCEPTIONS)
                </label>
                <input
                  type="text"
                  value={alwaysRead}
                  onChange={(e) => setAlwaysRead(e.target.value)}
                  placeholder="ratecons@domain.example"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
                />
              </div>
            </div>
          </div>
        </div>
      )}

      {subTab === 'team' && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Users size={16} className="text-slate-700 dark:text-slate-300" />
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Invite Team Member
            </h3>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Invite dispatchers, supervisors, or read-only viewers to your organization.
          </p>
          <form onSubmit={handleInvite} className="flex flex-wrap items-center gap-3">
            <input
              type="email"
              required
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              placeholder="dispatcher@company.com"
              className="flex-1 min-w-[220px] rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
            />
            <select
              value={inviteRole}
              onChange={(e) => setInviteRole(e.target.value as typeof inviteRole)}
              className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
            >
              <option value="dispatcher">Dispatcher</option>
              <option value="supervisor">Supervisor</option>
              <option value="viewer">Viewer</option>
              <option value="owner">Owner</option>
            </select>
            <button
              type="submit"
              disabled={inviting}
              className="px-4 py-2 rounded-xl bg-[#131B2B] text-white text-xs font-semibold hover:bg-[#2a3140] disabled:opacity-60"
            >
              {inviting ? 'Sending...' : 'Send Invitation'}
            </button>
          </form>
        </div>
      )}

      {subTab === 'integrations' && (
        <div className="space-y-6 animate-panel-in">
          <div className="flex items-center gap-6 border-b border-slate-200 dark:border-slate-800 text-xs font-semibold">
            {[
              { id: 'connected', label: 'Active Providers' },
              { id: 'eld', label: 'ELD / GPS Telemetry' },
            ].map((item) => (
              <button
                key={item.id}
                onClick={() => setIntegrationSubTab(item.id)}
                className={`pb-2.5 transition-all border-b-2 ${integrationSubTab === item.id
                    ? 'text-[#131B2B] dark:text-white border-[#131B2B] dark:border-white font-bold'
                    : 'text-slate-400 border-transparent hover:text-slate-700'
                  }`}
              >
                {item.label}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {(integrationSubTab === 'connected' ? connectedIntegrations : eldsList).map((item) => (
              <div
                key={item.id}
                className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] flex items-center justify-between gap-3"
              >
                <div>
                  <h4 className="text-xs font-bold text-slate-900 dark:text-white">{item.name}</h4>
                  <p className="text-[11px] text-slate-400">{item.type}</p>
                </div>
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-[11px] font-semibold text-slate-700 dark:text-slate-300">
                  {item.status === 'Connected' && <CheckCircle2 size={12} />}
                  {item.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {subTab === 'developer' && <DeveloperSettingsPanel />}

      {subTab === 'templates' && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-3 text-xs">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">Dispatch Reply Templates</h3>
          <p className="text-slate-500 dark:text-slate-400">
            Interest, Counter-Offer, and Decline reply drafts are generated from verified load facts inside Extraction Review and approved by a dispatcher before sending.
          </p>
        </div>
      )}

      {subTab === 'roles' && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-3 text-xs">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">Role Permissions (RBAC)</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {[
              { role: 'Owner', desc: 'Full workspace, API keys, billing, team & audit access.' },
              { role: 'Supervisor', desc: 'Approve broker overrides, compliance policies, and team invites.' },
              { role: 'Dispatcher', desc: 'Create loads, verify brokers, send invoices, and link drivers.' },
              { role: 'Viewer', desc: 'Read-only access to loads, scorecards, and reports.' },
            ].map((r) => (
              <div key={r.role} className="rounded-xl border border-slate-200 dark:border-slate-800 p-3 space-y-1">
                <div className="font-bold text-slate-900 dark:text-white">{r.role}</div>
                <div className="text-slate-500 dark:text-slate-400">{r.desc}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
