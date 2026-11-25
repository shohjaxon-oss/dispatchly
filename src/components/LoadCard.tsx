import { useState, useMemo } from 'react';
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
} from 'lucide-react';
import type { Dict } from '../lib/i18n';
import type { LoadWithRefs } from '../lib/types';
import { lane, money, trustPct } from '../lib/format';
import { calculateProfit } from '../lib/calculator';
import { verifyBrokerFMCSA } from '../lib/fmcsa';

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

  const profit = useMemo(() => {
    if (!load) return null;
    return calculateProfit(load, deadhead);
  }, [load, deadhead]);

  const fmcsa = useMemo(() => {
    if (!load?.broker) return null;
    return verifyBrokerFMCSA(load.broker.name, load.broker.mc_number);
  }, [load?.broker]);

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
    if (!fmcsa) return null;
    if (fmcsa.authorityStatus === 'UNKNOWN') {
      return (
        <span className="inline-flex items-center gap-1 rounded border border-amber-400 bg-amber-50 px-2.5 py-1 text-xs font-bold uppercase text-amber-900">
          <AlertTriangle size={12} aria-hidden="true" />
          UNKNOWN (UNVERIFIED)
        </span>
      );
    }
    if (fmcsa.riskFlag === 'green') {
      return (
        <span className="inline-flex items-center gap-1 rounded border border-emerald-400 bg-emerald-50 px-2.5 py-1 text-xs font-bold uppercase text-emerald-900">
          <CheckCircle2 size={12} aria-hidden="true" />
          VERIFIED
        </span>
      );
    }
    if (fmcsa.riskFlag === 'yellow') {
      return (
        <span className="inline-flex items-center gap-1 rounded border border-amber-400 bg-amber-50 px-2.5 py-1 text-xs font-bold uppercase text-amber-900">
          <AlertTriangle size={12} aria-hidden="true" />
          CAUTION
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 rounded border border-rose-500 bg-rose-50 px-2.5 py-1 text-xs font-bold uppercase text-rose-900">
        <ShieldAlert size={12} aria-hidden="true" />
        HIGH RISK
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

        <div className="rounded border border-line bg-surface px-3 py-2 text-right">
          <div className="font-normal text-xl font-bold tabular-nums text-ink">
            {trustPct(load.confidence)}
          </div>
          <div className="text-[11px] font-medium text-muted">{t.trust}</div>
        </div>
      </div>

      {lowTrust && (
        <div className="flex items-center gap-2.5 rounded border border-amber-400 bg-amber-50 p-3 text-xs font-medium text-amber-950">
          <AlertTriangle size={15} className="shrink-0" aria-hidden="true" />
          <span>{t.lowConfidence}</span>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 rounded border border-line bg-surface p-3.5 text-sm md:grid-cols-4">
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
            {profit?.grossRpm !== null && profit?.grossRpm !== undefined && (
              <span className="ml-1.5 text-xs font-normal text-muted tabular-nums">
                (${profit.grossRpm}/mi)
              </span>
            )}
          </div>
        </div>
      </div>

      {profit && (
        <div className="rounded border border-line bg-surface p-4">
          <div className="mb-3 flex items-center justify-between border-b border-line pb-2">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-ink">
              <DollarSign size={14} />
              {t.profitCalc}
            </div>
            <div className="flex items-center gap-1.5 text-xs">
              <TrendingUp size={13} className="text-muted" />
              <span className="text-muted">{t.historicAvg}:</span>
              <span className="font-semibold text-ink">
                {profit.historicalLaneAvgRpm !== null ? `$${profit.historicalLaneAvgRpm}/mi` : 'Unknown'}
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
                  className="w-16 rounded border border-line bg-surface-card px-2 py-2.5 font-normal text-xs text-ink outline-none"
                />
                <span className="text-muted">{t.miles}</span>
              </div>
            </div>

            <div>
              <div className="flex items-center gap-1 text-muted">
                <Fuel size={12} /> {t.fuel}
              </div>
              <div className="mt-2 font-medium text-ink tabular-nums">
                {money(profit.estFuelCost)}
              </div>
              <div className="text-[10px] text-muted">
                {profit.dieselPricePerGal !== null ? `@ $${profit.dieselPricePerGal}/gal` : 'Fuel feed not connected'}
              </div>
            </div>

            <div>
              <div className="text-muted">{t.tollsEst}</div>
              <div className="mt-2 font-medium text-ink tabular-nums">
                {money(profit.estTollsCost)}
              </div>
            </div>

            <div>
              <div className="text-muted">{t.netEst}</div>
              <div className="mt-2 text-sm font-bold text-ink tabular-nums">
                {money(profit.netProfit)}
              </div>
            </div>
          </div>
        </div>
      )}

      {fmcsa && (
        <div className="rounded border border-line bg-surface p-4">
          <div className="flex items-center justify-between border-b border-line pb-2.5">
            <div className="flex items-center gap-2">
              <ShieldCheck size={15} className="text-ink" />
              <span className="text-xs font-bold uppercase tracking-wide text-ink">
                {t.brokerVerification}: {fmcsa.legalName}
              </span>
            </div>
            {statusBadge()}
          </div>

          <div className="mt-3 grid grid-cols-2 gap-3 text-xs md:grid-cols-4">
            <div>
              <div className="text-muted">MC / DOT</div>
              <div className="font-medium text-ink">
                {fmcsa.mcNumber ?? 'Unknown'} / {fmcsa.dotNumber ?? 'Unknown'}
              </div>
            </div>
            <div>
              <div className="text-muted">{t.bondStatus}</div>
              <div className="font-medium text-ink">
                {fmcsa.bondStatus} {fmcsa.bondAmount !== null ? `($${fmcsa.bondAmount.toLocaleString()})` : ''}
              </div>
            </div>
            <div>
              <div className="text-muted">{t.safetyRating}</div>
              <div className="font-medium text-ink">{fmcsa.safetyRating}</div>
            </div>
            <div>
              <div className="text-muted">Source</div>
              <div className="font-medium text-ink">{fmcsa.source}</div>
            </div>
          </div>

          {fmcsa.riskReasons.length > 0 && (
            <div className="mt-3 space-y-1 rounded border border-line bg-surface-card p-2.5 text-xs text-text-2">
              {fmcsa.riskReasons.map((reason, idx) => (
                <div key={idx}>{reason}</div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="rounded border border-line bg-surface p-4">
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
              className={`rounded border px-2.5 py-2.5 text-xs font-medium transition-colors ${
                draftTab === 'counter'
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
              className={`rounded border px-2.5 py-2.5 text-xs font-medium transition-colors ${
                draftTab === 'accept'
                  ? 'border-ink bg-ink text-white'
                  : 'border-line bg-surface-card text-text-2 hover:bg-surface-hover'
              }`}
            >
              {t.acceptOffer}
            </button>
            <button
              onClick={handleCopy}
              className="flex items-center gap-1 rounded border border-line bg-surface-card px-2.5 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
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
            className="w-full rounded border border-line bg-surface-card px-3 py-2.5 font-normal text-xs text-ink outline-none transition-colors focus:border-ink"
          />
        </div>

        <div className="mt-3 flex items-center justify-between">
          <span className="text-xs text-muted">
            {isEditingDraft ? 'Edited by dispatcher' : 'Draft'}
          </span>

          <button
            onClick={handleApprove}
            disabled={sending}
            className="flex items-center gap-2 rounded bg-ink px-5 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
          >
            {sentSuccess ? <CheckCircle2 size={14} /> : <Send size={14} />}
            {sentSuccess ? t.approved : sending ? 'Sending...' : t.approveSend}
          </button>
        </div>
      </div>
    </div>
  );
}
