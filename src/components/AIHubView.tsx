import { useState } from 'react';
import { Sparkles, Bot, Send, FileText, Copy, Check } from 'lucide-react';
import { toast } from 'sonner';

export function AIHubView() {
  const [activeCopilotTab, setActiveCopilotTab] = useState<'negotiator' | 'ratecon' | 'checkcall'>('negotiator');
  const [brokerEmail, setBrokerEmail] = useState(`Origin: Chicago, IL -> Dest: Dallas, TX
53' Dry Van, 38k lbs. Paying $2,450. Contact: Brandon (TQL ext 4821).`);
  const [generatedDraft, setGeneratedDraft] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const handleGenerate = () => {
    setGeneratedDraft(`Good day Brandon,\n\nWe have a clean 53' Dry Van (Unit 14) empty in Joliet, IL ready to cover this Chicago, IL to Dallas, TX run.\n\nGiven current diesel and lane demand, we can do $2,650 all-in. Clean bill of lading tracking enabled.\n\nCarrier: Silk Road Freight (MC# 1192834)\nPhone: +1 (312) 555-0149\n\nPlease let us know if we can lock this in!`);
  };

  const handleCopy = () => {
    if (!generatedDraft) return;
    navigator.clipboard.writeText(generatedDraft);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex-1 max-w-5xl mx-auto px-6 py-8 space-y-6 select-none overflow-y-auto">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <Sparkles className="text-blue-600" size={20} />
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Numeo AI Hub
          </h1>
        </div>
        <p className="text-sm text-slate-500">
          Autonomous broker negotiation, rate confirmation OCR, and automated check-call updates
        </p>
      </div>

      {/* Copilot Sub Tabs */}
      <div className="flex items-center gap-6 border-b border-slate-200 text-xs font-semibold">
        <button
          onClick={() => setActiveCopilotTab('negotiator')}
          className={`pb-2.5 transition-all border-b-2 ${activeCopilotTab === 'negotiator'
              ? 'text-blue-600 border-blue-600 font-bold'
              : 'text-slate-400 border-transparent hover:text-slate-700'
            }`}
        >
          Automated Broker Negotiator
        </button>
        <button
          onClick={() => setActiveCopilotTab('ratecon')}
          className={`pb-2.5 transition-all border-b-2 ${activeCopilotTab === 'ratecon'
              ? 'text-blue-600 border-blue-600 font-bold'
              : 'text-slate-400 border-transparent hover:text-slate-700'
            }`}
        >
          Rate Con OCR Extractor
        </button>
        <button
          onClick={() => setActiveCopilotTab('checkcall')}
          className={`pb-2.5 transition-all border-b-2 ${activeCopilotTab === 'checkcall'
              ? 'text-blue-600 border-blue-600 font-bold'
              : 'text-slate-400 border-transparent hover:text-slate-700'
            }`}
        >
          Driver ↔ Broker Check-Calls
        </button>
      </div>

      {/* Main Workspace */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Left: Input */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 space-y-4 shadow-xs">
          <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
            <FileText size={14} className="text-blue-600" />
            Incoming Broker Message
          </h3>

          <textarea
            rows={7}
            value={brokerEmail}
            onChange={(e) => setBrokerEmail(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-slate-50/50 p-3 font-normal text-xs text-slate-800 outline-none focus:border-blue-600 focus:bg-white"
          />

          <button
            onClick={handleGenerate}
            className="w-full py-2.5 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold flex items-center justify-center gap-2 shadow-xs transition-colors"
          >
            <Bot size={14} />
            <span>Generate Counter-Offer with AI</span>
          </button>
        </div>

        {/* Right: AI Output */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 space-y-4 shadow-xs flex flex-col justify-between">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
                <Sparkles size={14} className="text-blue-600" />
                AI Generated Negotiation Draft
              </h3>

              {generatedDraft && (
                <button
                  onClick={handleCopy}
                  className="flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-800"
                >
                  {copied ? <Check size={12} /> : <Copy size={12} />}
                  <span>{copied ? 'Copied' : 'Copy'}</span>
                </button>
              )}
            </div>

            {generatedDraft ? (
              <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/60 font-normal text-xs text-slate-800 leading-relaxed whitespace-pre-wrap">
                {generatedDraft}
              </div>
            ) : (
              <div className="h-44 rounded-xl border border-dashed border-slate-200 flex flex-col items-center justify-center text-center p-6 text-slate-400 text-xs">
                <span>Click "Generate Counter-Offer with AI" to compose the optimal negotiation response.</span>
              </div>
            )}
          </div>

          {generatedDraft && (
            <button
              onClick={() =>
                toast.success('Outreach email dispatched!', {
                  description: 'Delivered directly to broker inbox via connected email agent.',
                })
              }
              className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center justify-center gap-1.5 shadow-xs transition-colors"
            >
              <Send size={13} />
              <span>Send 1-Click Outreach Email</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
