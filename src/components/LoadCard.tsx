import { useState, useEffect } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
  ShieldAlert,
  Fuel,
  Route,
  DollarSign,
  Copy,
  Check,
  Send,
  Edit2,
  ShieldCheck,
  Building2,
  TrendingUp,
  RefreshCw,
} from 'lucide-react';
import type { Dict } from '../lib/i18n';
import type { LoadWithRefs } from '../lib/types';
import { lane, money, trustPct } from '../lib/format';
import {
  calculateProfit as calculateProfitApi,
  type ProfitCalculationResponse,
} from '../api/calc';
import {
  getBrokerVerification,
  triggerBrokerVerification,
  type BrokerVerificationResponse,
} from '../api/verification';

interface Props {
  load: LoadWithRefs | null;
  t: Dict;
  onApprove: (load: LoadWithRefs, draft: string) => Promise<void>;
}

export function LoadCard({ load, t, onApprove }: Props) {
  const [draft, setDraft] = useState<string | null>(null);
  const [draftTab, setDraftTab] = useState<'counter' | 'accept' | 'custom'>('counter');
  const [isEditingDraft, setIsEditingDraft] = useState(false);
  const [sending, setSending] = useState(false);
  const [sentSuccess, setSentSuccess] = useState(false);
  const [copied, setCopied] = useState(false);
  const [deadhead, setDeadhead] = useState<number>(load?.deadhead_mi ?? 0);
  const [verifyingBroker, setVerifyingBroker] = useState(false);
  const [fmcsa, setFmcsa] = useState<BrokerVerificationResponse | null>(null);
  const [profit, setProfit] = useState<ProfitCalculationResponse | null>(null);

  // Sync deadhead when load changes
  useEffect(() => {
    setDeadhead(load?.deadhead_mi ?? 0);
  }, [load?.id, load?.deadhead_mi]);

  // Load broker verification from API
  useEffect(() => {
    let cancelled = false;
    if (!load?.broker_id) {
      setFmcsa(null);
      return;
    }
    getBrokerVerification(load.broker_id)
      .then((res) => {
        if (!cancelled) setFmcsa(res);
      })
      .catch(() => {
        if (!cancelled) setFmcsa(null);
      });
    return () => {
      cancelled = true;
    };
  }, [load?.broker_id]);

  // Compute profit via API with deterministic fallback
  useEffect(() => {
    let cancelled = false;
    if (!load) {
      setProfit(null);
      return;
    }

    calculateProfitApi({
      gross_rate_usd: load.rate_usd,
      loaded_miles: load.miles,
      deadhead_miles: deadhead,
    })
      .then((res) => {
        if (!cancelled) setProfit(res);
      })
      .catch(() => {
        // Deterministic local calculation fallback when offline/demo
        if (cancelled) return;
        const loaded = load.miles && load.miles > 0 ? load.miles : null;
        const total = loaded ? loaded + deadhead : null;
        const gross = load.rate_usd && load.rate_usd > 0 ? load.rate_usd : null;
        const grossRpm = gross && loaded ? parseFloat((gross / loaded).toFixed(2)) : null;
        const allInRpm = gross && total ? parseFloat((gross / total).toFixed(2)) : null;
        setProfit({
          gross_rate_usd: gross,
          loaded_miles: loaded,
          deadhead_miles: deadhead,
          total_miles: total,
          gross_rpm: grossRpm,
          all_in_rpm: allInRpm,
          diesel_price_per_gal: null,
          truck_mpg: 6.5,
          fuel_gallons: null,
          est_fuel_cost: null,
          other_cost_per_mile: 0.45,
          est_other_cost: total ? Math.round(total * 0.45) : null,
          total_cost: null,
          net_profit: null,
          net_rpm: null,
          margin_pct: null,
          verdict: allInRpm ? `All-in RPM: $${allInRpm.toFixed(2)}/mi` : 'Awaiting distance data',
          target_min_rpm: 2.1,
          target_margin_pct: 15.0,
          assumptions: { source: 'local_deterministic' },
        });
      });

    return () => {
      cancelled = true;
    };
  }, [load, deadhead]);

  const handleVerifyBroker = async () => {
    if (!load?.broker_id) return;
    setVerifyingBroker(true);
    try {
      const res = await triggerBrokerVerification(load.broker_id);
      setFmcsa(res);
    } catch (e) {
      console.error('Failed to trigger FMCSA verification', e);
    } finally {
      setVerifyingBroker(false);
    }
  };

  if (!load) {
    return (
      <div className="flex h-full flex-col items-center justify-center rounded-lg border border-line bg-surface-card p-8 text-muted">
        <Building2 size={32} className="mb-2 text-line-dark" />
        <span className="text-sm font-medium">{t.searchPlaceholder}</span>
      </div>
    );
  }

  const lowTrust = load.confidence < 0.8 || load.needs_review;
  const currentDraft = draft !== null ? draft : load.draft_reply_en || '';

  const handleCopy = () => {
    navigator.clipboard?.writeText(currentDraft);
    setCopied(true);
  };

  const handleApprove = async () => {
    setSending(true);
    try {
      await onApprove(load, currentDraft);
      setSentSuccess(true);
    } finally {
      setSending(false);
    }
  };

  const statusBadge = () => {
    if (!fmcsa) {
      return (
        <span className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1 text-xs font-bold uppercase text-slate-700">
          <AlertTriangle size={12} aria-hidden="true" />
          UNVERIFIED
        </span>
      );
    }
    if (fmcsa.verification_status === 'verified') {
      return (
        <span className="inline-flex items-center gap-1 rounded-lg border border-emerald-400 bg-emerald-50 px-2.5 py-1 text-xs font-bold uppercase text-emerald-900">
          <CheckCircle2 size={12} aria-hidden="true" />
          VERIFIED BROKER
        </span>
      );
    }
    if (fmcsa.verification_status === 'warning') {
      return (
        <span className="inline-flex items-center gap-1 rounded-lg border border-amber-400 bg-amber-50 px-2.5 py-1 text-xs font-bold uppercase text-amber-900">
          <AlertTriangle size={12} aria-hidden="true" />
          COMPLIANCE WARNING
        </span>
      );
    }
    if (fmcsa.verification_status === 'dnu') {
      return (
        <span className="inline-flex items-center gap-1 rounded-lg border border-rose-500 bg-rose-50 px-2.5 py-1 text-xs font-bold uppercase text-rose-900">
          <ShieldAlert size={12} aria-hidden="true" />
          DO NOT USE (DNU)
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 rounded-lg border border-amber-400 bg-amber-50 px-2.5 py-1 text-xs font-bold uppercase text-amber-900">
        <AlertTriangle size={12} aria-hidden="true" />
        UNKNOWN STATUS
      </span>
    );
  };

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto rounded-lg border border-line bg-surface-card p-5 text-ink">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-4">
        <div>
          <div className="font-normal text-xs font-semibold uppercase text-muted">
            {load.carrier?.name || 'Unassigned Carrier'} · {load.carrier?.mc_number || 'MC unknown'}
          </div>
          <h2 className="mt-0.5 text-xl font-bold tracking-tight text-ink">{lane(load)}</h2>
          <div className="mt-1 flex items-center gap-2 text-xs text-muted">
            <span>ID: {load.id.slice(0, 10)}</span>
            <span>·</span>
            <span>
              Dispatcher: <strong className="text-text-2">{load.dispatcher_name || 'Unassigned'}</strong>
            </span>
            <span>·</span>
            <span>
              Commodity: <strong className="text-text-2">{load.commodity || 'Unknown'}</strong>
            </span>
          </div>
        </div>

        <div className="rounded-lg border border-line bg-surface px-3 py-2 text-right">
          <div className="font-normal text-xl font-bold tabular-nums text-ink">
            {trustPct(load.confidence)}
          </div>
          <div className="text-[11px] font-medium text-muted">{t.trust}</div>
        </div>
      </div>

      {lowTrust && (
        <div className="flex items-center gap-2.5 rounded-lg border border-amber-400 bg-amber-50 p-3 text-xs font-medium text-amber-950">
          <AlertTriangle size={15} className="shrink-0" aria-hidden="true" />
          <span>{t.lowConfidence}</span>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 rounded-lg border border-line bg-surface p-3.5 text-sm md:grid-cols-4">
        <div>
          <div className="text-xs text-muted">{t.pickup}</div>
          <div className="font-normal font-medium text-ink">{load.pickup_window || '—'}</div>
        </div>
        <div>
          <div className="text-xs text-muted">{t.delivery}</div>
          <div className="font-normal font-medium text-ink">{load.delivery_window || '—'}</div>
        </div>
        <div>
          <div className="text-xs text-muted">{t.equipment[load.equipment] ?? load.equipment}</div>
          <div className="font-medium text-ink">
            {load.weight_lb ? `${load.weight_lb.toLocaleString('en-US')} lb` : '—'}
            {load.miles ? ` · ${load.miles} ${t.miles}` : ''}
          </div>
        </div>
        <div>
          <div className="text-xs text-muted">{t.brokerOffer}</div>
          <div className="font-bold text-ink">
            {money(load.rate_usd)}
            {profit?.gross_rpm !== null && profit?.gross_rpm !== undefined && (
              <span className="ml-1.5 text-xs font-normal text-muted tabular-nums">
                (${profit.gross_rpm.toFixed(2)}/mi)
              </span>
            )}
          </div>
        </div>
      </div>

      {profit && (
        <div className="rounded-lg border border-line bg-surface p-4">
          <div className="mb-3 flex items-center justify-between border-b border-line pb-2">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-ink">
              <DollarSign size={14} />
              {t.profitCalc}
            </div>
            <div className="flex items-center gap-1.5 text-xs">
              <TrendingUp size={13} className="text-muted" />
              <span className="text-muted">Target status:</span>
              <span className="font-semibold text-ink">
                {profit.verdict}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 text-xs md:grid-cols-4">
            <div>
              <div className="flex items-center gap-1 text-muted">
                <Route size={12} /> {t.deadhead}
              </div>
              <div className="mt-1 flex items-center gap-1.5">
                <input
                  type="number"
                  value={deadhead}
                  onChange={(e) => setDeadhead(Math.max(0, parseInt(e.target.value, 10) || 0))}
                  className="w-16 rounded-lg border border-line bg-surface-card px-2 py-2.5 font-normal text-xs text-ink outline-none"
                />
                <span className="text-muted">{t.miles}</span>
              </div>
            </div>

            <div>
              <div className="flex items-center gap-1 text-muted">
                <Fuel size={12} /> {t.fuel}
              </div>
              <div className="mt-2 font-medium text-ink tabular-nums">
                {money(profit.est_fuel_cost)}
              </div>
              <div className="text-[10px] text-muted">
                {profit.diesel_price_per_gal !== null ? `@ $${profit.diesel_price_per_gal}/gal (US EIA)` : 'Awaiting EIA diesel feed'}
              </div>
            </div>

            <div>
              <div className="text-muted">All-in RPM</div>
              <div className="mt-2 font-medium text-ink tabular-nums">
                {profit.all_in_rpm !== null ? `$${profit.all_in_rpm.toFixed(2)}/mi` : '—'}
              </div>
              <div className="text-[10px] text-muted">
                {profit.total_miles ? `${profit.total_miles} total mi` : '—'}
              </div>
            </div>

            <div>
              <div className="text-muted">{t.netEst}</div>
              <div className="mt-2 text-sm font-bold text-ink tabular-nums">
                {money(profit.net_profit)}
              </div>
              <div className="text-[10px] text-muted">
                {profit.margin_pct !== null ? `${profit.margin_pct}% margin` : '—'}
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="rounded-lg border border-line bg-surface p-4">
        <div className="flex items-center justify-between border-b border-line pb-2.5">
          <div className="flex items-center gap-2">
            <ShieldCheck size={15} className="text-ink" />
            <span className="text-xs font-bold uppercase tracking-wide text-ink">
              {t.brokerVerification}: {fmcsa?.legal_name || load.broker?.name || 'Unassigned Broker'}
            </span>
          </div>
          <div className="flex items-center gap-2">
            {statusBadge()}
            {load.broker_id && (
              <button
                type="button"
                onClick={handleVerifyBroker}
                disabled={verifyingBroker}
                className="flex items-center gap-1 rounded-lg border border-line bg-surface-card px-2 py-1 text-[11px] font-medium text-muted hover:text-ink disabled:opacity-50"
                title="Query official FMCSA registry"
              >
                <RefreshCw size={11} className={verifyingBroker ? 'opacity-50' : ''} />
                Verify
              </button>
            )}
          </div>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-3 text-xs md:grid-cols-4">
          <div>
            <div className="text-muted">MC / DOT</div>
            <div className="font-medium text-ink">
              {fmcsa?.mc_number ?? load.broker?.mc_number ?? 'Unknown'} / {fmcsa?.dot_number ?? load.broker?.dot_number ?? 'Unknown'}
            </div>
          </div>
          <div>
            <div className="text-muted">{t.bondStatus}</div>
            <div className="font-medium text-ink">
              {fmcsa?.bond_status ?? 'Unknown'}{' '}
              {fmcsa?.bond_amount_usd !== null && fmcsa?.bond_amount_usd !== undefined
                ? `($${fmcsa.bond_amount_usd.toLocaleString()})`
                : ''}
            </div>
          </div>
          <div>
            <div className="text-muted">{t.safetyRating}</div>
            <div className="font-medium text-ink">{fmcsa?.safety_rating || 'None/Unknown'}</div>
          </div>
          <div>
            <div className="text-muted">Provenance</div>
            <div className="font-medium text-ink truncate" title={fmcsa?.source_endpoint || 'Unchecked'}>
              {fmcsa?.source_endpoint ? 'Official FMCSA SAFER / L&I' : 'Not verified yet'}
            </div>
          </div>
        </div>

        {fmcsa?.signals && fmcsa.signals.length > 0 && (
          <div className="mt-3 space-y-1.5 rounded-lg border border-amber-300 bg-amber-50/50 p-2.5 text-xs text-amber-950">
            <div className="font-bold uppercase text-[10px] tracking-wide text-amber-900">Compliance Signals</div>
            {fmcsa.signals.map((sig) => (
              <div key={sig.id} className="flex items-start gap-1.5">
                <AlertTriangle size={12} className="mt-0.5 shrink-0 text-amber-700" />
                <span>
                  <strong>{sig.title}:</strong> {sig.description}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="rounded-lg border border-line bg-surface p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2.5">
          <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-ink">
            <Edit2 size={13} />
            {t.draftEn}
          </div>

          <div className="flex items-center gap-1.5">
            <button
              onClick={() => {
                setDraftTab('counter');
                setCopied(false);
                setDraft(
                  `Regarding ${load.origin_city}, ${load.origin_state} to ${load.destination_city}, ${load.destination_state}.`,
                );
              }}
              className={`rounded-lg border px-2.5 py-2.5 text-xs font-medium transition-colors ${draftTab === 'counter'
                  ? 'border-ink bg-ink text-white'
                  : 'border-line bg-surface-card text-text-2 hover:bg-surface-hover'
                }`}
            >
              {t.counterOffer}
            </button>
            <button
              onClick={() => {
                setDraftTab('accept');
                setCopied(false);
                setDraft(
                  `Accepting load ${load.origin_city}, ${load.origin_state} to ${load.destination_city}, ${load.destination_state}.`,
                );
              }}
              className={`rounded-lg border px-2.5 py-2.5 text-xs font-medium transition-colors ${draftTab === 'accept'
                  ? 'border-ink bg-ink text-white'
                  : 'border-line bg-surface-card text-text-2 hover:bg-surface-hover'
                }`}
            >
              {t.acceptOffer}
            </button>
            <button
              onClick={handleCopy}
              className="flex items-center gap-1 rounded-lg border border-line bg-surface-card px-2.5 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
            >
              {copied ? <Check size={12} /> : <Copy size={12} />}
              {copied ? t.copied : t.copyUpdate}
            </button>
          </div>
        </div>

        <div className="mt-3">
          <textarea
            rows={5}
            value={currentDraft}
            onChange={(e) => {
              setDraft(e.target.value);
              setIsEditingDraft(true);
              setCopied(false);
            }}
            className="w-full rounded-lg border border-line bg-surface-card px-3 py-2.5 font-normal text-xs text-ink outline-none transition-colors focus:border-ink"
          />
        </div>

        <div className="mt-3 flex items-center justify-between">
          <span className="text-xs text-muted">
            {isEditingDraft ? 'Edited by dispatcher' : 'Draft'}
          </span>

          <button
            onClick={handleApprove}
            disabled={sending}
            className="flex items-center gap-2 rounded-lg bg-ink px-5 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
          >
            {sentSuccess ? <CheckCircle2 size={14} /> : <Send size={14} />}
            {sentSuccess ? t.approved : sending ? 'Sending...' : t.approveSend}
          </button>
        </div>
      </div>
    </div>
  );
}
