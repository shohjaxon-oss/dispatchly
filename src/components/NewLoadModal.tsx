import { useState } from 'react';
import { X, Sparkles, FileText, Image as ImageIcon, Mic, CheckCircle2, AlertTriangle } from 'lucide-react';
import type { Dict } from '../lib/i18n';
import type { CarrierClient } from '../lib/types';
import { parseFreightMessage, type ExtractedLoadResult } from '../lib/aiParser';
import { dataService } from '../lib/dataService';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  carriers: CarrierClient[];
  selectedCarrierId: string | null;
  t: Dict;
  onLoadCreated: (loadId: string) => void;
}

const SAMPLE_PRESETS = [
  {
    name: 'TQL (Chicago → Dallas)',
    text: `From: loads@tql.com\nSubject: Available 53V: Chicago, IL to Dallas, TX\n\nCarrier Reps,\nNeed dry van 53ft. PU tomorrow 08:00 AM FCFS Joliet, IL. Del: Nov 26 14:00 Dallas, TX.\nWeight: 38,000 lbs. Commodity: CPG. Paying $2,450 flat rate all-in. Contact: Brandon (ext 4821). MC# 248762.`,
    type: 'email' as const,
  },
  {
    name: 'C.H. Robinson (Atlanta → Miami Reefer)',
    text: `CH ROBINSON LOAD ALERT\nOrigin: Atlanta, GA (30303) -> Destination: Miami, FL (33101)\nEquipment: 53 Reefer required (34F Continuous)\nWeight: 41,200 lbs fresh strawberries\nPickup: Today 16:00 EST by appointment\nDelivery: Tomorrow 12:00 EST\nRate: $1,950 total. Call dispatch for booking. MC 107012.`,
    type: 'paste' as const,
  },
  {
    name: 'High-Risk / Suspicious Broker',
    text: `URGENT HIGH PAYING LOAD!! Charlotte, NC to Newark, NJ.\n53 Dry Van, 43,500 lbs. Paying $2,800 quick pay!\nEmail dispatch immediately: fastloads777@gmail.com\nFastTrans LLC (MC# 1602931). Do not delay!`,
    type: 'email' as const,
  },
];

export function NewLoadModal({ isOpen, onClose, carriers, selectedCarrierId, t, onLoadCreated }: Props) {
  const [inputMode, setInputMode] = useState<'paste' | 'ocr' | 'voice'>('paste');
  const [rawText, setRawText] = useState(SAMPLE_PRESETS[0].text);
  const [parsing, setParsing] = useState(false);
  const [extracted, setExtracted] = useState<ExtractedLoadResult | null>(null);
  const [carrierId, setCarrierId] = useState(selectedCarrierId || carriers[0]?.id || '');
  const [saving, setSaving] = useState(false);

  if (!isOpen) return null;

  const currentCarrier = carriers.find((c) => c.id === carrierId) || carriers[0];

  const handleParse = () => {
    setParsing(true);
    setTimeout(() => {
      const res = parseFreightMessage(rawText, currentCarrier?.name, currentCarrier?.mc_number);
      setExtracted(res);
      setParsing(false);
    }, 350);
  };

  const handleSave = async () => {
    if (!extracted) return;
    setSaving(true);
    try {
      const created = await dataService.createLoad({
        carrier_client_id: carrierId,
        origin_city: extracted.origin_city,
        origin_state: extracted.origin_state,
        destination_city: extracted.destination_city,
        destination_state: extracted.destination_state,
        pickup_window: extracted.pickup_window,
        delivery_window: extracted.delivery_window,
        equipment: extracted.equipment,
        weight_lb: extracted.weight_lb,
        miles: extracted.miles,
        rate_usd: extracted.rate_usd,
        confidence: extracted.confidence,
        confidence_scores: extracted.confidence_scores,
        source_spans: extracted.source_spans,
        needs_review: extracted.needs_review,
        draft_reply_en: extracted.draft_reply_en,
        source_text: rawText,
        source_type: inputMode,
        commodity: extracted.commodity,
        broker_name: extracted.broker_name,
        broker_mc: extracted.broker_mc,
      });
      onLoadCreated(created.id);
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/60 p-4 backdrop-blur-sm">
      <div className="flex max-h-[92vh] w-full max-w-3xl flex-col rounded-lg border border-line bg-surface-card text-ink">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-line px-5 py-2.5">
          <div className="flex items-center gap-2">
            <Sparkles size={16} className="text-ink" />
            <h3 className="text-sm font-semibold tracking-wide uppercase">{t.addNewLoad}</h3>
          </div>
          <button
            onClick={onClose}
            className="flex items-center justify-center rounded px-2 py-2.5 text-muted transition-colors hover:bg-surface hover:text-ink"
          >
            <X size={16} />
          </button>
        </div>

        {/* Content Body */}
        <div className="flex-1 space-y-4 overflow-y-auto p-5 text-sm">
          {/* Preset Chips */}
          <div>
            <div className="mb-1.5 text-xs font-medium text-muted">{t.sampleBrokerEmail}:</div>
            <div className="flex flex-wrap gap-2">
              {SAMPLE_PRESETS.map((p) => (
                <button
                  key={p.name}
                  onClick={() => {
                    setRawText(p.text);
                    setInputMode(p.type);
                    setExtracted(null);
                  }}
                  className="rounded border border-line bg-surface px-3 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
                >
                  {p.name}
                </button>
              ))}
            </div>
          </div>

          {/* Mode Switcher */}
          <div className="flex items-center gap-2 border-b border-line pb-2">
            <button
              onClick={() => setInputMode('paste')}
              className={`flex items-center gap-1.5 rounded border px-3 py-2.5 text-xs font-medium transition-colors ${inputMode === 'paste'
                  ? 'border-ink bg-ink text-white'
                  : 'border-line bg-surface text-text-2 hover:bg-surface-hover'
                }`}
            >
              <FileText size={13} />
              {t.inputPaste}
            </button>
            <button
              onClick={() => {
                setInputMode('ocr');
                setRawText('OCR TRANSCRIBED: Dallas, TX -> Chicago, IL. 53 Van, 40,000 lbs. PU Today 1700. Rate $2,300. C.H. Robinson.');
                setExtracted(null);
              }}
              className={`flex items-center gap-1.5 rounded border px-3 py-2.5 text-xs font-medium transition-colors ${inputMode === 'ocr'
                  ? 'border-ink bg-ink text-white'
                  : 'border-line bg-surface text-text-2 hover:bg-surface-hover'
                }`}
            >
              <ImageIcon size={13} />
              {t.inputOcr}
            </button>
            <button
              onClick={() => {
                setInputMode('voice');
                setRawText('Haydovchi ovozli xabari: "Assalomu alaykum Sardor aka, Atlanta GA da bo\'shadim, Miami FL ga yuk bor ekan 1950 ga reefer bilan."');
                setExtracted(null);
              }}
              className={`flex items-center gap-1.5 rounded border px-3 py-2.5 text-xs font-medium transition-colors ${inputMode === 'voice'
                  ? 'border-ink bg-ink text-white'
                  : 'border-line bg-surface text-text-2 hover:bg-surface-hover'
                }`}
            >
              <Mic size={13} />
              {t.inputVoice}
            </button>
          </div>

          {/* Carrier Select */}
          <div>
            <label className="mb-1 block text-xs font-medium text-muted">{t.selectCarrier}:</label>
            <select
              value={carrierId}
              onChange={(e) => setCarrierId(e.target.value)}
              className="w-full rounded border border-line bg-surface px-3 py-2.5 text-sm text-ink outline-none transition-colors focus:border-ink"
            >
              {carriers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.mc_number}) · {c.active_units} units
                </option>
              ))}
            </select>
          </div>

          {/* Textarea for Raw Text */}
          <div>
            <textarea
              rows={5}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              placeholder="Broker xabari, email, yoki skrinshot matnini shu yerga joylashtiring..."
              className="w-full rounded border border-line bg-surface px-3 py-2.5 font-normal text-xs text-ink outline-none transition-colors focus:border-ink"
            />
          </div>

          {/* Parse Trigger Button */}
          <button
            onClick={handleParse}
            disabled={parsing || !rawText.trim()}
            className="flex w-full items-center justify-center gap-2 rounded bg-ink px-4 py-2.5 font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
          >
            <Sparkles size={14} />
            {parsing ? t.parsing : t.parseWithAi}
          </button>

          {/* Extraction Result Preview */}
          {extracted && (
            <div className="rounded border border-line bg-surface p-4">
              <div className="flex items-center justify-between border-b border-line pb-2.5">
                <div className="font-semibold text-ink">
                  {extracted.origin_city}, {extracted.origin_state} → {extracted.destination_city}, {extracted.destination_state}
                </div>
                <div className="flex items-center gap-1.5 font-normal text-xs">
                  <span>{t.trust}:</span>
                  <span className="rounded bg-ink px-2 py-0.5 font-bold text-white">
                    {Math.round(extracted.confidence * 100)}%
                  </span>
                </div>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-3 text-xs md:grid-cols-4">
                <div>
                  <div className="text-muted">{t.equipment[extracted.equipment] || extracted.equipment}</div>
                  <div className="font-medium text-ink">{extracted.weight_lb ? `${extracted.weight_lb.toLocaleString()} lb` : '—'}</div>
                </div>
                <div>
                  <div className="text-muted">{t.brokerOffer}</div>
                  <div className="font-semibold text-ink">${extracted.rate_usd?.toLocaleString() || '—'}</div>
                </div>
                <div>
                  <div className="text-muted">{t.pickup}</div>
                  <div className="font-normal text-ink">{extracted.pickup_window}</div>
                </div>
                <div>
                  <div className="text-muted">Broker</div>
                  <div className="font-medium text-ink">{extracted.broker_name} ({extracted.broker_mc})</div>
                </div>
              </div>

              {extracted.needs_review && (
                <div className="mt-3 flex items-center gap-2 rounded border border-line-dark bg-surface-card p-2 text-xs font-medium text-ink">
                  <AlertTriangle size={14} />
                  {t.lowConfidence}
                </div>
              )}

              {/* Source Span Evidence */}
              {extracted.source_spans.length > 0 && (
                <div className="mt-3 text-xs">
                  <span className="font-medium text-muted">{t.sourceSpansTitle}:</span>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {extracted.source_spans.map((s, idx) => (
                      <span key={idx} className="rounded border border-line bg-surface-card px-2 py-1 font-normal text-text-2">
                        {s.field}: "{s.snippet}"
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 border-t border-line px-5 py-2.5">
          <button
            onClick={onClose}
            className="rounded border border-line bg-surface px-4 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
          >
            {t.close}
          </button>
          <button
            onClick={handleSave}
            disabled={!extracted || saving}
            className="flex items-center gap-1.5 rounded bg-ink px-5 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
          >
            <CheckCircle2 size={13} />
            {saving ? 'Saqlanmoqda...' : 'Yuk kartochkasiga qo\'shish'}
          </button>
        </div>
      </div>
    </div>
  );
}
