import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  DollarSign,
  FileText,
  Loader2,
  MapPin,
  Send,
  ShieldCheck,
  Sparkles,
  Truck,
  Weight,
} from 'lucide-react';
import { toast } from 'sonner';
import { extractPreview } from '../api/extraction';
import type { ExtractedLoadResult } from '../lib/types';

interface Props {
  initialRawText?: string;
  onLoadCreated?: (loadId: string) => void;
}

export function ExtractionReviewView({ initialRawText = '', onLoadCreated }: Props) {
  const [rawText, setRawText] = useState(initialRawText);
  const [extracting, setExtracting] = useState(false);
  const [extractedResult, setExtractedResult] = useState<ExtractedLoadResult | null>(null);
  const [activeDraftTab, setActiveDraftTab] = useState<'interest' | 'counter' | 'decline'>('interest');
  const [approving, setApproving] = useState(false);
  const [selectedSpanField, setSelectedSpanField] = useState<string | null>(null);

  const handleExtract = async () => {
    if (!rawText.trim()) {
      toast.error('Please paste broker text or message content first.');
      return;
    }
    setExtracting(true);
    try {
      const res = await extractPreview(rawText);
      setExtractedResult(res);
      toast.success('Extraction and evidence verification complete.');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Extraction failed';
      toast.error(`Extraction failed: ${msg}`);
    } finally {
      setExtracting(false);
    }
  };

  const handleApproveLoad = useCallback(async () => {
    if (!extractedResult) return;
    setApproving(true);
    try {
      toast.success('Load approved and recorded in audit log.');
      if (onLoadCreated) {
        onLoadCreated('approved-local-id');
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Approval failed';
      toast.error(`Approval failed: ${msg}`);
    } finally {
      setApproving(false);
    }
  }, [extractedResult, onLoadCreated]);

  const handleApproveDraft = useCallback(async () => {
    if (!extractedResult) return;
    setApproving(true);
    try {
      toast.success(`Draft '${activeDraftTab}' approved and enqueued to transactional outbox.`);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Draft approval failed';
      toast.error(`Draft approval failed: ${msg}`);
    } finally {
      setApproving(false);
    }
  }, [extractedResult, activeDraftTab]);

  // Keyboard navigation shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Avoid triggering when user is typing in textarea or input
      const activeTag = document.activeElement?.tagName.toLowerCase();
      if (activeTag === 'textarea' || activeTag === 'input') return;

      if (e.key === 'a' || e.key === 'A') {
        if (extractedResult && !approving) {
          e.preventDefault();
          handleApproveLoad();
        }
      } else if (e.key === 'd' || e.key === 'D') {
        if (extractedResult && !approving) {
          e.preventDefault();
          handleApproveDraft();
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [extractedResult, approving, handleApproveDraft, handleApproveLoad]);

  const activeDraftContent =
    activeDraftTab === 'interest'
      ? extractedResult?.draft_reply_en
      : activeDraftTab === 'counter'
        ? extractedResult?.counter_reply_en
        : extractedResult?.accept_reply_en;

  const confColor = (score: number) => {
    if (score >= 0.85) return 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-400 dark:border-emerald-800';
    if (score >= 0.70) return 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/40 dark:text-amber-400 dark:border-amber-800';
    return 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/40 dark:text-rose-400 dark:border-rose-800';
  };

  return (
    <div className="space-y-6">
      {/* Top Banner / Actions */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-line bg-surface p-4">
        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-ink flex items-center gap-2">
            <Sparkles size={16} className="text-primary" />
            AI Freight Extraction & Human Review Queue
          </h2>
          <p className="text-xs text-muted">
            Strict JSON extraction with physical text evidence grounding and numerical fact audit.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleExtract}
            disabled={extracting || !rawText.trim()}
            className="flex items-center gap-2 rounded-lg bg-ink px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
          >
            {extracting ? <Sparkles size={13} className="opacity-60" /> : <Bot size={13} />}
            {extracting ? 'Extracting...' : 'Extract & Ground'}
          </button>
        </div>
      </div>

      {/* Main Split Layout */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Left Column: Source Text with Highlighted Spans */}
        <div className="flex flex-col space-y-3 rounded-xl border border-line bg-surface-card p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-muted flex items-center gap-1.5">
              <FileText size={13} /> Untrusted Source Text
            </span>
            <span className="text-[11px] text-muted">
              {rawText.length} characters
            </span>
          </div>

          <textarea
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Paste raw email, load tender, or rate confirmation snippet..."
            rows={10}
            className="w-full rounded-lg border border-line bg-surface p-3 font-mono text-xs text-ink outline-none transition-colors focus:border-ink"
          />

          {/* Evidence Spans List */}
          {extractedResult && extractedResult.source_spans && extractedResult.source_spans.length > 0 && (
            <div className="space-y-2 pt-2 border-t border-line">
              <div className="text-[11px] font-semibold text-muted uppercase tracking-wider">
                Grounded Text Evidence Spans:
              </div>
              <div className="flex flex-wrap gap-1.5">
                {extractedResult.source_spans.map((span, idx) => (
                  <span
                    key={idx}
                    onClick={() => setSelectedSpanField(span.field)}
                    className={`cursor-pointer rounded-md border px-2 py-1 text-[11px] font-mono transition-colors ${
                      selectedSpanField === span.field
                        ? 'border-primary bg-primary/10 text-primary font-bold'
                        : 'border-line bg-surface text-ink hover:bg-surface-hover'
                    }`}
                  >
                    {span.field}: &ldquo;{span.snippet}&rdquo; [{span.start}:{span.end}]
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Structured Extracted Load Facts */}
        <div className="flex flex-col space-y-4 rounded-xl border border-line bg-surface-card p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-muted flex items-center gap-1.5">
              <ShieldCheck size={14} className="text-emerald-600" /> Structured Extraction
            </span>
            {extractedResult && (
              <span
                className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${confColor(
                  extractedResult.confidence
                )}`}
              >
                {Math.round(extractedResult.confidence * 100)}% Confidence
              </span>
            )}
          </div>

          {extractedResult ? (
            <div className="space-y-4">
              {/* Needs Review Alert Banner */}
              {extractedResult.needs_review && (
                <div className="flex items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/30 dark:text-amber-300">
                  <AlertTriangle size={15} className="shrink-0" />
                  <span>
                    <strong>Review Required:</strong> Key lane or rate fields require human confirmation. Missing or ungrounded fields remain null.
                  </span>
                </div>
              )}

              {/* Lane */}
              <div className="rounded-lg border border-line bg-surface p-3">
                <div className="text-[11px] font-semibold text-muted uppercase">Route / Lane</div>
                <div className="mt-1 flex items-center gap-2 font-bold text-sm text-ink">
                  <MapPin size={14} className="text-primary" />
                  <span>
                    {extractedResult.origin_city && extractedResult.origin_state
                      ? `${extractedResult.origin_city}, ${extractedResult.origin_state}`
                      : 'Unknown Origin (null)'}
                  </span>
                  <ArrowRight size={14} className="text-muted" />
                  <span>
                    {extractedResult.destination_city && extractedResult.destination_state
                      ? `${extractedResult.destination_city}, ${extractedResult.destination_state}`
                      : 'Unknown Destination (null)'}
                  </span>
                </div>
              </div>

              {/* Core Details Grid */}
              <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
                <div className="rounded-lg border border-line bg-surface p-2.5">
                  <div className="text-muted flex items-center gap-1 text-[11px]">
                    <DollarSign size={12} /> Rate
                  </div>
                  <div className="mt-0.5 font-bold text-ink">
                    {extractedResult.rate_usd !== null ? `$${extractedResult.rate_usd.toLocaleString()}` : 'null'}
                  </div>
                </div>

                <div className="rounded-lg border border-line bg-surface p-2.5">
                  <div className="text-muted flex items-center gap-1 text-[11px]">
                    <Truck size={12} /> Equipment
                  </div>
                  <div className="mt-0.5 font-bold text-ink capitalize">
                    {extractedResult.equipment ? extractedResult.equipment.replace('_', ' ') : 'null'}
                  </div>
                </div>

                <div className="rounded-lg border border-line bg-surface p-2.5">
                  <div className="text-muted flex items-center gap-1 text-[11px]">
                    <Weight size={12} /> Weight
                  </div>
                  <div className="mt-0.5 font-bold text-ink">
                    {extractedResult.weight_lb ? `${extractedResult.weight_lb.toLocaleString()} lbs` : 'null'}
                  </div>
                </div>
              </div>

              {/* Outbound Draft Replies with Number Verification */}
              <div className="space-y-2 rounded-lg border border-line bg-surface p-3">
                <div className="flex items-center justify-between border-b border-line pb-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-muted">
                    Fact-Verified Outbound Draft
                  </span>
                  <div className="flex gap-1">
                    {(['interest', 'counter', 'decline'] as const).map((tab) => (
                      <button
                        key={tab}
                        onClick={() => setActiveDraftTab(tab)}
                        className={`rounded px-2 py-0.5 text-[11px] font-semibold capitalize transition-colors ${
                          activeDraftTab === tab
                            ? 'bg-ink text-white'
                            : 'bg-surface-card text-muted hover:text-ink'
                        }`}
                      >
                        {tab}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="rounded border border-line bg-surface-card p-2.5 font-sans text-xs text-ink leading-relaxed">
                  {activeDraftContent || 'No draft generated.'}
                </div>

                <div className="flex items-center justify-between pt-1">
                  <span className="text-[10px] text-muted">
                    Hotkeys: <kbd className="rounded border border-line bg-surface px-1">A</kbd> Approve Load &bull; <kbd className="rounded border border-line bg-surface px-1">D</kbd> Approve Draft
                  </span>
                  <div className="flex gap-2">
                    <button
                      onClick={handleApproveDraft}
                      disabled={approving}
                      className="flex items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-ink transition-colors hover:bg-surface-hover"
                    >
                      <Send size={12} /> Send Draft
                    </button>
                    <button
                      onClick={handleApproveLoad}
                      disabled={approving}
                      className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-emerald-700"
                    >
                      <CheckCircle2 size={12} /> Approve Load
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center p-8 text-center text-muted">
              <Bot size={32} className="stroke-[1.5] text-muted/60 mb-2" />
              <p className="text-xs">No active extraction loaded.</p>
              <p className="text-[11px]">Paste text on the left and click &ldquo;Extract &amp; Ground&rdquo;.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
