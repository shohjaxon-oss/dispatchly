import { useState, useEffect, useRef, useCallback } from 'react';
import { AlertCircle, RefreshCw, Route, Calendar, Info } from 'lucide-react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { toast } from 'sonner';
import { getLaneSummaries, type LaneSummary } from '../api/analytics';

export function MarketIntelView() {
  const [lookbackDays, setLookbackDays] = useState<number>(90);
  const [lanes, setLanes] = useState<LaneSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedLane, setSelectedLane] = useState<LaneSummary | null>(null);

  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);

  const loadData = useCallback(async (days: number) => {
    setLoading(true);
    try {
      const data = await getLaneSummaries(days);
      setLanes(data);
      if (data.length > 0 && !selectedLane) {
        setSelectedLane(data[0]);
      }
    } catch (e) {
      console.error('Failed to load lane analytics', e);
      toast.error('Failed to load historical lane rates');
    } finally {
      setLoading(false);
    }
  }, [selectedLane]);

  useEffect(() => {
    loadData(lookbackDays);
  }, [lookbackDays, loadData]);

  useEffect(() => {
    const container = mapContainerRef.current;
    if (!container) return;

    if (mapInstanceRef.current) {
      mapInstanceRef.current.remove();
      mapInstanceRef.current = null;
    }

    const map = L.map(container, {
      center: [39.5, -96.5],
      zoom: 4,
      zoomControl: false,
      attributionControl: false,
    });

    const mapboxToken = import.meta.env.VITE_MAPBOX_TOKEN;
    const tileUrl = mapboxToken
      ? `https://api.mapbox.com/styles/v1/mapbox/light-v11/tiles/{z}/{x}/{y}?access_token=${mapboxToken}`
      : 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png';

    L.tileLayer(tileUrl, {
      subdomains: mapboxToken ? [] : 'abcd',
      tileSize: mapboxToken ? 512 : 256,
      zoomOffset: mapboxToken ? -1 : 0,
      maxZoom: 18,
    }).addTo(map);

    L.control.zoom({ position: 'bottomright' }).addTo(map);
    mapInstanceRef.current = map;

    const rafId = requestAnimationFrame(() => {
      map.invalidateSize();
    });

    const observer =
      typeof ResizeObserver !== 'undefined'
        ? new ResizeObserver(() => map.invalidateSize())
        : null;
    observer?.observe(container);

    return () => {
      cancelAnimationFrame(rafId);
      observer?.disconnect();
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  const totalShipments = lanes.reduce((acc, l) => acc + l.sample_size, 0);
  const sufficientLanes = lanes.filter((l) => !l.insufficient_data);
  const avgRpmValues = sufficientLanes
    .map((l) => l.avg_rpm)
    .filter((rpm): rpm is number => typeof rpm === 'number' && rpm > 0);
  const orgAvgRpm =
    avgRpmValues.length > 0
      ? (avgRpmValues.reduce((a, b) => a + b, 0) / avgRpmValues.length).toFixed(2)
      : null;

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden bg-white dark:bg-[#0B0F17] select-none">
      {/* Top Header Bar */}
      <div className="flex items-center justify-between px-6 py-3 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-[#0B0F17]">
        <div className="flex items-center gap-3">
          <Route size={18} className="text-[#1D68FE]" />
          <div>
            <h1 className="text-sm font-bold text-slate-900 dark:text-white">
              Tenant Lane Rate Intelligence
            </h1>
            <p className="text-[11px] text-slate-500">
              Derived strictly from verified completed & booked shipments. Provenance: tenant_history.
            </p>
          </div>
        </div>

        {/* Lookback Selector */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500 font-medium">Lookback:</span>
          <select
            value={lookbackDays}
            onChange={(e) => setLookbackDays(Number(e.target.value))}
            className="rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-2.5 py-1 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none"
          >
            <option value={30}>Past 30 Days</option>
            <option value={90}>Past 90 Days</option>
            <option value={180}>Past 180 Days</option>
            <option value={365}>Past 365 Days</option>
          </select>

          <button
            onClick={() => loadData(lookbackDays)}
            disabled={loading}
            className="flex items-center gap-1 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-2.5 py-1 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50 disabled:opacity-50"
            title="Refresh historical analytics"
          >
            <RefreshCw size={12} className={loading ? 'opacity-50' : ''} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      <div className="flex-1 flex overflow-hidden relative">
        {/* Left metrics and lane list */}
        <div className="w-84 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-4 space-y-4 overflow-y-auto z-10 flex flex-col">
          {/* Summary Metric Cards */}
          <div className="grid grid-cols-3 gap-2">
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 p-2.5">
              <div className="text-[10px] font-bold text-slate-400 uppercase">Lanes</div>
              <div className="text-base font-bold text-slate-900 dark:text-white">{lanes.length}</div>
            </div>
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 p-2.5">
              <div className="text-[10px] font-bold text-slate-400 uppercase">Loads</div>
              <div className="text-base font-bold text-slate-900 dark:text-white">{totalShipments}</div>
            </div>
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 p-2.5">
              <div className="text-[10px] font-bold text-slate-400 uppercase">Avg RPM</div>
              <div className="text-base font-bold text-slate-900 dark:text-white">
                {orgAvgRpm ? `$${orgAvgRpm}` : '—'}
              </div>
            </div>
          </div>

          {/* Strict provenance disclosure banner */}
          <div className="rounded-xl border border-blue-200 bg-blue-50/70 dark:border-blue-900/40 dark:bg-blue-950/20 p-2.5 text-[11px] text-blue-900 dark:text-blue-300 flex items-start gap-2">
            <Info size={14} className="mt-0.5 shrink-0 text-blue-600" />
            <span>
              Zero fabricated rates. A minimum threshold of <strong>3 shipments</strong> per lane is enforced before statistical medians are published.
            </span>
          </div>

          {/* Lanes List */}
          <div className="flex-1 overflow-y-auto space-y-2">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Active Tenant Lanes ({lanes.length})
            </div>

            {loading ? (
              <div className="space-y-2 p-2">
                {[1,2,3,4].map((i) => (
                  <div key={i} className="rounded-lg border border-[var(--color-border)] p-3 space-y-1.5">
                    <div className="sk h-3 w-32" aria-hidden="true" />
                    <div className="sk h-2.5 w-20" aria-hidden="true" />
                    <div className="sk h-2.5 w-16" aria-hidden="true" />
                  </div>
                ))}
              </div>
            ) : lanes.length === 0 ? (
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900 p-4 text-center text-xs text-slate-500 space-y-1">
                <AlertCircle size={16} className="mx-auto text-amber-500 mb-1" />
                <div className="font-semibold text-slate-700 dark:text-slate-300">No Shipments Found</div>
                <p className="text-[11px]">
                  No loads in booked/delivered status found in the past {lookbackDays} days.
                </p>
              </div>
            ) : (
              lanes.map((lane) => {
                const isSelected =
                  selectedLane?.origin_state === lane.origin_state &&
                  selectedLane?.dest_state === lane.dest_state;
                return (
                  <button
                    key={`${lane.origin_state}-${lane.dest_state}`}
                    onClick={() => setSelectedLane(lane)}
                    className={`w-full text-left rounded-xl p-3 border transition-all text-xs ${
                      isSelected
                        ? 'border-[#1D68FE] bg-blue-50/50 dark:bg-blue-950/30'
                        : 'border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-center justify-between font-bold text-slate-900 dark:text-white">
                      <span>
                        {lane.origin_state} → {lane.dest_state}
                      </span>
                      <span className="text-[10px] font-medium text-slate-400">
                        {lane.sample_size} load{lane.sample_size > 1 ? 's' : ''}
                      </span>
                    </div>

                    <div className="mt-1 flex items-center justify-between text-[11px]">
                      {lane.insufficient_data ? (
                        <span className="text-amber-600 dark:text-amber-400 font-medium">
                          Insufficient Data ({lane.sample_size}/3)
                        </span>
                      ) : (
                        <>
                          <span className="text-emerald-700 dark:text-emerald-400 font-semibold">
                            Median: ${lane.median_rate?.toLocaleString()}
                          </span>
                          <span className="text-slate-500 font-medium">
                            {lane.avg_rpm ? `$${lane.avg_rpm.toFixed(2)}/mi` : '—'}
                          </span>
                        </>
                      )}
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Right Detail Pane over Map */}
        <div className="flex-1 h-full relative overflow-hidden">
          <div ref={mapContainerRef} className="absolute inset-0 w-full h-full z-0" />

          {selectedLane && (
            <div className="absolute top-5 right-5 w-96 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] p-5 z-20 space-y-4 animate-panel-in">
              <div className="flex items-start justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                <div>
                  <div className="text-[10px] font-bold uppercase tracking-wider text-[#1D68FE]">
                    Lane Distribution
                  </div>
                  <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                    {selectedLane.origin_state} → {selectedLane.dest_state}
                  </h2>
                </div>
                <div className="text-right">
                  <div className="text-xs font-bold text-slate-800 dark:text-slate-200">
                    {selectedLane.sample_size} shipment{selectedLane.sample_size > 1 ? 's' : ''}
                  </div>
                  <div className="text-[10px] text-slate-400">
                    {selectedLane.insufficient_data ? 'N < 3 threshold' : 'Sufficient history'}
                  </div>
                </div>
              </div>

              {selectedLane.insufficient_data ? (
                <div className="rounded-xl border border-amber-300 bg-amber-50 dark:border-amber-900 dark:bg-amber-950/30 p-3 text-xs text-amber-950 dark:text-amber-200 space-y-1">
                  <div className="font-bold flex items-center gap-1.5">
                    <AlertCircle size={14} className="text-amber-600" />
                    <span>Insufficient Statistical Confidence</span>
                  </div>
                  <p className="text-[11px] leading-relaxed">
                    This lane has {selectedLane.sample_size} shipment(s) in the selected {lookbackDays}-day lookback window.
                    The platform requires at least 3 completed shipments before generating median rate and percentile distributions.
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="rounded-lg border border-slate-200 dark:border-slate-800 p-2.5">
                      <div className="text-[10px] text-slate-400 uppercase font-semibold">Median Rate</div>
                      <div className="text-base font-bold text-emerald-600 dark:text-emerald-400">
                        ${selectedLane.median_rate?.toLocaleString()}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 dark:border-slate-800 p-2.5">
                      <div className="text-[10px] text-slate-400 uppercase font-semibold">Average RPM</div>
                      <div className="text-base font-bold text-slate-900 dark:text-white">
                        {selectedLane.avg_rpm ? `$${selectedLane.avg_rpm.toFixed(2)}/mi` : '—'}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 dark:border-slate-800 p-2.5">
                      <div className="text-[10px] text-slate-400 uppercase font-semibold">25th Percentile</div>
                      <div className="text-sm font-semibold text-slate-800 dark:text-slate-200">
                        {selectedLane.p25_rate ? `$${selectedLane.p25_rate.toLocaleString()}` : '—'}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 dark:border-slate-800 p-2.5">
                      <div className="text-[10px] text-slate-400 uppercase font-semibold">75th Percentile</div>
                      <div className="text-sm font-semibold text-slate-800 dark:text-slate-200">
                        {selectedLane.p75_rate ? `$${selectedLane.p75_rate.toLocaleString()}` : '—'}
                      </div>
                    </div>
                  </div>

                  <div className="rounded-lg border border-slate-200 dark:border-slate-800 p-2.5 text-xs text-slate-600 dark:text-slate-400 space-y-1">
                    <div className="flex justify-between">
                      <span>Rate Range:</span>
                      <strong className="text-slate-800 dark:text-slate-200">
                        ${selectedLane.min_rate?.toLocaleString()} – ${selectedLane.max_rate?.toLocaleString()}
                      </strong>
                    </div>
                    {selectedLane.earliest_date && (
                      <div className="flex items-center gap-1 text-[10px] text-slate-400 pt-1 border-t border-slate-100 dark:border-slate-800">
                        <Calendar size={11} />
                        <span>
                          Shipment window: {new Date(selectedLane.earliest_date).toLocaleDateString()} –{' '}
                          {selectedLane.latest_date ? new Date(selectedLane.latest_date).toLocaleDateString() : 'Now'}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              )}

              <div className="text-[10px] text-slate-400 border-t border-slate-100 dark:border-slate-800 pt-2 flex items-center justify-between">
                <span>Source: {selectedLane.source}</span>
                <span>Audit Verified</span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
