import { useState } from 'react';
import { Radio, MapPin } from 'lucide-react';

export function LoadRadarView() {
  const [radarActive, setRadarActive] = useState(true);

  const radarSignals = [
    {
      id: 'RAD-1',
      truck: 'Unit 14 (Dry Van 53ft)',
      location: 'Joliet, IL',
      status: 'Empty & Ready',
      targetLanes: ['Dallas, TX', 'Atlanta, GA', 'Kansas City, MO'],
      hotMatches: 4,
      avgSurgeRpm: '$3.15',
    },
    {
      id: 'RAD-2',
      truck: 'Unit 28 (Reefer 53ft)',
      location: 'Atlanta, GA',
      status: 'Empty & Ready',
      targetLanes: ['Miami, FL', 'Orlando, FL', 'Charlotte, NC'],
      hotMatches: 7,
      avgSurgeRpm: '$3.40',
    },
    {
      id: 'RAD-3',
      truck: 'Unit 33 (Dry Van 53ft)',
      location: 'Los Angeles, CA',
      status: 'En route (Empty in 2h)',
      targetLanes: ['Phoenix, AZ', 'Las Vegas, NV', 'Salt Lake City, UT'],
      hotMatches: 3,
      avgSurgeRpm: '$3.28',
    },
  ];

  return (
    <div className="flex-1 max-w-5xl mx-auto px-6 py-8 space-y-6 select-none overflow-y-auto">
      <div className="flex items-center justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Radio className="text-blue-600 animate-pulse" size={20} />
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Numeo Load Radar
            </h1>
          </div>
          <p className="text-sm text-slate-500">
            Automated background radar matching your empty trucks with high-paying spot market freight
          </p>
        </div>

        <button
          onClick={() => setRadarActive(!radarActive)}
          className={`px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-2 transition-colors ${radarActive
              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
              : 'bg-slate-100 text-slate-500'
            }`}
        >
          <span className={`w-2 h-2 rounded-full ${radarActive ? 'bg-emerald-500 animate-ping' : 'bg-slate-400'}`} />
          <span>{radarActive ? 'Radar Scanning Active' : 'Radar Paused'}</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {radarSignals.map((item) => (
          <div
            key={item.id}
            className="rounded-2xl border border-slate-200 bg-white p-5 space-y-4 shadow-xs hover:border-blue-400 transition-all cursor-pointer"
          >
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-sm font-bold text-slate-900">{item.truck}</h3>
                <div className="flex items-center gap-1 text-xs text-slate-500 mt-0.5">
                  <MapPin size={12} className="text-slate-400" />
                  <span>{item.location}</span>
                </div>
              </div>
              <span className="bg-blue-50 text-blue-700 text-[10px] font-bold px-2 py-0.5 rounded-full">
                {item.status}
              </span>
            </div>

            <div className="p-3 bg-slate-50 rounded-xl space-y-1.5 text-xs">
              <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">
                Targeted Reload Lanes
              </span>
              <div className="flex flex-wrap gap-1">
                {item.targetLanes.map((lane) => (
                  <span key={lane} className="bg-white border border-slate-200 px-2 py-0.5 rounded-md font-medium text-slate-700">
                    {lane}
                  </span>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between text-xs pt-1 border-t border-slate-100">
              <span className="text-slate-500">Live Matches: <strong className="text-blue-600">{item.hotMatches} loads</strong></span>
              <span className="font-normal font-bold text-slate-900">{item.avgSurgeRpm}/mi avg</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
