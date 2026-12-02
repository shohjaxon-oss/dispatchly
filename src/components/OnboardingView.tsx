import { useEffect, useState } from 'react';
import { Users, Mail, Inbox, ArrowRight, CheckCircle2 } from 'lucide-react';
import { toast } from 'sonner';
import { inviteMember } from '../api/auth';
import { listInboundAddresses } from '../api/inbound';

interface Props {
  onGoToLoadHub: () => void;
  onGoToSettings: () => void;
}

export function OnboardingView({ onGoToLoadHub, onGoToSettings }: Props) {
  const [addressCount, setAddressCount] = useState<number | null>(null);
  const [showInvite, setShowInvite] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'dispatcher' | 'supervisor' | 'viewer' | 'owner'>('dispatcher');
  const [inviting, setInviting] = useState(false);

  useEffect(() => {
    listInboundAddresses()
      .then((list) => setAddressCount(list.length))
      .catch(() => setAddressCount(0));
  }, []);

  async function handleInvite(e: React.FormEvent) {
    e.preventDefault();
    if (!inviteEmail.trim()) return;
    setInviting(true);
    try {
      await inviteMember(inviteEmail.trim(), inviteRole);
      toast.success(`Invitation created for ${inviteEmail.trim()} (${inviteRole})`);
      setInviteEmail('');
      setShowInvite(false);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to invite team member');
    } finally {
      setInviting(false);
    }
  }

  return (
    <div className="flex-1 overflow-y-auto px-8 py-8 space-y-8 max-w-5xl mx-auto w-full select-none">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Welcome to Dispatchly
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Workspace setup and live backend integration status
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 divide-y divide-slate-100 dark:divide-slate-800">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-6">
          <div className="space-y-1 max-w-xl">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Inbound Email Forwarding
              </h3>
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 font-semibold text-[10px]">
                <CheckCircle2 size={11} />
                {addressCount !== null && addressCount > 0
                  ? `${addressCount} active address${addressCount > 1 ? 'es' : ''}`
                  : 'Connected — ready to create'}
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Generate unique forwarding addresses to ingest broker offers and rate confirmations into your Ingestion Inbox.
            </p>
          </div>

          <button
            onClick={onGoToSettings}
            className="flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50 transition-colors shrink-0"
          >
            <Mail size={14} />
            <span>Manage Addresses</span>
          </button>
        </div>

        <div className="flex flex-col gap-4 py-6">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="space-y-1 max-w-xl">
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                  Invite Dispatch Team &amp; Carriers
                </h3>
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 font-semibold text-[10px]">
                  <CheckCircle2 size={11} />
                  Connected (RBAC)
                </span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
                Send role-based invitations (owner, supervisor, dispatcher, viewer) for your organization.
              </p>
            </div>

            <button
              onClick={() => setShowInvite((v) => !v)}
              className="flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50 transition-colors shrink-0"
            >
              <Users size={14} />
              <span>{showInvite ? 'Close' : 'Invite Member'}</span>
            </button>
          </div>

          {showInvite && (
            <form onSubmit={handleInvite} className="flex flex-wrap items-center gap-3 pt-2">
              <input
                type="email"
                required
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="colleague@company.com"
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
                className="px-4 py-2 rounded-xl bg-[#131B2B] hover:bg-[#2a3140] text-white text-xs font-semibold disabled:opacity-60"
              >
                {inviting ? 'Sending...' : 'Send Invite'}
              </button>
            </form>
          )}
        </div>

        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pt-6">
          <div className="space-y-1 max-w-xl">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Load Hub Workspace
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Manage active loads, FMCSA broker checks, invoicing packets, and driver Telegram assignments.
            </p>
          </div>

          <button
            onClick={onGoToLoadHub}
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[#131B2B] hover:bg-[#2a3140] text-white text-xs font-semibold transition-colors shrink-0"
          >
            <Inbox size={14} />
            <span>Open Load Hub</span>
            <ArrowRight size={13} />
          </button>
        </div>
      </div>
    </div>
  );
}
