import { LogOut } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

export function LogoutModal({ isOpen, onClose, onConfirm }: Props) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--color-ink)]/40 p-4 select-none animate-backdrop-in">
      <div className="w-full max-w-sm rounded-2xl bg-[var(--color-bg)] border border-[var(--color-border)] p-6 space-y-4 animate-panel-in">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl border border-[var(--color-border)] flex items-center justify-center shrink-0">
            <LogOut size={18} className="text-[var(--color-ink)]" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-[var(--color-ink)]">Sign out of Dispatchly?</h3>
            <p className="text-xs text-[var(--color-grey)] mt-0.5">
              Are you sure you want to end your active dispatch session?
            </p>
          </div>
        </div>

        <div className="pt-2 flex items-center justify-end gap-2.5">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] text-xs font-semibold hover:bg-[var(--color-hover)] transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className="px-4 py-2 rounded-lg bg-[var(--color-ink)] hover:opacity-80 text-[var(--color-bg)] text-xs font-semibold transition-opacity"
          >
            Sign out
          </button>
        </div>
      </div>
    </div>
  );
}
