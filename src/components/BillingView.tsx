import { CreditCard } from 'lucide-react';
import { IS_DEMO_MODE } from '../lib/env';

export function BillingView() {
  return (
    <div className="flex-1 max-w-4xl mx-auto w-full px-6 py-8 space-y-6 select-none overflow-y-auto">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Dispatchly Billing
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Subscription plans, seat limits, and payment entitlements
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-8 flex flex-col items-center justify-center text-center space-y-3">
        <div className="w-12 h-12 rounded-2xl bg-slate-100 dark:bg-slate-800 text-slate-500 flex items-center justify-center">
          <CreditCard size={22} />
        </div>
        <h2 className="text-base font-bold text-slate-900 dark:text-white">
          Billing not connected yet
        </h2>
        <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md leading-relaxed">
          Real subscription billing, hosted checkout / B2B invoicing, and backend entitlement enforcement arrive in Step 09. No card details are collected in client forms.
        </p>
        {IS_DEMO_MODE && (
          <span className="px-3 py-1 rounded-full bg-amber-100 text-amber-900 text-[11px] font-bold">
            DEMO MODE ACTIVE — Fake checkout removed per Step 01 rules
          </span>
        )}
      </div>
    </div>
  );
}
