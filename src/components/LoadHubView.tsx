import { useState } from 'react';
import {
  Search,
  Calendar,
  Check,
  Plus,
  RotateCcw,
  X,
  ChevronDown,
  Mail,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import { BrokerLogo } from './BrokerLogo';
import { LoadRowSkeleton } from './Skeleton';
import { toast } from 'sonner';

interface LoadItem {
  id: string;
  broker: string;
  brokerRating: number;
  origin: string;
  destination: string;
  distanceMiles: number;
  equipment: string;
  pickupDate: string;
  deliveryDate: string;
  weightLbs: number;
  rateOffer: number;
  estimatedRpm: number;
  profitMargin: number;
  fmcsaVerified: boolean;
  chameleonRisk: 'Low' | 'Medium' | 'High';
  daysToPay: number;
}

const SAMPLE_LOADS: LoadItem[] = [
  {
    id: 'NUM-8941',
    broker: 'Numeo Loads',
    brokerRating: 99,
    origin: 'Boston, VA',
    destination: 'Caledonia, TX',
    distanceMiles: 832,
    equipment: '53 Dry Van',
    pickupDate: 'Today, 14:00',
    deliveryDate: 'Tomorrow, 19:00',
    weightLbs: 44000,
    rateOffer: 2600,
    estimatedRpm: 3.12,
    profitMargin: 38.5,
    fmcsaVerified: true,
    chameleonRisk: 'Low',
    daysToPay: 14,
  },
  {
    id: 'TQL-55210',
    broker: 'TQL',
    brokerRating: 96,
    origin: 'Chicago, IL',
    destination: 'Dallas, TX',
    distanceMiles: 924,
    equipment: '53 Dry Van',
    pickupDate: 'Today, 16:00',
    deliveryDate: 'Nov 26, 08:00',
    weightLbs: 42000,
    rateOffer: 2850,
    estimatedRpm: 3.08,
    profitMargin: 37.2,
    fmcsaVerified: true,
    chameleonRisk: 'Low',
    daysToPay: 18,
  },
  {
    id: 'ARR-4091',
    broker: 'Arrive Logistics',
    brokerRating: 95,
    origin: 'Atlanta, GA',
    destination: 'Philadelphia, PA',
    distanceMiles: 780,
    equipment: '53 Reefer',
    pickupDate: 'Tomorrow, 07:00',
    deliveryDate: 'Nov 26, 12:00',
    weightLbs: 38500,
    rateOffer: 2900,
    estimatedRpm: 3.71,
    profitMargin: 42.0,
    fmcsaVerified: true,
    chameleonRisk: 'Low',
    daysToPay: 16,
  },
  {
    id: 'CHR-9932',
    broker: 'C.H. Robinson',
    brokerRating: 94,
    origin: 'Columbus, OH',
    destination: 'Charlotte, NC',
    distanceMiles: 430,
    equipment: '53 Dry Van',
    pickupDate: 'Today, 18:00',
    deliveryDate: 'Tomorrow, 10:00',
    weightLbs: 40000,
    rateOffer: 1450,
    estimatedRpm: 3.37,
    profitMargin: 39.1,
    fmcsaVerified: true,
    chameleonRisk: 'Low',
    daysToPay: 21,
  },
  {
    id: 'NTG-7714',
    broker: 'Nolan',
    brokerRating: 93,
    origin: 'Indianapolis, IN',
    destination: 'Memphis, TN',
    distanceMiles: 460,
    equipment: '53 Dry Van',
    pickupDate: 'Today, 20:00',
    deliveryDate: 'Tomorrow, 09:00',
    weightLbs: 36000,
    rateOffer: 1550,
    estimatedRpm: 3.36,
    profitMargin: 38.0,
    fmcsaVerified: true,
    chameleonRisk: 'Low',
    daysToPay: 19,
  },
  {
    id: 'EMG-3118',
    broker: 'Emerge',
    brokerRating: 92,
    origin: 'Milwaukee, WI',
    destination: 'Kansas City, MO',
    distanceMiles: 520,
    equipment: '53 Flatbed',
    pickupDate: 'Tomorrow, 08:00',
    deliveryDate: 'Nov 26, 06:00',
    weightLbs: 45000,
    rateOffer: 1950,
    estimatedRpm: 3.75,
    profitMargin: 41.5,
    fmcsaVerified: true,
    chameleonRisk: 'Low',
    daysToPay: 15,
  },
];

export function LoadHubView() {
  const [tabs, setTabs] = useState(['Anywhere → Anywhere']);
  const [activeTabIdx, setActiveTabIdx] = useState(0);

  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [equipment, setEquipment] = useState('All Equipment');
  const [hasSearched, setHasSearched] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const [autoRefresh, setAutoRefresh] = useState(true);
  const [scrollToNew, setScrollToNew] = useState(false);
  const [hideDuplicates, setHideDuplicates] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  const [selectedBrokers, setSelectedBrokers] = useState<string[]>(['Numeo Loads']);
  const [selectedLoad, setSelectedLoad] = useState<LoadItem | null>(null);
  const [offerSent, setOfferSent] = useState(false);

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
    'TruckStop Account',
    'Sylectus',
    'DAT',
    'Numeo Loads',
  ];

  const toggleBroker = (b: string) => {
    setSelectedBrokers((prev) =>
      prev.includes(b) ? prev.filter((x) => x !== b) : [...prev, b],
    );
  };

  const handleSearch = () => {
    setIsLoading(true);
    setHasSearched(true);
    setTimeout(() => {
      setIsLoading(false);
    }, 450);
  };

  const handleReset = () => {
    setOrigin('');
    setDestination('');
    setEquipment('All Equipment');
    setSearchQuery('');
    setHasSearched(false);
  };

  const displayedLoads = SAMPLE_LOADS.filter((item) => {
    if (selectedBrokers.length > 0 && !selectedBrokers.includes('All')) {
      // If specific brokers selected, filter
      const matchesBroker = selectedBrokers.some(
        (b) => item.broker.toLowerCase().includes(b.toLowerCase()) || b === 'Numeo Loads'
      );
      if (!matchesBroker && selectedBrokers.length > 1) return false;
    }
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        item.origin.toLowerCase().includes(q) ||
        item.destination.toLowerCase().includes(q) ||
        item.broker.toLowerCase().includes(q)
      );
    }
    return true;
  });

  return (
    <div className="flex-1 flex flex-col h-screen overflow-hidden bg-white select-none">
      {/* Top Search Tabs Row */}
      <div className="flex items-center gap-1 px-4 pt-3 border-b border-slate-200 bg-white">
        {tabs.map((tab, idx) => (
          <div
            key={idx}
            onClick={() => setActiveTabIdx(idx)}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-t-lg text-xs font-semibold cursor-pointer border-t border-x ${activeTabIdx === idx
                ? 'bg-slate-50 text-slate-900 border-slate-200'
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
          className="p-1.5 text-slate-400 hover:text-slate-700 rounded-md hover:bg-slate-100"
          title="Add search tab"
        >
          <Plus size={14} />
        </button>
      </div>

      {/* Primary Search Controls (Exact replica of Image 3 Row 1) */}
      <div className="p-4 border-b border-slate-200 bg-slate-50/40 space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-7 gap-2 items-center text-xs">
          {/* Origin */}
          <div className="col-span-1 md:col-span-2 flex items-center rounded-xl border border-slate-200 bg-white overflow-hidden shadow-2xs hover:border-slate-300 focus-within:border-[#1D68FE] transition-colors">
            <input
              type="text"
              value={origin}
              onChange={(e) => setOrigin(e.target.value)}
              placeholder="Origin city, state or zone"
              className="flex-1 px-3 py-2 outline-none text-slate-800 placeholder:text-slate-400 font-medium"
            />
            <span className="text-[11px] font-normal text-slate-400 px-2.5 border-l border-slate-100 shrink-0">
              150 mi
            </span>
          </div>

          {/* Destination */}
          <div className="col-span-1 md:col-span-2 flex items-center rounded-xl border border-slate-200 bg-white overflow-hidden shadow-2xs hover:border-slate-300 focus-within:border-[#1D68FE] transition-colors">
            <input
              type="text"
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              placeholder="Destination city, state or zone"
              className="flex-1 px-3 py-2 outline-none text-slate-800 placeholder:text-slate-400 font-medium"
            />
            <span className="text-[11px] font-normal text-slate-400 px-2.5 border-l border-slate-100 shrink-0">
              150 mi
            </span>
          </div>

          {/* Equipment Custom Select */}
          <div className="relative">
            <select
              value={equipment}
              onChange={(e) => setEquipment(e.target.value)}
              className="appearance-none w-full rounded-xl border border-slate-200 bg-white px-3 pr-8 py-2 text-xs font-semibold text-slate-700 outline-none shadow-2xs hover:border-slate-300 focus:border-[#1D68FE] transition-colors cursor-pointer"
            >
              <option>Select equipment</option>
              <option>Vans, Standard (53V)</option>
              <option>Reefers (53R)</option>
              <option>Flatbeds (48F)</option>
              <option>Power Only</option>
              <option>Step Deck</option>
            </select>
            <ChevronDown
              size={14}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none stroke-[2.5]"
            />
          </div>

          {/* Pickup Date */}
          <div className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-slate-700 shadow-2xs cursor-pointer hover:border-slate-300">
            <Calendar size={13} className="text-slate-400 shrink-0" />
            <span className="text-[11px] font-semibold">11/24/2026</span>
          </div>

          {/* Search Button */}
          <button
            onClick={handleSearch}
            className="h-9 flex items-center justify-center gap-1.5 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white py-2 px-4 font-semibold text-xs transition-colors shadow-2xs"
          >
            <Search size={14} />
            <span>Search</span>
          </button>
        </div>

        {/* Secondary Filters Bar (Image 3 Row 2) */}
        <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px] text-slate-600">
          <div className="relative">
            <select className="appearance-none rounded-lg border border-slate-200 bg-white pl-2.5 pr-7 py-1 outline-none text-xs font-medium cursor-pointer">
              <option>Company</option>
            </select>
            <ChevronDown
              size={12}
              className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none"
            />
          </div>

          {/* Toggles */}
          <label className="flex items-center gap-1.5 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="rounded text-blue-600 focus:ring-0"
            />
            <span className="text-xs">Auto Refresh (8s)</span>
          </label>

          <label className="flex items-center gap-1.5 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={scrollToNew}
              onChange={(e) => setScrollToNew(e.target.checked)}
              className="rounded text-blue-600 focus:ring-0"
            />
            <span className="text-xs">Scroll to new</span>
          </label>

          <label className="flex items-center gap-1.5 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={hideDuplicates}
              onChange={(e) => setHideDuplicates(e.target.checked)}
              className="rounded text-blue-600 focus:ring-0"
            />
            <span className="text-xs">Hide duplicates</span>
          </label>

          <div className="relative">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search loads..."
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs outline-none w-32 focus:border-blue-500 font-medium"
            />
          </div>

          <span className="text-slate-300">|</span>

          <input
            type="text"
            placeholder="Min RPM $/mi"
            className="rounded-lg border border-slate-200 bg-white px-2 py-1 w-24 text-xs outline-none font-medium"
          />

          <input
            type="text"
            placeholder="Min Rate $"
            className="rounded-lg border border-slate-200 bg-white px-2 py-1 w-24 text-xs outline-none font-medium"
          />

          <button
            onClick={handleReset}
            className="flex items-center gap-1 text-slate-500 hover:text-slate-800 ml-auto text-xs"
          >
            <RotateCcw size={12} />
            <span>Reset</span>
          </button>
        </div>

        {/* Broker Filter Strip (Exact replica of Image 3 Row 3 with real broker logos) */}
        <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center gap-1.5 text-[11px]">
          <span className="text-slate-400 font-semibold mr-1">
            {selectedBrokers.length} selected broker{selectedBrokers.length !== 1 ? 's' : ''}:
          </span>

          {brokerList.map((b) => {
            const active = selectedBrokers.includes(b);
            return (
              <button
                key={b}
                onClick={() => toggleBroker(b)}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold transition-all border shadow-2xs ${active
                    ? 'bg-[#1D68FE] text-white border-[#1D68FE]'
                    : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                  }`}
              >
                {active ? (
                  <Check size={11} className="stroke-[3]" />
                ) : (
                  <Plus size={11} className="stroke-[3]" />
                )}
                <div className="w-3.5 h-3.5 rounded-full flex items-center justify-center shrink-0">
                  <BrokerLogo name={b} size="sm" showName={false} />
                </div>
                <span>{b}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6 flex flex-col">
        {!hasSearched ? (
          /* Empty / Recent Searches View (Matches Image 3) */
          <div className="flex-1 flex items-center justify-center">
            <div className="max-w-md w-full border border-slate-200 rounded-2xl bg-white p-8 text-center space-y-2 shadow-xs">
              <h3 className="text-sm font-bold text-slate-800">Recent Searches</h3>
              <p className="text-xs text-slate-400">
                No recent searches yet. Start a new search — it'll show up here.
              </p>
              <button
                onClick={handleSearch}
                className="mt-3 h-9 px-5 rounded-xl bg-[#1D68FE] text-white text-xs font-semibold hover:bg-[#1554D1] transition-colors shadow-2xs"
              >
                Load All Live Spot Freight
              </button>
            </div>
          </div>
        ) : isLoading ? (
          /* Skeleton Loading State (Matches user request) */
          <div className="space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <div className="text-xs font-bold text-slate-400">
                Syncing connected loadboards...
              </div>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden divide-y divide-slate-100">
              <LoadRowSkeleton />
              <LoadRowSkeleton />
              <LoadRowSkeleton />
              <LoadRowSkeleton />
            </div>
          </div>
        ) : (
          /* Live Freight Search Results Table */
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="text-xs font-bold text-slate-800">
                Showing {displayedLoads.length} live spot loads from connected boards
              </div>
              <span className="text-[11px] text-emerald-600 font-semibold bg-emerald-50 px-2 py-0.5 rounded-full">
                Live DAT One / Truckstop Feed Active
              </span>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden divide-y divide-slate-100 shadow-2xs">
              {displayedLoads.map((load) => (
                <div
                  key={load.id}
                  onClick={() => {
                    setSelectedLoad(load);
                    setOfferSent(false);
                  }}
                  className={`p-4 flex items-center justify-between gap-4 cursor-pointer hover:bg-blue-50/30 transition-colors ${selectedLoad?.id === load.id ? 'bg-blue-50/50' : ''
                    }`}
                >
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-xl bg-slate-100 border border-slate-200 flex items-center justify-center p-1 shrink-0">
                      <BrokerLogo name={load.broker} size="md" showName={false} />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-slate-900">
                          {load.origin} → {load.destination}
                        </span>
                        <span className="text-[10px] text-slate-400">
                          ({load.distanceMiles} mi)
                        </span>
                        <span className="px-1.5 py-0.2 rounded bg-slate-100 text-[10px] font-semibold text-slate-600">
                          {load.equipment}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-500 mt-0.5 flex items-center gap-2">
                        <span>{load.broker}</span>
                        <span>·</span>
                        <span className="flex items-center gap-0.5 text-emerald-600 font-semibold">
                          <ShieldCheck size={12} /> {load.brokerRating}% credit
                        </span>
                        <span>·</span>
                        <span>Pickup: {load.pickupDate}</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-5 text-right">
                    <div>
                      <div className="text-sm font-extrabold text-slate-900 font-normal">
                        ${load.rateOffer.toLocaleString()}
                      </div>
                      <div className="text-[10px] font-bold text-emerald-600">
                        ${load.estimatedRpm.toFixed(2)}/mi · +{load.profitMargin}% margin
                      </div>
                    </div>

                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedLoad(load);
                        setOfferSent(true);
                      }}
                      className="h-8.5 px-3.5 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white text-xs font-semibold flex items-center gap-1.5 transition-colors shadow-2xs"
                    >
                      <Mail size={13} />
                      <span>1-Click Email</span>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Floating 1-Click Broker Negotiation Drawer */}
      {selectedLoad && (
        <div className="border-t border-slate-200 bg-white p-4 shadow-xl flex items-center justify-between text-xs animate-in slide-in-from-bottom duration-200">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center">
              <TrendingUp size={16} />
            </div>
            <div>
              <div className="font-bold text-slate-900">
                Selected: {selectedLoad.origin} to {selectedLoad.destination} ({selectedLoad.broker})
              </div>
              <div className="text-slate-400 text-[11px]">
                Offered: ${selectedLoad.rateOffer} (${selectedLoad.estimatedRpm}/mi) · Operating Cost: $1.85/mi
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {offerSent ? (
              <span className="text-emerald-600 font-bold flex items-center gap-1">
                <Check size={14} /> Counter-offer email dispatched!
              </span>
            ) : (
              <>
                <button
                  onClick={() =>
                    toast.info(`Rate Confirmation #${selectedLoad.id}`, {
                      description: `${selectedLoad.origin} → ${selectedLoad.destination} (${selectedLoad.broker}) loaded.`,
                    })
                  }
                  className="px-3 py-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 font-semibold"
                >
                  View Details
                </button>
                <button
                  onClick={() => {
                    setOfferSent(true);
                    toast.success('Counter offer dispatched!', {
                      description: `$2,750 all-in offer sent to ${selectedLoad.broker}.`,
                    });
                  }}
                  className="px-4 py-1.5 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white font-semibold flex items-center gap-1.5 shadow-2xs"
                >
                  <Mail size={13} />
                  <span>Send $2,750 Counter Offer</span>
                </button>
              </>
            )}
            <button
              onClick={() => setSelectedLoad(null)}
              className="p-1 text-slate-400 hover:text-slate-700"
            >
              <X size={15} />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
