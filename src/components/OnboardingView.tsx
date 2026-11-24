import { useState } from 'react';
import {
  ExternalLink,
  Users,
  Play,
  CheckCircle2,
  Puzzle,
} from 'lucide-react';
import { BrokerLogo } from './BrokerLogo';
import { toast } from 'sonner';

interface Props {
  onGoToLoadHub: () => void;
  onGoToSettings?: () => void;
  onOpenConnectEmail?: () => void;
}

export function OnboardingView({ onGoToLoadHub, onOpenConnectEmail }: Props) {
  const [extensionInstalled, setExtensionInstalled] = useState(false);
  const [emailConnected] = useState(false);

  const brokerList = [
    'TQL',
    'Nolan',
    'C.H. Robinson',
    'Arrive Logistics',
    'Emerge',
    'Echo',
    'Spot',
    'RXO',
    'Convoy',
    'Uber Freight',
    'KNX',
    'Schneider',
    'TruckStop',
    'DAT',
  ];

  return (
    <div className="flex-1 overflow-y-auto px-8 py-8 space-y-8 max-w-6xl mx-auto w-full select-none">
      {/* Top Header */}
      <div className="space-y-1">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Welcome to Numeo Spot
        </h1>
        <p className="text-sm text-slate-500">
          Finalize your setup to start managing loads without interruptions
        </p>
      </div>

      {/* Action Row: Open DAT One & Invite Team */}
      <div className="flex items-center gap-3">
        <a
          href="https://one.dat.com"
          target="_blank"
          rel="noreferrer"
          className="flex items-center gap-2 px-4 py-2 rounded-xl border border-blue-200 bg-[#EBF3FF] hover:bg-blue-100 text-blue-700 text-xs font-semibold transition-colors shadow-2xs"
        >
          <span className="w-5 h-5 rounded-md bg-[#0052CC] text-white flex items-center justify-center font-extrabold text-[9px]">
            DAT
          </span>
          <span>Open DAT One</span>
          <ExternalLink size={13} className="ml-0.5 opacity-70" />
        </a>

        <button
          onClick={() => {
            navigator.clipboard?.writeText('https://app.numeo.ai/invite/team-491');
            toast.success('Invite link copied!', {
              description: 'https://app.numeo.ai/invite/team-491 copied to clipboard.',
            });
          }}
          className="flex items-center gap-2 px-4 py-2 rounded-xl border border-blue-200 bg-[#EBF3FF] hover:bg-blue-100 text-blue-700 text-xs font-semibold transition-colors shadow-2xs"
        >
          <Users size={14} className="text-blue-600" />
          <span>Invite Your Team</span>
        </button>
      </div>

      {/* Onboarding Checklist Steps Card */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-6 shadow-xs divide-y divide-slate-100">
        {/* Step 1: Install Extension */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-6">
          <div className="space-y-1 max-w-xl">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-slate-900">
                Bring Spot with you to DAT
              </h3>
              <span className="px-2 py-0.5 rounded-md bg-blue-50 text-[#1D68FE] font-bold text-[10px]">
                Next step
              </span>
            </div>
            <p className="text-xs text-slate-500 leading-relaxed">
              Get instant profitability scores, market rate intelligence, and automated broker negotiation directly inside your load board
            </p>
          </div>

          <button
            onClick={() => setExtensionInstalled(!extensionInstalled)}
            className={`flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-semibold transition-all shadow-xs shrink-0 ${extensionInstalled
                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                : 'bg-[#1D68FE] hover:bg-[#1554D1] text-white'
              }`}
          >
            {extensionInstalled ? (
              <>
                <CheckCircle2 size={15} />
                <span>Extension Active</span>
              </>
            ) : (
              <>
                <Puzzle size={15} />
                <span>Install extension</span>
              </>
            )}
          </button>
        </div>

        {/* Step 2: Connect Email */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 py-6">
          <div className="space-y-1 max-w-xl">
            <h3 className="text-sm font-bold text-slate-900">
              Connect your email
            </h3>
            <p className="text-xs text-slate-500 leading-relaxed">
              Allow Numeo Spot to send outreach emails to brokers on your behalf — directly from your inbox
            </p>
          </div>

          <button
            onClick={() => {
              if (onOpenConnectEmail) {
                onOpenConnectEmail();
              }
            }}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold transition-colors shadow-xs shrink-0"
          >
            <span>{emailConnected ? 'Email Connected' : 'Connect email'}</span>
          </button>
        </div>

        {/* Step 3: Configure Template */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pt-6 opacity-60">
          <div className="space-y-1 max-w-xl">
            <h3 className="text-sm font-bold text-slate-900">
              Configure email template
            </h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Connect your email first to configure your template
            </p>
          </div>
        </div>
      </div>

      {/* Explore Load Hub Card Banner (Matching Image 2 with real circular broker logos) */}
      <div
        onClick={onGoToLoadHub}
        className="rounded-2xl bg-[#EBF3FF] border border-blue-100 p-6 cursor-pointer hover:border-blue-300 transition-all shadow-xs space-y-4 group"
      >
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-1.5 group-hover:text-blue-700 transition-colors">
              Explore Load Hub
            </h2>
            <p className="text-xs text-slate-600 mt-0.5">
              Search loads across all your connected loadboards in one place
            </p>
          </div>
          <ExternalLink size={16} className="text-slate-500 group-hover:text-blue-600 transition-colors" />
        </div>

        {/* Broker Logos Row matching Image 2 */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          {brokerList.map((broker) => (
            <div
              key={broker}
              className="w-7 h-7 rounded-full bg-white shadow-2xs border border-slate-200/90 flex items-center justify-center p-0.5 hover:scale-110 transition-transform"
              title={broker}
            >
              <BrokerLogo name={broker} size="sm" showName={false} />
            </div>
          ))}
          <span className="text-xs font-semibold text-slate-500 ml-1.5 hover:text-blue-600">
            +more
          </span>
        </div>
      </div>

      {/* Getting Started Video Cards matching Image 2 */}
      <div className="space-y-4">
        <h3 className="text-sm font-bold text-slate-900">Getting Started</h3>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Card 1 */}
          <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-2xs hover:border-slate-300 transition-all cursor-pointer group">
            <div className="h-36 bg-gradient-to-tr from-blue-700 to-blue-500 flex items-center justify-center relative">
              <div className="w-12 h-12 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center text-white group-hover:scale-105 transition-transform">
                <Play size={20} className="ml-1 fill-white" />
              </div>
            </div>
            <div className="p-4">
              <h4 className="text-xs font-bold text-slate-900 group-hover:text-blue-600 transition-colors">
                Getting started with Numeo Spot
              </h4>
              <p className="text-[11px] text-slate-400 mt-1">2 min · Overview tutorial</p>
            </div>
          </div>

          {/* Card 2: Better dispatching, built for DAT */}
          <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-2xs hover:border-slate-300 transition-all cursor-pointer group">
            <div className="h-36 bg-slate-800 flex items-center justify-center relative overflow-hidden">
              <div className="absolute inset-0 bg-gradient-to-b from-transparent to-slate-900/80" />
              <div className="relative z-10 flex flex-col items-center">
                <span className="text-[10px] uppercase font-bold tracking-widest text-blue-400 mb-1">
                  Better dispatching, built for DAT
                </span>
                <div className="w-12 h-12 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center text-white group-hover:scale-105 transition-transform">
                  <Play size={20} className="ml-1 fill-white" />
                </div>
              </div>
            </div>
            <div className="p-4">
              <h4 className="text-xs font-bold text-slate-900 group-hover:text-blue-600 transition-colors">
                Better dispatching, built for DAT One
              </h4>
              <p className="text-[11px] text-slate-400 mt-1">4 min · Extension workflow</p>
            </div>
          </div>

          {/* Card 3: Your inbox inside DAT */}
          <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-2xs hover:border-slate-300 transition-all cursor-pointer group">
            <div className="h-36 bg-[#0052CC] flex items-center justify-center relative">
              <div className="w-12 h-12 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center text-white group-hover:scale-105 transition-transform">
                <Play size={20} className="ml-1 fill-white" />
              </div>
            </div>
            <div className="p-4">
              <h4 className="text-xs font-bold text-slate-900 group-hover:text-blue-600 transition-colors">
                Your inbox inside DAT
              </h4>
              <p className="text-[11px] text-slate-400 mt-1">3 min · Automated negotiations</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
