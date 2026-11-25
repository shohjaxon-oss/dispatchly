import { useState } from 'react';
import { Search, Plus, RotateCcw, X, ChevronDown, Check, Inbox } from 'lucide-react';
import { BrokerLogo } from './BrokerLogo';
import { toast } from 'sonner';
import { DEMO_LOAD_HUB_ITEMS, type DemoLoadHubItem } from '../demo/demoSeeds';

const IS_DEMO = import.meta.env.VITE_DEMO_MODE === 'true';

export function LoadHubView() {
  const [tabs, setTabs] = useState(['Anywhere → Anywhere']);
  const [activeTabIdx, setActiveTabIdx] = useState(0);

  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [equipment, setEquipment] = useState('All Equipment');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedBrokers, setSelectedBrokers] = useState<string[]>([]);

  const [isCompanyOpen, setIsCompanyOpen] = useState(false);
  const [companyMode, setCompanyMode] = useState<'showOnly' | 'exclude'>('showOnly');
  const [companySearch, setCompanySearch] = useState('');
  const [blockListOption, setBlockListOption] = useState<'all' | 'preferred' | 'blocked'>('all');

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
    'Mode Global',
    'J.B. Hunt',
    'KNX',
    'Schneider',
    'DAT',
  ];

  const toggleBroker = (b: string) => {
    setSelectedBrokers((prev) =>
      prev.includes(b) ? prev.filter((x) => x !== b) : [...prev, b],
    );
  };

  const handleSearch = () => {
    if (!IS_DEMO) {
      toast.info('Load Hub backend not connected yet', {
        description: 'Tenant load ingestion and search arrive in Steps 03–04.',
      });
    }
  };

  const handleReset = () => {
    setOrigin('');
    setDestination('');
    setEquipment('All Equipment');
    setSearchQuery('');
    setSelectedBrokers([]);
  };

  const demoLoads: DemoLoadHubItem[] = IS_DEMO
    ? DEMO_LOAD_HUB_ITEMS.filter((item) => {
        if (searchQuery) {
          const q = searchQuery.toLowerCase();
          return (
            item.origin.toLowerCase().includes(q) ||
            item.destination.toLowerCase().includes(q) ||
            item.broker.toLowerCase().includes(q)
          );
        }
        return true;
      })
    : [];

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden bg-white dark:bg-[#0B0F17] select-none">
      <div className="flex items-center gap-1 px-4 pt-3 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-[#0B0F17]">
        {tabs.map((tab, idx) => (
          <div
            key={idx}
            onClick={() => setActiveTabIdx(idx)}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-t-lg text-xs font-semibold cursor-pointer border-t border-x ${
              activeTabIdx === idx
                ? 'bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white border-slate-200 dark:border-slate-700'
                : 'bg-transparent text-slate-500 hover:text-slate-800 border-transparent'
            }`}
          >
            <span>{tab}</span>
            {tabs.length > 1 && (
              <X
                size={12}
                onClick={(e) => {
                  e.stopPropagation();
                  setTabs(tabs.filter((_, i) => i !== idx));
                }}
                className="hover:text-red-500"
              />
            )}
          </div>
        ))}

        <button
          onClick={() => setTabs([...tabs, `Search ${tabs.length + 1}`])}
          className="p-1.5 text-slate-400 hover:text-slate-700 rounded-md hover:bg-slate-100 dark:hover:bg-slate-800"
          title="Add search tab"
        >
          <Plus size={14} />
        </button>
      </div>

      <div className="p-4 border-b border-slate-200 dark:border-slate-800 bg-slate-50/40 dark:bg-slate-900/40 space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-6 gap-2 items-center text-xs">
          <div className="col-span-1 md:col-span-2 flex items-center rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 overflow-hidden">
            <input
              type="text"
              value={origin}
              onChange={(e) => setOrigin(e.target.value)}
              placeholder="Origin city, state or zone"
              className="flex-1 px-3 py-2 outline-none bg-transparent text-slate-800 dark:text-slate-200 placeholder:text-slate-400 font-medium"
            />
          </div>

          <div className="col-span-1 md:col-span-2 flex items-center rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 overflow-hidden">
            <input
              type="text"
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              placeholder="Destination city, state or zone"
              className="flex-1 px-3 py-2 outline-none bg-transparent text-slate-800 dark:text-slate-200 placeholder:text-slate-400 font-medium"
            />
          </div>

          <div className="relative">
            <select
              value={equipment}
              onChange={(e) => setEquipment(e.target.value)}
              className="appearance-none w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 pr-8 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none cursor-pointer"
            >
              <option>All Equipment</option>
              <option>Vans, Standard (53V)</option>
              <option>Reefers (53R)</option>
              <option>Flatbeds (48F)</option>
              <option>Power Only</option>
              <option>Step Deck</option>
            </select>
            <ChevronDown
              size={14}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none"
            />
          </div>

          <button
            onClick={handleSearch}
            className="h-9 flex items-center justify-center gap-1.5 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white py-2 px-4 font-semibold text-xs transition-colors"
          >
            <Search size={14} />
            <span>Search</span>
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px] text-slate-600 dark:text-slate-400">
          <div className="relative">
            <button
              onClick={() => setIsCompanyOpen(!isCompanyOpen)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 text-xs font-semibold"
            >
              <span>Company</span>
              <ChevronDown size={12} className="text-slate-400" />
            </button>

            {isCompanyOpen && (
              <div className="absolute top-10 left-0 w-80 bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl z-50 p-4 space-y-4 animate-panel-in">
                <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-2">
                  <h4 className="text-xs font-bold text-slate-900 dark:text-white">Company</h4>
                  <X
                    size={13}
                    className="text-slate-400 hover:text-slate-700 cursor-pointer"
                    onClick={() => setIsCompanyOpen(false)}
                  />
                </div>

                <div className="flex items-center gap-4 text-xs">
                  <label className="flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="radio"
                      name="companyMode"
                      checked={companyMode === 'showOnly'}
                      onChange={() => setCompanyMode('showOnly')}
                    />
                    <span className="font-medium text-slate-800 dark:text-slate-200">Show Only</span>
                  </label>
                  <label className="flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="radio"
                      name="companyMode"
                      checked={companyMode === 'exclude'}
                      onChange={() => setCompanyMode('exclude')}
                    />
                    <span className="font-medium text-slate-800 dark:text-slate-200">Exclude</span>
                  </label>
                </div>

                <input
                  type="text"
                  value={companySearch}
                  onChange={(e) => setCompanySearch(e.target.value)}
                  placeholder="Search company"
                  className="w-full px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs outline-none"
                />

                <div className="space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="radio"
                      name="blockList"
                      checked={blockListOption === 'all'}
                      onChange={() => setBlockListOption('all')}
                    />
                    <span>Show All Non-blocked Companies</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="radio"
                      name="blockList"
                      checked={blockListOption === 'preferred'}
                      onChange={() => setBlockListOption('preferred')}
                    />
                    <span>Show Only Preferred Companies</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="radio"
                      name="blockList"
                      checked={blockListOption === 'blocked'}
                      onChange={() => setBlockListOption('blocked')}
                    />
                    <span>Show Only Blocked Companies</span>
                  </label>
                </div>

                <div className="flex items-center justify-end pt-2 border-t border-slate-100 dark:border-slate-800">
                  <button
                    onClick={() => setIsCompanyOpen(false)}
                    className="px-4 py-1.5 bg-[#1D68FE] text-white rounded-xl font-semibold text-xs"
                  >
                    Done
                  </button>
                </div>
              </div>
            )}
          </div>

          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filter loads..."
            className="rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 py-1 text-xs outline-none w-40 font-medium"
          />

          <button
            onClick={handleReset}
            className="flex items-center gap-1 text-slate-500 hover:text-slate-800 ml-auto text-xs"
          >
            <RotateCcw size={12} />
            <span>Reset</span>
          </button>
        </div>

        <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex flex-wrap items-center gap-1.5 text-[11px]">
          <span className="text-slate-400 font-semibold mr-1">
            {selectedBrokers.length} selected:
          </span>

          {brokerList.map((b) => {
            const active = selectedBrokers.includes(b);
            return (
              <button
                key={b}
                onClick={() => toggleBroker(b)}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold transition-all border ${
                  active
                    ? 'bg-[#1D68FE] text-white border-[#1D68FE]'
                    : 'bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700'
                }`}
              >
                {active ? <Check size={11} /> : <Plus size={11} />}
                <BrokerLogo name={b} size="sm" showName={false} />
                <span>{b}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6 flex flex-col">
        {!IS_DEMO ? (
          <div className="flex-1 flex items-center justify-center">
            <div className="max-w-md w-full border border-slate-200 dark:border-slate-800 rounded-2xl bg-white dark:bg-[#111827] p-8 text-center space-y-3">
              <div className="w-12 h-12 rounded-2xl bg-slate-100 dark:bg-slate-800 text-slate-500 flex items-center justify-center mx-auto">
                <Inbox size={22} />
              </div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Load Hub not connected yet
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
                No sample loads are shown in production mode. Real tenant loads arrive via inbound email and API ingestion in Steps 03–04.
              </p>
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            <div className="text-xs font-bold text-amber-700">
              DEMO FIXTURES ({demoLoads.length}) — Simulated data only
            </div>
            <div className="bg-white dark:bg-[#111827] rounded-2xl border border-slate-200 dark:border-slate-800 divide-y divide-slate-100 dark:divide-slate-800">
              {demoLoads.map((load) => (
                <div key={load.id} className="p-4 flex items-center justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <BrokerLogo name={load.broker} size="md" showName={false} />
                    <div>
                      <div className="text-xs font-bold text-slate-900 dark:text-white">
                        {load.origin} → {load.destination} ({load.distanceMiles} mi)
                      </div>
                      <div className="text-[11px] text-slate-500">
                        {load.broker} · {load.equipment} · {load.pickupDate}
                      </div>
                    </div>
                  </div>
                  <div className="text-sm font-bold text-slate-900 dark:text-white">
                    ${load.rateOffer.toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
