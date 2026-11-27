import { useState } from 'react';
import { Sparkles, Bot } from 'lucide-react';
import { ExtractionReviewView } from './ExtractionReviewView';

export function AIHubView() {
  const [activeCopilotTab, setActiveCopilotTab] = useState<'review' | 'ratecon' | 'checkcall'>('review');

  return (
    <div className="flex-1 max-w-6xl mx-auto w-full px-6 py-8 space-y-6 select-none overflow-y-auto">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <Sparkles className="text-primary" size={20} />
          <h1 className="text-2xl font-bold tracking-tight text-ink">
            Dispatchly AI Extraction &amp; Copilot
          </h1>
        </div>
        <p className="text-sm text-muted">
          Structured load extraction, physical text evidence grounding, offline validation, and fact-audited draft generation.
        </p>
      </div>

      <div className="flex items-center gap-6 border-b border-line text-xs font-semibold">
        <button
          onClick={() => setActiveCopilotTab('review')}
          className={`pb-2.5 transition-all border-b-2 ${
            activeCopilotTab === 'review'
              ? 'text-primary border-primary font-bold'
              : 'text-muted border-transparent hover:text-ink'
          }`}
        >
          Extraction Review Queue
        </button>
        <button
          onClick={() => setActiveCopilotTab('ratecon')}
          className={`pb-2.5 transition-all border-b-2 ${
            activeCopilotTab === 'ratecon'
              ? 'text-primary border-primary font-bold'
              : 'text-muted border-transparent hover:text-ink'
          }`}
        >
          Rate Con OCR
        </button>
        <button
          onClick={() => setActiveCopilotTab('checkcall')}
          className={`pb-2.5 transition-all border-b-2 ${
            activeCopilotTab === 'checkcall'
              ? 'text-primary border-primary font-bold'
              : 'text-muted border-transparent hover:text-ink'
          }`}
        >
          Check-Calls
        </button>
      </div>

      {activeCopilotTab === 'review' ? (
        <ExtractionReviewView />
      ) : (
        <div className="rounded-xl border border-line bg-surface-card p-10 text-center space-y-3">
          <div className="w-12 h-12 rounded-2xl bg-surface text-muted flex items-center justify-center mx-auto border border-line">
            <Bot size={22} />
          </div>
          <h2 className="text-base font-bold text-ink">
            {activeCopilotTab === 'ratecon' ? 'Rate Confirmation OCR Hub' : 'Automated Check-Calls'}
          </h2>
          <p className="text-xs text-muted max-w-md mx-auto leading-relaxed">
            Inbound PDF / image rate confirmation parsing is integrated through the Ingestion Pipeline (Step 04) and Document Processing Service.
          </p>
        </div>
      )}
    </div>
  );
}
