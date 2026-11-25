import { useState } from 'react';
import { Radio, Plus, Send, X, ChevronDown, Trash2 } from 'lucide-react';
import { BrokerLogo } from './BrokerLogo';
import { toast } from 'sonner';
import { IS_DEMO_MODE } from '../lib/env';

interface RadarItem {
  id: string;
  name: string;
  origin: string;
  destination: string;
  equipment: string;
  minRpm: string;
  frequency: string;
  runFor: string;
}

export function LoadRadarView() {
  const [radars, setRadars] = useState<RadarItem[]>([]);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);

  const [selectedSources, setSelectedSources] = useState<string[]>(['TQL', 'C.H. Robinson']);
  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [equipment, setEquipment] = useState('Select equipment');
  const [minRpm, setMinRpm] = useState('');
  const [frequency, setFrequency] = useState('5m');
  const [runFor, setRunFor] = useState('8h');

  const brokerSourcesList = [
    'TQL',
    'Nolan',
    'C.H. Robinson',
    'Arrive Logistics',
    'Emerge',
    'Echo',
    'Spot',
    'RXO',
    'Mode Global',
    'J.B. Hunt',
    'KNX',
    'Schneider',
    'Convoy',
    'Uber Freight',
    'DAT',
  ];

  const toggleSource = (source: string) => {
    setSelectedSources((prev) =>
      prev.includes(source) ? prev.filter((s) => s !== source) : [...prev, source],
    );
  };

  const handleStartRadar = () => {
    if (!IS_DEMO_MODE) {
      toast.info('Load Radar not connected yet', {
        description: 'Background radar workers and alerts arrive in Steps 03 and 07.',
      });
      setIsDrawerOpen(false);
      return;
    }

    const newRadar: RadarItem = {
      id: `DEMO-RADAR-${Date.now().toString().slice(-4)}`,
      name: `${origin || 'Anywhere'} → ${destination || 'Anywhere'}`,
      origin: origin || 'Anywhere',
      destination: destination || 'Anywhere',
      equipment: equipment === 'Select equipment' ? 'All Equipment' : equipment,
      minRpm: minRpm ? `$${minRpm}/mi` : 'Any',
      frequency,
      runFor,
    };

    setRadars((prev) => [newRadar, ...prev]);
    setIsDrawerOpen(false);
    toast.success('Demo radar rule added locally (0 live matches)');
  };

  const handleDeleteRadar = (id: string) => {
    setRadars((prev) => prev.filter((r) => r.id !== id));
    toast.info('Demo radar removed');
  };

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden bg-white dark:bg-[#0B0F17] select-none relative">
      <div className="px-8 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-white dark:bg-[#0B0F17] shrink-0">
        <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
          My Radars
        </h1>

        <div className="flex items-center gap-2.5 text-xs font-semibold">
          <button
            onClick={() =>
              toast.info('Telegram integration not connected yet', {
                description: 'Real aiogram Telegram bot webhook arrives in Step 07.',
              })
            }
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#111827] text-slate-700 dark:text-slate-300"
          >
            <Send size={13} />
            <span>Telegram (Step 07)</span>
          </button>

          <button
            onClick={() => setIsDrawerOpen(true)}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white transition-colors"
          >
            <Plus size={14} />
            <span>Add New Radar</span>
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-8 flex flex-col justify-center items-center">
        {radars.length === 0 ? (
          <div className="max-w-md w-full text-center space-y-4">
            <div className="w-16 h-16 rounded-full bg-blue-50 dark:bg-blue-950/40 text-[#1D68FE] flex items-center justify-center mx-auto">
              <Radio size={28} />
            </div>

            <div className="space-y-1">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                {IS_DEMO_MODE ? 'No Demo Radars Yet' : 'Load Radar not connected yet'}
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed max-w-sm mx-auto">
                {IS_DEMO_MODE
                  ? 'Create a local demo radar rule to preview the configuration drawer.'
                  : 'Automated freight alerts and background polling workers arrive in Steps 03 and 07.'}
              </p>
            </div>
          </div>
        ) : (
          <div className="w-full max-w-4xl space-y-3 self-start">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {radars.map((radar) => (
                <div
                  key={radar.id}
                  className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] space-y-3"
                >
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-bold text-slate-900 dark:text-white">
                      {radar.name}
                    </h4>
                    <button
                      onClick={() => handleDeleteRadar(radar.id)}
                      className="text-slate-400 hover:text-rose-600 p-1"
                      aria-label="Delete radar"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                  <div className="text-xs text-slate-500">
                    {radar.equipment} · Min RPM: {radar.minRpm} · Every {radar.frequency} ({radar.runFor})
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {isDrawerOpen && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/40 select-none">
          <div className="w-full max-w-md h-full bg-white dark:bg-[#111827] border-l border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col overflow-hidden animate-drawer-in">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Create Radar Rule
              </h3>
              <button
                onClick={() => setIsDrawerOpen(false)}
                className="w-7 h-7 rounded-full flex items-center justify-center text-slate-400 hover:text-slate-700"
              >
                <X size={15} />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-5 space-y-4 text-xs">
              <div className="space-y-2">
                <label className="text-[11px] font-bold text-slate-500 uppercase">Sources</label>
                <div className="flex flex-wrap gap-1.5">
                  {brokerSourcesList.map((source) => {
                    const isSelected = selectedSources.includes(source);
                    return (
                      <button
                        key={source}
                        onClick={() => toggleSource(source)}
                        className={`flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-semibold border ${
                          isSelected
                            ? 'bg-[#1D68FE] text-white border-[#1D68FE]'
                            : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700'
                        }`}
                      >
                        <BrokerLogo name={source} size="sm" showName={false} />
                        <span>{source}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="space-y-2">
                <label className="text-[11px] font-bold text-slate-500 uppercase">Route</label>
                <input
                  type="text"
                  value={origin}
                  onChange={(e) => setOrigin(e.target.value)}
                  placeholder="Origin city, state"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
                />
                <input
                  type="text"
                  value={destination}
                  onChange={(e) => setDestination(e.target.value)}
                  placeholder="Destination city, state"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="relative">
                  <select
                    value={equipment}
                    onChange={(e) => setEquipment(e.target.value)}
                    className="appearance-none w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 pr-7 py-2 text-xs font-semibold outline-none"
                  >
                    <option>Select equipment</option>
                    <option>Vans, Standard (53V)</option>
                    <option>Reefers (53R)</option>
                    <option>Flatbeds (48F)</option>
                  </select>
                  <ChevronDown size={12} className="absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none text-slate-400" />
                </div>
                <input
                  type="text"
                  placeholder="Min RPM ($/mi)"
                  value={minRpm}
                  onChange={(e) => setMinRpm(e.target.value)}
                  className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs outline-none"
                />
              </div>

              <div className="grid grid-cols-5 gap-1 bg-slate-100 dark:bg-slate-800 p-1 rounded-xl text-center">
                {['1m', '5m', '15m', '30m', '1h'].map((f) => (
                  <button
                    key={f}
                    onClick={() => setFrequency(f)}
                    className={`py-1.5 rounded-lg text-xs font-semibold ${
                      frequency === f ? 'bg-[#1D68FE] text-white' : 'text-slate-600 dark:text-slate-400'
                    }`}
                  >
                    {f}
                  </button>
                ))}
              </div>

              <div className="grid grid-cols-5 gap-1 bg-slate-100 dark:bg-slate-800 p-1 rounded-xl text-center">
                {['2h', '4h', '8h', '12h', '24h'].map((r) => (
                  <button
                    key={r}
                    onClick={() => setRunFor(r)}
                    className={`py-1.5 rounded-lg text-xs font-semibold ${
                      runFor === r ? 'bg-[#1D68FE] text-white' : 'text-slate-600 dark:text-slate-400'
                    }`}
                  >
                    {r}
                  </button>
                ))}
              </div>
            </div>

            <div className="p-4 border-t border-slate-200 dark:border-slate-800 flex items-center justify-end gap-3">
              <button
                onClick={handleStartRadar}
                className="w-full py-2.5 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold transition-colors"
              >
                {IS_DEMO_MODE ? 'Save Demo Radar' : 'Save (Backend Step 03)'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
