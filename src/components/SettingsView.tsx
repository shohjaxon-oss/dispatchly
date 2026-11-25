import { useState } from 'react';
import { Mail, AlertTriangle } from 'lucide-react';
import { BrokerLogo } from './BrokerLogo';

export function SettingsView() {
  const [subTab, setSubTab] = useState<string>('general');
  const [integrationSubTab, setIntegrationSubTab] = useState<string>('eld');
  const [filteredSenders, setFilteredSenders] = useState('');
  const [alwaysRead, setAlwaysRead] = useState('');
  const [brokerSources, setBrokerSources] = useState<Record<string, boolean>>({
    TQL: true,
    'Arrive Logistics': true,
    Spot: true,
    'Uber Freight': true,
    KNX: true,
    Nolan: true,
    Emerge: true,
    RXO: true,
    'Mode Global': true,
    Schneider: true,
    DAT: true,
    'C.H. Robinson': true,
    Echo: true,
    Convoy: true,
    'J.B. Hunt': true,
  });

  const settingsTabs = [
    { id: 'general', label: 'General' },
    { id: 'team', label: 'Team' },
    { id: 'templates', label: 'Email templates' },
    { id: 'integrations', label: 'Integrations' },
    { id: 'roles', label: 'Roles' },
    { id: 'developer', label: 'Developer Settings' },
  ];

  const eldsList = [
    { id: 'samsara', name: 'Samsara', type: 'Electronic Logging Device' },
    { id: 'motive', name: 'Motive', type: 'Electronic Logging Device' },
    { id: 'at-eld', name: 'AT ELD', type: 'Electronic Logging Device' },
  ];

  const toggleBrokerSource = (source: string) => {
    setBrokerSources((prev) => ({
      ...prev,
      [source]: !prev[source],
    }));
  };

  return (
    <div className="flex-1 max-w-5xl mx-auto w-full px-6 py-8 space-y-6 select-none overflow-y-auto">
      <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
        Settings
      </h1>

      <div className="flex items-center gap-6 border-b border-slate-200 dark:border-slate-800 overflow-x-auto text-xs font-semibold">
        {settingsTabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setSubTab(tab.id)}
            className={`pb-2.5 transition-all whitespace-nowrap border-b-2 ${
              subTab === tab.id
                ? 'text-[#1D68FE] border-[#1D68FE] font-bold'
                : 'text-slate-400 border-transparent hover:text-slate-700 dark:hover:text-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {subTab === 'general' && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-3">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              Organization Profile
            </h2>
            <div className="flex flex-wrap items-center gap-6 text-xs text-slate-500 dark:text-slate-400">
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-bold">MC#</span>
                <span className="font-bold text-slate-800 dark:text-slate-200">—</span>
              </div>
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-bold">DOT#</span>
                <span className="font-bold text-slate-800 dark:text-slate-200">—</span>
              </div>
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-bold">Phone</span>
                <span className="font-medium text-slate-800 dark:text-slate-200">Not configured</span>
              </div>
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-bold">Location</span>
                <span className="font-medium text-slate-800 dark:text-slate-200">Not configured</span>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Inbound Email Forwarding
              </h3>
              <p className="text-xs text-slate-400">
                Inbound email forwarding webhook arrives in Step 04.
              </p>
            </div>

            <div className="rounded-xl border border-dashed border-slate-200 dark:border-slate-700 p-8 flex flex-col items-center justify-center text-center space-y-2">
              <div className="w-10 h-10 rounded-full bg-slate-100 dark:bg-slate-800 flex items-center justify-center text-slate-400">
                <Mail size={18} />
              </div>
              <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200">
                Not connected yet
              </h4>
              <p className="text-xs text-slate-400 max-w-sm">
                Forwarding addresses and outbound email channels connect after backend Step 04.
              </p>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-4">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Rate Confirmation Filtering
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-1">
                <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  FILTERED SENDERS
                </label>
                <input
                  type="text"
                  value={filteredSenders}
                  onChange={(e) => setFilteredSenders(e.target.value)}
                  placeholder="domain.example"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
                />
              </div>
              <div className="space-y-1">
                <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  ALWAYS READ (EXCEPTIONS)
                </label>
                <input
                  type="text"
                  value={alwaysRead}
                  onChange={(e) => setAlwaysRead(e.target.value)}
                  placeholder="ratecons@domain.example"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
                />
              </div>
            </div>
          </div>
        </div>
      )}

      {subTab === 'integrations' && (
        <div className="space-y-6 animate-panel-in">
          <div className="flex items-center gap-6 border-b border-slate-200 dark:border-slate-800 text-xs font-semibold">
            {['eld', 'gps'].map((key) => (
              <button
                key={key}
                onClick={() => setIntegrationSubTab(key)}
                className={`pb-2.5 transition-all border-b-2 ${
                  integrationSubTab === key
                    ? 'text-[#1D68FE] border-[#1D68FE] font-bold'
                    : 'text-slate-400 border-transparent hover:text-slate-700'
                }`}
              >
                {key === 'eld' ? 'ELD' : 'GPS Telemetry'}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {eldsList.map((eld) => (
              <div
                key={eld.id}
                className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] flex items-center justify-between gap-3"
              >
                <div>
                  <h4 className="text-xs font-bold text-slate-900 dark:text-white">{eld.name}</h4>
                  <p className="text-[10px] text-slate-400">{eld.type}</p>
                  <span className="text-[10px] font-medium mt-1 inline-block text-slate-400">
                    Not connected yet
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {subTab === 'developer' && (
        <div className="space-y-6 animate-panel-in">
          <div className="rounded-2xl border border-amber-200 dark:border-amber-900/40 bg-amber-50 dark:bg-amber-950/30 p-4 text-amber-900 dark:text-amber-200 text-xs flex items-center gap-2">
            <AlertTriangle size={14} className="shrink-0 text-amber-600" />
            <span>Developer settings require backend configuration (Step 02+).</span>
          </div>

          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-6 space-y-4">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Broker Sources
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 pt-2 text-xs">
              {Object.keys(brokerSources).map((broker) => (
                <label key={broker} className="flex items-center gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={brokerSources[broker] ?? true}
                    onChange={() => toggleBrokerSource(broker)}
                  />
                  <BrokerLogo name={broker} size="sm" showName={false} />
                  <span className="font-semibold text-slate-800 dark:text-slate-200">{broker}</span>
                </label>
              ))}
            </div>
          </div>
        </div>
      )}

      {(subTab === 'team' || subTab === 'templates' || subTab === 'roles') && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-8 text-center text-xs text-slate-500 dark:text-slate-400">
          {subTab.toUpperCase()} management is not connected yet (arrives in Steps 02–04).
        </div>
      )}
    </div>
  );
}
