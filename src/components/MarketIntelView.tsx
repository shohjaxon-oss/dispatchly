import { useState, useEffect, useRef } from 'react';
import { Layers, X, AlertCircle, RefreshCw } from 'lucide-react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { toast } from 'sonner';
import { DEMO_MARKETS, type DemoMarketArea } from '../demo/demoSeeds';

const IS_DEMO = import.meta.env.VITE_DEMO_MODE === 'true';

export function MarketIntelView() {
  const [subTab, setSubTab] = useState<'pay' | 'volume'>('pay');
  const [selectedMarket, setSelectedMarket] = useState<DemoMarketArea | null>(
    IS_DEMO ? DEMO_MARKETS[0] : null,
  );

  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);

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

    if (IS_DEMO) {
      DEMO_MARKETS.forEach((m) => {
        const marker = L.circleMarker([m.lat, m.lng], {
          radius: 8,
          fillColor: '#1D68FE',
          color: '#FFFFFF',
          weight: 2,
          opacity: 1,
          fillOpacity: 1,
        }).addTo(map);

        marker.on('click', () => setSelectedMarket(m));
      });
    }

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

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden bg-white dark:bg-[#0B0F17] select-none">
      <div className="flex items-center gap-6 px-6 pt-3 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-[#0B0F17]">
        <button
          onClick={() => setSubTab('pay')}
          className={`flex items-center gap-1.5 pb-2.5 text-xs font-bold transition-all border-b-2 ${
            subTab === 'pay'
              ? 'text-[#1D68FE] border-[#1D68FE]'
              : 'text-slate-400 border-transparent hover:text-slate-700'
          }`}
        >
          <span>$ Pay</span>
        </button>

        <button
          onClick={() => setSubTab('volume')}
          className={`flex items-center gap-1.5 pb-2.5 text-xs font-bold transition-all border-b-2 ${
            subTab === 'volume'
              ? 'text-[#1D68FE] border-[#1D68FE]'
              : 'text-slate-400 border-transparent hover:text-slate-700'
          }`}
        >
          <span>Freight volume</span>
        </button>
      </div>

      <div className="flex-1 flex overflow-hidden relative">
        <div className="w-72 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111827] p-5 space-y-4 overflow-y-auto z-10">
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-800 dark:text-slate-200">
              Market Overview
            </span>
            <Layers size={14} className="text-slate-400" />
          </div>

          <div className="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900 p-2.5 space-y-0.5">
            <div className="text-[10px] font-bold text-slate-400 uppercase">Areas</div>
            <div className="text-lg font-bold text-slate-900 dark:text-white">
              {IS_DEMO ? DEMO_MARKETS.length : '0'}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900 p-2.5 space-y-0.5">
            <div className="text-[10px] font-bold text-slate-400 uppercase">Avg $/mi</div>
            <div className="text-lg font-bold text-slate-900 dark:text-white">
              {IS_DEMO ? '$2.61 (Demo)' : 'Not enough data'}
            </div>
          </div>

          <button
            onClick={() =>
              toast.info('Market Intel backend not connected yet', {
                description: 'Lane medians from tenant historical loads arrive in Step 06.',
              })
            }
            className="w-full py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-xs font-semibold flex items-center justify-center gap-1.5"
          >
            <RefreshCw size={12} />
            <span>Refresh</span>
          </button>
        </div>

        <div className="flex-1 h-full relative overflow-hidden">
          <div ref={mapContainerRef} className="absolute inset-0 w-full h-full z-0" />

          {!IS_DEMO && (
            <div className="absolute top-5 right-5 w-80 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-[#111827]/95 p-5 shadow-xl z-20 space-y-2">
              <div className="flex items-center gap-2 text-xs font-bold text-slate-900 dark:text-white">
                <AlertCircle size={15} className="text-amber-500" />
                <span>Market Intel not connected yet</span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
                No fabricated lane rates are shown. Market medians are computed strictly from verified tenant load history in Step 06.
              </p>
            </div>
          )}

          {IS_DEMO && selectedMarket && (
            <div className="absolute top-5 right-5 w-80 rounded-2xl border border-slate-200 bg-white/95 p-4 shadow-xl z-20 space-y-3">
              <div className="flex items-start justify-between border-b border-slate-100 pb-2">
                <div>
                  <h3 className="text-sm font-bold text-slate-900">{selectedMarket.name}</h3>
                  <p className="text-[11px] text-slate-400">{selectedMarket.truckType}</p>
                </div>
                <button
                  onClick={() => setSelectedMarket(null)}
                  className="p-1 text-slate-400 hover:text-slate-700 rounded-lg"
                >
                  <X size={14} />
                </button>
              </div>
              <div className="text-xs text-slate-600">
                Demo median: <strong>${selectedMarket.rate.toFixed(2)}/mi</strong>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
