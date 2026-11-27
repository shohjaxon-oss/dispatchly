import { Users, Mail, Inbox, ArrowRight } from 'lucide-react';
import { toast } from 'sonner';

interface Props {
  onGoToLoadHub: () => void;
  onGoToSettings: () => void;
}

export function OnboardingView({ onGoToLoadHub, onGoToSettings }: Props) {
  return (
    <div className="flex-1 overflow-y-auto px-8 py-8 space-y-8 max-w-5xl mx-auto w-full select-none">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Welcome to Dispatchly
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Workspace setup and integration status
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 divide-y divide-slate-100 dark:divide-slate-800">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-6">
          <div className="space-y-1 max-w-xl">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Inbound Email Forwarding
              </h3>
              <span className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-semibold text-[10px]">
                Not connected yet (Step 04)
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Each carrier tenant will receive a unique inbound forwarding address to ingest broker offers and rate confirmations.
            </p>
          </div>

          <button
            onClick={onGoToSettings}
            className="flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50 transition-colors shrink-0"
          >
            <Mail size={14} />
            <span>View Settings</span>
          </button>
        </div>

        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 py-6">
          <div className="space-y-1 max-w-xl">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Invite Dispatch Team &amp; Carriers
              </h3>
              <span className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-semibold text-[10px]">
                Not connected yet (Step 02)
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Role-based team invitations (owner, supervisor, dispatcher, viewer) arrive with backend auth in Step 02.
            </p>
          </div>

          <button
            onClick={() =>
              toast.info('Team invitations not connected yet', {
                description: 'User & organization management arrives in Step 02.',
              })
            }
            className="flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-xs font-semibold shrink-0"
          >
            <Users size={14} />
            <span>Not connected yet</span>
          </button>
        </div>

        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pt-6">
          <div className="space-y-1 max-w-xl">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Load Hub Workspace
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Inspect ingested loads and search filters once connected to the backend API.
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
