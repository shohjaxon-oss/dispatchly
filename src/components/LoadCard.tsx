import { useState, useMemo } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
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
  const [deadhead, setDeadhead] = useState<number>(load?.deadhead_mi ?? 40);

  // Profit calculation
  const profit = useMemo(() => {
    if (!load) return null;
    return calculateProfit(load, deadhead);
  }, [load, deadhead]);

  // Broker FMCSA verification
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

  const currentDraft = draft !== null ? draft : (load.draft_reply_en || '');

  const handleCopy = () => {
    navigator.clipboard.writeText(currentDraft);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleApprove = async () => {
    setSending(true);
    try {
      await onApprove(load, currentDraft);
      setSentSuccess(true);
      setTimeout(() => setSentSuccess(false), 3000);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto rounded-lg border border-line bg-surface-card p-5 text-ink">
      {/* Top Bar: Carrier MC & Lane & Trust */}
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-4">
        <div>
          <div className="font-normal text-xs font-semibold uppercase text-muted">
            {load.carrier?.name || 'Carrier'} · {load.carrier?.mc_number || 'MC-1192834'}
          </div>
          <h2 className="mt-0.5 text-xl font-bold tracking-tight text-ink">{lane(load)}</h2>
          <div className="mt-1 flex items-center gap-2 text-xs text-muted">
            <span>ID: {load.id.slice(0, 10)}</span>
            <span>·</span>
            <span>Dispetcher: <strong className="text-text-2">{load.dispatcher_name || 'Sardor'}</strong></span>
            <span>·</span>
            <span>Turi: <strong className="text-text-2">{load.commodity || 'General Freight'}</strong></span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="rounded border border-line bg-surface px-3 py-2 text-right">
            <div className="font-normal text-xl font-bold tabular-nums text-ink">
              {trustPct(load.confidence)}
            </div>
            <div className="text-[11px] font-medium text-muted">{t.trust}</div>
          </div>
        </div>
      </div>

      {/* Low Confidence Warning Banner */}
      {lowTrust && (
        <div className="flex items-center gap-2.5 rounded border border-line-dark bg-surface p-3 text-xs font-medium text-ink">
          <AlertTriangle size={15} className="shrink-0" />
          <span>{t.lowConfidence}</span>
        </div>
      )}

      {/* Core Load Metrics Grid */}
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
            {profit && (
              <span className="ml-1.5 font-normal text-xs font-normal text-muted tabular-nums">
                (${profit.grossRpm}/mi)
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Profit & Lane Rate Calculator */}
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
              <span className="font-normal font-semibold text-ink">${profit.historicalLaneAvgRpm}/mi</span>
              <span className="text-muted">(${profit.historicalLaneAvgTotal})</span>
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
              <div className="mt-2 font-normal font-medium text-ink tabular-nums">
                {money(profit.estFuelCost)}
              </div>
              <div className="text-[10px] text-muted">({profit.fuelGallons} gal @ $3.85)</div>
            </div>

            <div>
              <div className="text-muted">{t.tollsEst}</div>
              <div className="mt-2 font-normal font-medium text-ink tabular-nums">
                {money(profit.estTollsCost)}
              </div>
              <div className="text-[10px] text-muted">(~${profit.totalVariableCost} xarajat)</div>
            </div>

            <div>
              <div className="text-muted">{t.netEst}</div>
              <div className="mt-2 font-normal text-sm font-bold text-ink tabular-nums">
                {money(profit.netProfit)}
              </div>
              <div className="text-[10px] font-medium text-text-2">
                ${profit.netRpm}/mi · {profit.profitMarginPct}% marja
              </div>
            </div>
          </div>

          {/* Rate Analysis Recommendation */}
          <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 border-t border-line pt-2.5 text-xs">
            <div className="flex items-center gap-2">
              <span className="rounded bg-ink px-2 py-1 font-semibold text-white">
                {profit.recommendation === 'strong_profit'
                  ? 'Foydali stavka'
                  : profit.recommendation === 'low_rate'
                    ? 'Past stavka'
                    : 'Bozor darajasida'}
              </span>
              <span className="text-text-2">
                {profit.rateVsHistoricalPct >= 0
                  ? `Bozor o'rtachasidan +${profit.rateVsHistoricalPct}% yuqori`
                  : `Bozor o'rtachasidan ${profit.rateVsHistoricalPct}% past`}
              </span>
            </div>

            <div className="font-medium text-ink">
              Tavsiya etilgan qarshi taklif: <strong className="font-normal font-bold">${profit.recommendedCounterOffer}</strong>
            </div>
          </div>
        </div>
      )}

      {/* FMCSA Broker Verification Block */}
      {fmcsa && (
        <div className="rounded border border-line bg-surface p-4">
          <div className="flex items-center justify-between border-b border-line pb-2.5">
            <div className="flex items-center gap-2">
              <ShieldCheck size={15} className="text-ink" />
              <span className="text-xs font-bold uppercase tracking-wide text-ink">
                {t.brokerVerification}: {fmcsa.legalName}
              </span>
            </div>
            <span
              className={`rounded px-2.5 py-1 text-xs font-bold uppercase ${fmcsa.riskFlag === 'green'
                  ? 'border border-line bg-surface-card text-ink'
                  : fmcsa.riskFlag === 'yellow'
                    ? 'border border-line-dark bg-surface-card text-text-2'
                    : 'bg-ink text-white'
                }`}
            >
              {fmcsa.riskFlag === 'green' ? 'FMCSA OK' : fmcsa.riskFlag === 'yellow' ? 'DIQQAT' : 'XAVFLI BROKER'}
            </span>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-3 text-xs md:grid-cols-4">
            <div>
              <div className="text-muted">MC / DOT Raqamlari</div>
              <div className="font-normal font-medium text-ink">{fmcsa.mcNumber} / {fmcsa.dotNumber}</div>
            </div>
            <div>
              <div className="text-muted">{t.bondStatus}</div>
              <div className="font-medium text-ink">
                {fmcsa.bondStatus} (${fmcsa.bondAmount.toLocaleString()})
              </div>
            </div>
            <div>
              <div className="text-muted">{t.safetyRating}</div>
              <div className="font-medium text-ink">{fmcsa.safetyRating} ({fmcsa.inspectionScorePct}%)</div>
            </div>
            <div>
              <div className="text-muted">Faollik davri</div>
              <div className="font-medium text-ink">{Math.round(fmcsa.daysActive / 365)} yil ({fmcsa.daysActive} kun)</div>
            </div>
          </div>

          {fmcsa.fraudSignals.length > 0 && (
            <div className="mt-3 space-y-1 rounded border border-line-dark bg-surface-card p-2.5 text-xs font-medium text-ink">
              <div className="flex items-center gap-1.5 font-bold uppercase">
                <AlertTriangle size={13} />
                {t.doubleBrokerRisk}:
              </div>
              {fmcsa.fraudSignals.map((sig, i) => (
                <div key={i} className="ml-4 list-item text-text-2">
                  {sig}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* English Reply Draft Generator */}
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
                setDraft(
                  `Good day,\n\nRegarding your ${load.origin_city}, ${load.origin_state} to ${load.destination_city}, ${load.destination_state} load:\nWe have an empty 53' unit right nearby in Joliet, IL ready for pickup. Can you do $${profit?.recommendedCounterOffer || 2650} all-in?\n\nCarrier: ${load.carrier?.name || 'Silk Road Freight'} (MC# ${load.carrier?.mc_number || '1192834'}).\n\nThanks,\n${load.dispatcher_name || 'Sardor'} - Dispatch`,
                );
              }}
              className={`rounded border px-2.5 py-2.5 text-xs font-medium transition-colors ${draftTab === 'counter'
                  ? 'border-ink bg-ink text-white'
                  : 'border-line bg-surface-card text-text-2 hover:bg-surface-hover'
                }`}
            >
              {t.counterOffer} (${profit?.recommendedCounterOffer})
            </button>
            <button
              onClick={() => {
                setDraftTab('accept');
                setDraft(
                  `Hi Team,\n\nWe accept the load from ${load.origin_city}, ${load.origin_state} to ${load.destination_city}, ${load.destination_state} at $${load.rate_usd} all-in.\n\nPlease assign to MC# ${load.carrier?.mc_number || '1192834'} (${load.carrier?.name || 'Silk Road Freight'}) and send the Rate Confirmation to dispatch@silkroadfreight.us.\n\nThank you,\n${load.dispatcher_name || 'Sardor'}`,
                );
              }}
              className={`rounded border px-2.5 py-2.5 text-xs font-medium transition-colors ${draftTab === 'accept'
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
            }}
            className="w-full rounded border border-line bg-surface-card px-3 py-2.5 font-normal text-xs text-ink outline-none transition-colors focus:border-ink"
          />
        </div>

        <div className="mt-3 flex items-center justify-between">
          <span className="text-xs text-muted">
            {isEditingDraft ? 'Dispetcher tomonidan tahrirlandi' : 'AI qoralamasi tayyor'}
          </span>

          <button
            onClick={handleApprove}
            disabled={sending}
            className="flex items-center gap-2 rounded bg-ink px-5 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
          >
            {sentSuccess ? <CheckCircle2 size={14} /> : <Send size={14} />}
            {sentSuccess ? t.approved : sending ? 'Yuborilmoqda...' : t.approveSend}
          </button>
        </div>
      </div>

      {/* Audit Log / Event Timeline */}
      {load.events && load.events.length > 0 && (
        <div className="rounded border border-line bg-surface p-4">
          <div className="mb-2 text-xs font-bold uppercase tracking-wide text-muted">
            Yuk Tarixi va Audit Jurnali
          </div>
          <div className="space-y-2">
            {load.events.map((ev) => (
              <div key={ev.id} className="flex items-start justify-between gap-3 text-xs">
                <span className="text-text-2">
                  <strong className="text-ink">{ev.actor || 'Dispetcher'}:</strong> {ev.text}
                </span>
                <span className="shrink-0 font-normal text-[11px] text-muted">
                  {new Date(ev.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
