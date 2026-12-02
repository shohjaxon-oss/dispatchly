import { useState } from 'react';
import { X, Sparkles, FileText, Image as ImageIcon, Mic, CheckCircle2, AlertTriangle } from 'lucide-react';
import type { Dict } from '../lib/i18n';
import type { CarrierClient, ExtractedLoadResult } from '../lib/types';
import { extractPreview } from '../api/extraction';
import { createLoad } from '../api/loads';
import { IS_DEMO_MODE } from '../lib/env';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  carriers: CarrierClient[];
  selectedCarrierId: string | null;
  t: Dict;
  onLoadCreated: (loadId: string) => void;
}

const DEMO_PRESETS = [
  {
    name: 'Demo Paste Sample',
    text: 'Origin: Chicago, IL -> Dest: Dallas, TX. 53 Dry Van, 38,000 lbs. Paying $2,450. MC# 248762.',
    type: 'email' as const,
  },
];

export function NewLoadModal({ isOpen, onClose, carriers, selectedCarrierId, t, onLoadCreated }: Props) {
  const [inputMode, setInputMode] = useState<'paste' | 'email' | 'ocr' | 'voice'>('paste');
  const [rawText, setRawText] = useState('');
  const [extracted, setExtracted] = useState<ExtractedLoadResult | null>(null);
  const [carrierId, setCarrierId] = useState(selectedCarrierId || carriers[0]?.id || '');
  const [saving, setSaving] = useState(false);
  const [parsing, setParsing] = useState(false);
  const [parseError, setParseError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleParse = async () => {
    if (!rawText.trim()) return;
    setParsing(true);
    setParseError(null);
    try {
      const res = await extractPreview(rawText);
      setExtracted(res);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Extraction failed';
      setParseError(msg);
    } finally {
      setParsing(false);
    }
  };

  const handleSave = async () => {
    if (!extracted) return;
    setSaving(true);
    try {
      const now = new Date();
      const created = await createLoad({
        carrier_id: carrierId || undefined,
        equipment_type: extracted.equipment || 'dry_van',
        weight_lbs: extracted.weight_lb || undefined,
        commodity: extracted.commodity || undefined,
        target_rate: extracted.rate_usd || undefined,
        currency: 'USD',
        stops: [
          {
            stop_sequence: 1,
            stop_type: 'pickup',
            address_raw: `${extracted.origin_city}, ${extracted.origin_state}`,
            city: extracted.origin_city,
            state: extracted.origin_state,
            country: 'USA',
            window_start: now.toISOString(),
            window_end: new Date(now.getTime() + 4 * 3600000).toISOString(),
            appointment_ref: null,
          },
          {
            stop_sequence: 2,
            stop_type: 'delivery',
            address_raw: `${extracted.destination_city}, ${extracted.destination_state}`,
            city: extracted.destination_city,
            state: extracted.destination_state,
            country: 'USA',
            window_start: new Date(now.getTime() + 48 * 3600000).toISOString(),
            window_end: new Date(now.getTime() + 52 * 3600000).toISOString(),
            appointment_ref: null,
          },
        ],
        rate_items: extracted.rate_usd
          ? [
            {
              item_type: 'linehaul',
              amount: extracted.rate_usd,
              currency: 'USD',
              notes: null,
            },
          ]
          : [],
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
        <div className="flex items-center justify-between border-b border-line px-5 py-2.5">
          <div className="flex items-center gap-2">
            <Sparkles size={16} className="text-ink" />
            <h3 className="text-sm font-semibold tracking-wide uppercase">{t.addNewLoad}</h3>
          </div>
          <button
            onClick={onClose}
            className="flex items-center justify-center rounded-lg px-2 py-2.5 text-muted transition-colors hover:bg-surface hover:text-ink"
          >
            <X size={16} />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5 text-sm">
          {IS_DEMO_MODE && (
            <div>
              <div className="mb-1.5 text-xs font-medium text-muted">{t.sampleBrokerEmail}:</div>
              <div className="flex flex-wrap gap-2">
                {DEMO_PRESETS.map((p) => (
                  <button
                    key={p.name}
                    onClick={() => {
                      setRawText(p.text);
                      setInputMode(p.type);
                      setExtracted(null);
                    }}
                    className="rounded-lg border border-line bg-surface px-3 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
                  >
                    {p.name}
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="flex items-center gap-2 border-b border-line pb-2">
            <button
              onClick={() => setInputMode('paste')}
              className={`flex items-center gap-1.5 rounded-lg border px-3 py-2.5 text-xs font-medium transition-colors ${inputMode === 'paste'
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
                setExtracted(null);
              }}
              className={`flex items-center gap-1.5 rounded-lg border px-3 py-2.5 text-xs font-medium transition-colors ${inputMode === 'ocr'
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
                setExtracted(null);
              }}
              className={`flex items-center gap-1.5 rounded-lg border px-3 py-2.5 text-xs font-medium transition-colors ${inputMode === 'voice'
                  ? 'border-ink bg-ink text-white'
                  : 'border-line bg-surface text-text-2 hover:bg-surface-hover'
                }`}
            >
              <Mic size={13} />
              {t.inputVoice}
            </button>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-muted">{t.selectCarrier}:</label>
            <select
              value={carrierId}
              onChange={(e) => setCarrierId(e.target.value)}
              className="w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm text-ink outline-none transition-colors focus:border-ink"
            >
              {carriers.length === 0 && <option value="">No carriers configured yet</option>}
              {carriers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.mc_number})
                </option>
              ))}
            </select>
          </div>

          <div>
            <textarea
              rows={5}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              placeholder="Paste broker load text..."
              className="w-full rounded-lg border border-line bg-surface px-3 py-2.5 font-normal text-xs text-ink outline-none transition-colors focus:border-ink"
            />
          </div>

          <button
            onClick={handleParse}
            disabled={!rawText.trim() || parsing}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-ink px-4 py-2.5 font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
          >
            {parsing ? <Sparkles size={14} className="opacity-60" /> : <Sparkles size={14} />}
            {parsing ? 'Extracting via AI...' : t.parseWithAi}
          </button>

          {parseError && (
            <div className="rounded-lg border border-line-dark bg-surface p-2.5 text-xs text-muted">
              {parseError}
            </div>
          )}

          {extracted && (
            <div className="rounded-lg border border-line bg-surface p-4">
              <div className="flex items-center justify-between border-b border-line pb-2.5">
                <div className="font-semibold text-ink">
                  {extracted.origin_city && extracted.destination_city
                    ? `${extracted.origin_city}, ${extracted.origin_state} → ${extracted.destination_city}, ${extracted.destination_state}`
                    : 'Unparsed lane (manual review required)'}
                </div>
                <div className="flex items-center gap-1.5 font-normal text-xs">
                  <span>{t.trust}:</span>
                  <span className="rounded-lg bg-ink px-2 py-0.5 font-bold text-white">
                    {Math.round(extracted.confidence * 100)}%
                  </span>
                </div>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-3 text-xs md:grid-cols-4">
                <div>
                  <div className="text-muted">{t.equipment[extracted.equipment] || extracted.equipment}</div>
                  <div className="font-medium text-ink">
                    {extracted.weight_lb ? `${extracted.weight_lb.toLocaleString()} lb` : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-muted">{t.brokerOffer}</div>
                  <div className="font-semibold text-ink">
                    {extracted.rate_usd !== null ? `$${extracted.rate_usd.toLocaleString()}` : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-muted">{t.pickup}</div>
                  <div className="font-normal text-ink">{extracted.pickup_window || '—'}</div>
                </div>
                <div>
                  <div className="text-muted">Broker</div>
                  <div className="font-medium text-ink">
                    {extracted.broker_name || 'Unknown'} {extracted.broker_mc ? `(${extracted.broker_mc})` : ''}
                  </div>
                </div>
              </div>

              {extracted.needs_review && (
                <div className="mt-3 flex items-center gap-2 rounded-lg border border-line-dark bg-surface-card p-2 text-xs font-medium text-ink">
                  <AlertTriangle size={14} />
                  {t.lowConfidence}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="flex items-center justify-end gap-3 border-t border-line px-5 py-2.5">
          <button
            onClick={onClose}
            className="rounded-lg border border-line bg-surface px-4 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
          >
            {t.close}
          </button>
          <button
            onClick={handleSave}
            disabled={!extracted || saving}
            className="flex items-center gap-1.5 rounded-lg bg-ink px-5 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
          >
            <CheckCircle2 size={13} />
            {saving ? 'Saving...' : 'Save Load'}
          </button>
        </div>
      </div>
    </div>
  );
}
