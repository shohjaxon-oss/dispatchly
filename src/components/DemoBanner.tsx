import { AlertTriangle } from 'lucide-react';
import { IS_DEMO_MODE } from '../lib/env';

export function DemoBanner() {
  if (!IS_DEMO_MODE) return null;

  return (
    <div
      role="status"
      data-testid="demo-banner"
      className="w-full bg-[var(--color-ink)] text-[var(--color-bg)] px-4 py-1.5 text-xs font-bold flex items-center justify-center gap-2 shrink-0 border-b border-[var(--color-border)] z-50"
    >
      <AlertTriangle size={14} className="shrink-0" aria-hidden="true" />
      <span>
        DEMO DATA — Simulated sample data active (VITE_DEMO_MODE=true). Not real freight, FMCSA, or billing data.
      </span>
    </div>
  );
}
