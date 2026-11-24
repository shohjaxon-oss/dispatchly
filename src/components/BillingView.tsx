import { useState } from 'react';
import { Check, X, CreditCard } from 'lucide-react';

interface Props {
  onOpenStripe?: (plan: 'Pro' | 'Ultra') => void;
  currentPlan?: 'Free' | 'Pro' | 'Ultra';
}

export function BillingView({ onOpenStripe, currentPlan = 'Pro' }: Props) {
  const [billingSubTab, setBillingSubTab] = useState<'spot' | 'tms'>('spot');
  const [customerType, setCustomerType] = useState<'individual' | 'enterprise'>('individual');
  const [isAnnual, setIsAnnual] = useState(true);

  return (
    <div className="flex-1 max-w-12xl mx-auto px-6 py-8 space-y-6 select-none overflow-y-auto">
      {/* Title */}
      <h1 className="text-2xl font-bold tracking-tight text-slate-900">
        Numeo Spot Billing
      </h1>

      {/* Sub Tabs: Numeo Spot vs Numeo One TMS */}
      <div className="flex items-center gap-6 border-b border-slate-200">
        <button
          onClick={() => setBillingSubTab('spot')}
          className={`pb-2.5 text-xs font-bold transition-all border-b-2 ${billingSubTab === 'spot'
            ? 'text-blue-600 border-blue-600'
            : 'text-slate-400 border-transparent hover:text-slate-700'
            }`}
        >
          Numeo Spot
        </button>
        <button
          onClick={() => setBillingSubTab('tms')}
          className={`pb-2.5 text-xs font-bold transition-all border-b-2 ${billingSubTab === 'tms'
            ? 'text-blue-600 border-blue-600'
            : 'text-slate-400 border-transparent hover:text-slate-700'
            }`}
        >
          Numeo One TMS
        </button>
      </div>

      {/* Active Plan Trial Banner (Matches Image 5) */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-4 rounded-2xl border border-slate-200/90 bg-white shadow-xs">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="text-sm font-bold text-slate-900">Pro plan</span>
            <span className="bg-amber-100 text-amber-800 text-[10px] font-bold px-2 py-0.5 rounded-full uppercase">
              TRIAL
            </span>
          </div>
          <span className="text-xs text-slate-500">Trial ends on December 8, 2026</span>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <button className="px-3 py-1.5 rounded-xl border border-rose-200 bg-rose-50 text-rose-600 font-semibold hover:bg-rose-100 transition-colors">
            Cancel plan
          </button>
          <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 bg-white text-slate-800 font-semibold hover:bg-slate-50 transition-colors shadow-xs">
            <CreditCard size={13} />
            <span>Billing & payment</span>
          </button>
        </div>
      </div>

      {/* Toggles Row (Individual/Enterprise & Monthly/Annual) */}
      <div className="flex flex-wrap items-center justify-between gap-4 pt-2">
        {/* Individual vs Enterprise */}
        <div className="flex items-center bg-slate-100 p-1 rounded-xl text-xs font-semibold">
          <button
            onClick={() => setCustomerType('individual')}
            className={`px-4 py-1.5 rounded-lg transition-all ${customerType === 'individual'
              ? 'bg-[#1D68FE] text-white shadow-xs'
              : 'text-slate-600 hover:text-slate-900'
              }`}
          >
            Individual
          </button>
          <button
            onClick={() => setCustomerType('enterprise')}
            className={`px-4 py-1.5 rounded-lg transition-all ${customerType === 'enterprise'
              ? 'bg-[#1D68FE] text-white shadow-xs'
              : 'text-slate-600 hover:text-slate-900'
              }`}
          >
            Enterprise
          </button>
        </div>

        {/* Monthly vs Annual Toggle with discount badge */}
        <div className="flex items-center gap-3 text-xs">
          <span className={`font-semibold ${!isAnnual ? 'text-slate-900' : 'text-slate-400'}`}>
            Monthly
          </span>
          <button
            onClick={() => setIsAnnual(!isAnnual)}
            className={`w-11 h-6 rounded-full transition-colors relative p-0.5 ${isAnnual ? 'bg-blue-600' : 'bg-slate-300'
              }`}
          >
            <div
              className={`w-5 h-5 rounded-full bg-white transition-transform ${isAnnual ? 'translate-x-5' : 'translate-x-0'
                }`}
            />
          </button>
          <span className={`font-semibold ${isAnnual ? 'text-slate-900' : 'text-slate-400'}`}>
            Annual
          </span>
          <span className="bg-amber-100 text-amber-800 text-[10px] font-bold px-2 py-0.5 rounded-full">
            Up to 40% off
          </span>
        </div>
      </div>

      {/* Pricing Cards Grid (Free, Pro, Ultra - Exact replica of Image 5) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-2 items-stretch">
        {/* 1. Free Card */}
        <div className="rounded-3xl border border-slate-200 bg-white p-6 flex flex-col justify-between shadow-xs space-y-6">
          <div className="space-y-4">
            <h3 className="text-base font-bold text-slate-900">Free</h3>
            <div>
              <div className="text-3xl font-extrabold text-slate-900 font-normal">$0</div>
              <div className="text-xs text-slate-400">/ dispatcher / mo</div>
              <div className="text-[11px] text-slate-400 mt-1">Free forever · 1 seat</div>
            </div>

            <button className="w-full py-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold transition-colors">
              Downgrade
            </button>

            <div className="pt-4 border-t border-slate-100 space-y-2 text-xs">
              <span className="text-[11px] font-bold text-slate-800 uppercase tracking-wider">
                Chrome Extension
              </span>
              <ul className="space-y-2 text-slate-600">
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> 1-click emails: 20 / day</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Google Maps route view</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> 100 factoring checks</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Profit calculator</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Broker calls</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Copy load details</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Filters</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Auto Refresh</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> 1 email template</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> 1 MC connection</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> 1 dispatcher seat</li>
                <li className="flex items-center gap-2 text-slate-300"><X size={13} /> Toll calculator</li>
                <li className="flex items-center gap-2 text-slate-300"><X size={13} /> Dark mode</li>
              </ul>
            </div>
          </div>
        </div>

        {/* 2. Pro Card */}
        <div className="rounded-3xl border border-slate-200 bg-white p-6 flex flex-col justify-between shadow-xs space-y-6">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">Pro</h3>
              <span className="bg-emerald-50 text-emerald-700 text-[10px] font-bold px-2 py-0.5 rounded-full">
                Save 33%
              </span>
            </div>

            <div>
              <div className="flex items-baseline gap-1.5">
                <span className="text-sm text-slate-400 line-through font-normal">$26.99</span>
                <span className="text-3xl font-extrabold text-slate-900 font-normal">$9.99</span>
              </div>
              <div className="text-xs text-slate-400">/ dispatcher / mo</div>
              <div className="text-[11px] text-emerald-600 font-semibold mt-1">Save $84/yr</div>
            </div>

            <button
              onClick={() => onOpenStripe?.('Pro')}
              className="w-full py-2.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-900 text-xs font-semibold transition-colors shadow-xs"
            >
              {currentPlan === 'Pro' ? 'Current Plan' : 'Subscribe'}
            </button>

            <div className="text-center">
              <a href="#" className="text-[11px] text-slate-400 hover:text-slate-600">
                Have a promo code?
              </a>
            </div>

            <div className="pt-4 border-t border-slate-100 space-y-2 text-xs">
              <span className="text-[11px] font-bold text-slate-800 uppercase tracking-wider">
                Chrome Extension
              </span>
              <ul className="space-y-2 text-slate-700 font-medium">
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Unlimited 1-click emails</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Google Maps route view</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Unlimited factoring checks</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Profit calculator</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Broker calls</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Copy load details</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Filters</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Auto Refresh</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Toll calculator</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Dark mode</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Load Radar</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> 10 templates per user</li>
              </ul>
            </div>
          </div>
        </div>

        {/* 3. Ultra Card (Featured Blue Highlight Card) */}
        <div className="rounded-3xl border-2 border-[#1D68FE] bg-white p-6 flex flex-col justify-between shadow-md space-y-6 relative">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">Ultra</h3>
              <div className="flex items-center gap-1.5">
                <span className="bg-emerald-50 text-emerald-700 text-[10px] font-bold px-2 py-0.5 rounded-full">
                  Save 40%
                </span>
                <span className="bg-blue-50 text-blue-700 text-[10px] font-bold px-2 py-0.5 rounded-full">
                  Best Value
                </span>
              </div>
            </div>

            <div>
              <div className="flex items-baseline gap-1.5">
                <span className="text-sm text-slate-400 line-through font-normal">$49.99</span>
                <span className="text-3xl font-extrabold text-slate-900 font-normal">$29.99</span>
              </div>
              <div className="text-xs text-slate-400">/ dispatcher / mo</div>
              <div className="text-[11px] text-emerald-600 font-semibold mt-1">Save $240/yr</div>
            </div>

            <button
              onClick={() => onOpenStripe?.('Ultra')}
              className="w-full py-2.5 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold transition-colors shadow-sm"
            >
              {currentPlan === 'Ultra' ? 'Current Plan (Ultra Active)' : 'Subscribe'}
            </button>

            <div className="text-center">
              <a href="#" className="text-[11px] text-slate-400 hover:text-slate-600">
                Have a promo code?
              </a>
            </div>

            <div className="pt-4 border-t border-slate-100 space-y-2 text-xs">
              <span className="text-[11px] font-bold text-slate-800 uppercase tracking-wider">
                Everything in Pro
              </span>
              <ul className="space-y-2 text-slate-700 font-medium">
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Unlimited 1-click emails</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Google Maps route view</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Unlimited factoring checks</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Profit calculator</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Broker calls</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Copy load details</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Filters</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Auto Refresh</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Toll calculator</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Dark mode</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> AI Automated Broker Negotiation</li>
                <li className="flex items-center gap-2"><Check size={13} className="text-blue-600 shrink-0" /> Priority 24/7 Phone Support</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
