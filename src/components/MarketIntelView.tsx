import { useState, useEffect, useRef } from 'react';
import { Layers, X, AlertCircle, RefreshCw, ChevronDown } from 'lucide-react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { toast } from 'sonner';

interface LaneData {
  dest: string;
  rate: number;
  volume: string;
  hasData: boolean;
}

interface MarketData {
  id: string;
  name: string;
  state: string;
  lat: number;
  lng: number;
  rate: number;
  loadsPerDay: number;
  rank: string;
  truckType: string;
  lanes: LaneData[];
}

const MARKETS: MarketData[] = [
  {
    id: 'eckley-co',
    name: 'Eckley, CO',
    state: 'CO',
    lat: 40.1130,
    lng: -102.4899,
    rate: 2.61,
    loadsPerDay: 11,
    rank: '#1,684 of 2,602 areas',
    truckType: 'Vans, Standard (not specified)',
    lanes: [
      { dest: 'Chicago, IL', rate: 2.13, volume: '7.4/day', hasData: true },
      { dest: 'Hutchins, TX', rate: 2.13, volume: '7/day', hasData: true },
    ],
  },
  {
    id: 'dunmor-ky',
    name: 'Dunmor, KY',
    state: 'KY',
    lat: 37.0789,
    lng: -87.0142,
    rate: 4.88,
    loadsPerDay: 0.7,
    rank: '#2,564 of 2,602 areas',
    truckType: 'Vans, Standard (not specified)',
    lanes: [],
  },
  {
    id: 'clanton-al',
    name: 'Clanton, AL',
    state: 'AL',
    lat: 32.8385,
    lng: -86.6289,
    rate: 12.00,
    loadsPerDay: 48,
    rank: '#1 of 2,602 areas',
    truckType: 'Vans, Standard',
    lanes: [
      { dest: 'Atlanta, GA', rate: 8.50, volume: '18/day', hasData: true },
      { dest: 'Charlotte, NC', rate: 6.20, volume: '12/day', hasData: true },
    ],
  },
  {
    id: 'cowdrey-co',
    name: 'Cowdrey, CO',
    state: 'CO',
    lat: 40.8633,
    lng: -106.3142,
    rate: 11.88,
    loadsPerDay: 4.2,
    rank: '#2 of 2,602 areas',
    truckType: 'Vans, Standard',
    lanes: [{ dest: 'Denver, CO', rate: 9.10, volume: '3/day', hasData: true }],
  },
  {
    id: 'sperryville-va',
    name: 'Sperryville, VA',
    state: 'VA',
    lat: 38.6587,
    lng: -78.2253,
    rate: 10.86,
    loadsPerDay: 8.5,
    rank: '#3 of 2,602 areas',
    truckType: 'Vans, Standard',
    lanes: [{ dest: 'Richmond, VA', rate: 7.40, volume: '5/day', hasData: true }],
  },
  {
    id: 'floresville-tx',
    name: 'Floresville, TX',
    state: 'TX',
    lat: 29.1333,
    lng: -98.1561,
    rate: 10.70,
    loadsPerDay: 14.1,
    rank: '#4 of 2,602 areas',
    truckType: 'Vans, Standard',
    lanes: [{ dest: 'Houston, TX', rate: 8.20, volume: '11/day', hasData: true }],
  },
  {
    id: 'toyah-tx',
    name: 'Toyah, TX',
    state: 'TX',
    lat: 31.3146,
    lng: -103.7924,
    rate: 10.38,
    loadsPerDay: 6.8,
    rank: '#5 of 2,602 areas',
    truckType: 'Vans, Standard',
    lanes: [{ dest: 'El Paso, TX', rate: 7.90, volume: '4/day', hasData: true }],
  },
  {
    id: 'saint-cloud-fl',
    name: 'Saint Cloud, FL',
    state: 'FL',
    lat: 28.2489,
    lng: -81.2812,
    rate: 9.71,
    loadsPerDay: 22.0,
    rank: '#6 of 2,602 areas',
    truckType: 'Vans, Standard',
    lanes: [{ dest: 'Atlanta, GA', rate: 6.80, volume: '14/day', hasData: true }],
  },
  {
    id: 'wilmington-vt',
    name: 'Wilmington, VT',
    state: 'VT',
    lat: 42.8712,
    lng: -72.8715,
    rate: 9.30,
    loadsPerDay: 5.1,
    rank: '#7 of 2,602 areas',
    truckType: 'Vans, Standard',
    lanes: [{ dest: 'Albany, NY', rate: 7.10, volume: '3/day', hasData: true }],
  },
];

// Generate dense US honeycomb freight points matching Images 4 & 5
function generateUSGridPoints() {
  const points: { lat: number; lng: number; rate: number }[] = [];
  // Grid bounds for contiguous US
  for (let lat = 26.0; lat <= 48.0; lat += 1.1) {
    for (let lng = -123.0; lng <= -70.0; lng += 1.3) {
      // Rough mask for contiguous US
      const isInsideUS =
        (lat >= 26 && lat <= 30 && lng >= -98 && lng <= -80) || // South / Florida / Gulf
        (lat >= 30 && lat <= 37 && lng >= -106 && lng <= -75) || // Southern tier / Texas
        (lat >= 37 && lat <= 43 && lng >= -122 && lng <= -70) || // Midwest / Mid-Atlantic / Central
        (lat >= 43 && lat <= 49 && lng >= -124 && lng <= -68);   // Northern tier

      if (isInsideUS) {
        // Rate distribution based on geography: East/Northeast/Upper Midwest higher (blue), Plains/Southwest moderate/tan
        let baseRate = 2.4;
        if (lng > -88 && lat > 38) baseRate = 3.9; // Northeast / Great Lakes
        else if (lng > -90 && lat <= 35) baseRate = 3.4; // Southeast
        else if (lng < -110 && lat > 40) baseRate = 3.2; // Northwest
        else if (lat < 33) baseRate = 2.6; // Deep south/TX border

        const jitter = Math.sin(lat * 3 + lng * 2) * 0.9;
        const rate = Math.max(1.9, Number((baseRate + jitter).toFixed(2)));
        points.push({ lat, lng, rate });
      }
    }
  }
  return points;
}

const HONEYCOMB_POINTS = generateUSGridPoints();

export function MarketIntelView() {
  const [subTab, setSubTab] = useState<'pay' | 'volume'>('pay');
  const [period, setPeriod] = useState('Last 14 days');
  const [renderingMode, setRenderingMode] = useState<'flat' | '3d'>('flat');
  const [direction, setDirection] = useState<'outbound' | 'inbound'>('outbound');
  const [areaSize, setAreaSize] = useState<'area' | 'region' | 'wide'>('area');
  const [selectedMarket, setSelectedMarket] = useState<MarketData | null>(MARKETS[0]);

  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const routeLinesGroupRef = useRef<L.LayerGroup | null>(null);

  // Hexagon color scale matching Image 4 & 5
  const getHexColor = (rate: number) => {
    if (rate >= 4.0) return '#2563EB'; // Rich blue (pays more)
    if (rate >= 3.4) return '#3B82F6'; // Blue
    if (rate >= 3.0) return '#93C5FD'; // Light blue
    if (rate >= 2.6) return '#F1F5F9'; // Light gray/cream (middle)
    if (rate >= 2.3) return '#FDBA74'; // Soft orange/tan
    return '#E29A5B'; // Tan/brown (pays less)
  };

  useEffect(() => {
    if (!mapContainerRef.current) return;

    // Clean up if map already exists
    if (mapInstanceRef.current) {
      mapInstanceRef.current.remove();
      mapInstanceRef.current = null;
    }

    // Initialize Leaflet map
    const map = L.map(mapContainerRef.current, {
      center: [39.5, -96.5],
      zoom: 4.8,
      zoomControl: false,
      attributionControl: false,
    });

    // Tile layer: uses Mapbox Light if token provided, otherwise CARTO Positron Light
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

    // Zoom control on bottom right
    L.control.zoom({ position: 'bottomright' }).addTo(map);

    const routesGroup = L.layerGroup().addTo(map);
    routeLinesGroupRef.current = routesGroup;

    // Render dense Honeycomb grid markers
    HONEYCOMB_POINTS.forEach((pt) => {
      const color = getHexColor(pt.rate);
      L.circleMarker([pt.lat, pt.lng], {
        radius: 6,
        fillColor: color,
        color: '#FFFFFF',
        weight: 0.5,
        opacity: 0.8,
        fillOpacity: 0.85,
      }).addTo(map);
    });

    // Render primary market nodes
    MARKETS.forEach((m) => {
      const isSelected = selectedMarket?.id === m.id;
      const marker = L.circleMarker([m.lat, m.lng], {
        radius: isSelected ? 10 : 8,
        fillColor: isSelected ? '#0F172A' : getHexColor(m.rate),
        color: '#FFFFFF',
        weight: 2,
        opacity: 1,
        fillOpacity: 1,
      }).addTo(map);

      marker.bindTooltip(
        `<div style="font-family: inherit; font-size: 11px; padding: 2px 4px;">
           <b>${m.name}</b><br/>
           Median: <b>$${m.rate.toFixed(2)}/mi</b> (${m.loadsPerDay} loads/day)
         </div>`,
        { direction: 'top', className: 'rounded-xl shadow-lg border border-slate-200 bg-white' }
      );

      marker.on('click', () => {
        setSelectedMarket(m);
      });
    });

    mapInstanceRef.current = map;

    // Ensure Leaflet recalculates dimensions properly after mounting
    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 250);

    const handleResize = () => {
      map.invalidateSize();
    };
    window.addEventListener('resize', handleResize);

    return () => {
      clearTimeout(timer);
      window.removeEventListener('resize', handleResize);
      map.remove();
      mapInstanceRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Redraw route lines and destination dots when selectedMarket changes
  useEffect(() => {
    if (!mapInstanceRef.current || !routeLinesGroupRef.current || !selectedMarket) return;

    routeLinesGroupRef.current.clearLayers();

    const DEST_COORDS: Record<string, [number, number]> = {
      'Chicago, IL': [41.8781, -87.6298],
      'Hutchins, TX': [32.6432, -96.7119],
      'Atlanta, GA': [33.7490, -84.3880],
      'Charlotte, NC': [35.2271, -80.8431],
      'Denver, CO': [39.7392, -104.9903],
      'Richmond, VA': [37.5407, -77.4360],
      'Houston, TX': [29.7604, -95.3698],
      'El Paso, TX': [31.7619, -106.4850],
      'Albany, NY': [42.6526, -73.7562],
    };

    // Draw solid selected center marker
    L.circleMarker([selectedMarket.lat, selectedMarket.lng], {
      radius: 9,
      fillColor: '#0F172A',
      color: '#FFFFFF',
      weight: 2.5,
      fillOpacity: 1,
    }).addTo(routeLinesGroupRef.current);

    // Draw Pink Polyline connecting to destination markets (matching Image 4)
    selectedMarket.lanes.forEach((lane) => {
      const destCoord = DEST_COORDS[lane.dest];
      if (destCoord) {
        // Pink connection line
        L.polyline([[selectedMarket.lat, selectedMarket.lng], destCoord], {
          color: '#E11D48',
          weight: 3.5,
          opacity: 0.85,
        }).addTo(routeLinesGroupRef.current!);

        // Destination dot
        L.circleMarker(destCoord, {
          radius: 5.5,
          fillColor: '#E11D48',
          color: '#FFFFFF',
          weight: 2,
          fillOpacity: 1,
        }).addTo(routeLinesGroupRef.current!);
      }
    });
  }, [selectedMarket]);

  return (
    <div className="flex-1 flex flex-col h-screen overflow-hidden bg-white select-none">
      {/* Top Tabs ($ Pay vs Freight volume) */}
      <div className="flex items-center gap-6 px-6 pt-3 border-b border-slate-200 bg-white">
        <button
          onClick={() => setSubTab('pay')}
          className={`flex items-center gap-1.5 pb-2.5 text-xs font-bold transition-all border-b-2 ${subTab === 'pay'
              ? 'text-[#1D68FE] border-[#1D68FE]'
              : 'text-slate-400 border-transparent hover:text-slate-700'
            }`}
        >
          <span>$ Pay</span>
        </button>

        <button
          onClick={() => setSubTab('volume')}
          className={`flex items-center gap-1.5 pb-2.5 text-xs font-bold transition-all border-b-2 ${subTab === 'volume'
              ? 'text-[#1D68FE] border-[#1D68FE]'
              : 'text-slate-400 border-transparent hover:text-slate-700'
            }`}
        >
          <span>Freight volume</span>
        </button>
      </div>

      {/* Main Intel Map Area */}
      <div className="flex-1 flex overflow-hidden relative">
        {/* Left Filter Sidebar matching Images 4 & 5 */}
        <div className="w-72 border-r border-slate-200 bg-white p-5 space-y-4 overflow-y-auto z-10 shadow-2xs">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-800">
              Filters
            </span>
            <Layers size={14} className="text-slate-400" />
          </div>

          {/* Period Select */}
          <div className="space-y-1">
            <label className="text-[11px] font-semibold text-slate-400">Period</label>
            <div className="relative">
              <select
                value={period}
                onChange={(e) => setPeriod(e.target.value)}
                className="appearance-none w-full rounded-xl border border-slate-200 bg-white px-3 pr-8 py-2 text-xs font-semibold text-slate-800 outline-none shadow-2xs hover:border-slate-300 focus:border-[#1D68FE] transition-colors cursor-pointer"
              >
                <option>Last 14 days</option>
                <option>Last 7 days</option>
                <option>Last 30 days</option>
              </select>
              <ChevronDown
                size={14}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none stroke-[2.5]"
              />
            </div>
            <span className="text-[10px] text-slate-400 block pt-0.5">
              🕒 updated 56 minutes ago
            </span>
          </div>

          {/* Rendering Mode */}
          <div className="space-y-1.5">
            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
              Rendering Mode
            </label>
            <div className="grid grid-cols-2 gap-1 bg-slate-100 p-1 rounded-xl">
              <button
                onClick={() => setRenderingMode('flat')}
                className={`py-1.5 rounded-lg text-xs font-semibold transition-all ${renderingMode === 'flat'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-500 hover:text-slate-800'
                  }`}
              >
                Flat Heat
              </button>
              <button
                onClick={() => setRenderingMode('3d')}
                className={`py-1.5 rounded-lg text-xs font-semibold transition-all ${renderingMode === '3d'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-500 hover:text-slate-800'
                  }`}
              >
                3D Bars
              </button>
            </div>
          </div>

          {/* Truck Type Input */}
          <div className="space-y-1">
            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
              Truck Type
            </label>
            <input
              type="text"
              readOnly
              value="Vans, Standard (not s..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs font-medium text-slate-700 outline-none cursor-default"
            />
          </div>

          {/* Direction */}
          <div className="space-y-1.5">
            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
              Direction
            </label>
            <div className="grid grid-cols-2 gap-1 bg-slate-100 p-1 rounded-xl">
              <button
                onClick={() => setDirection('outbound')}
                className={`py-1.5 rounded-lg text-xs font-semibold transition-all ${direction === 'outbound'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-500 hover:text-slate-800'
                  }`}
              >
                Outbound
              </button>
              <button
                onClick={() => setDirection('inbound')}
                className={`py-1.5 rounded-lg text-xs font-semibold transition-all ${direction === 'inbound'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-500 hover:text-slate-800'
                  }`}
              >
                Inbound
              </button>
            </div>
          </div>

          {/* Area Size */}
          <div className="space-y-1.5">
            <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
              Area Size ⓘ
            </label>
            <div className="grid grid-cols-3 gap-1 bg-slate-100 p-1 rounded-xl">
              <button
                onClick={() => setAreaSize('area')}
                className={`py-1.5 rounded-lg text-xs font-semibold transition-all ${areaSize === 'area'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-500 hover:text-slate-800'
                  }`}
              >
                Area
              </button>
              <button
                onClick={() => setAreaSize('region')}
                className={`py-1.5 rounded-lg text-xs font-semibold transition-all ${areaSize === 'region'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-500 hover:text-slate-800'
                  }`}
              >
                Region
              </button>
              <button
                onClick={() => setAreaSize('wide')}
                className={`py-1.5 rounded-lg text-xs font-semibold transition-all ${areaSize === 'wide'
                    ? 'bg-white text-slate-900 shadow-2xs'
                    : 'text-slate-500 hover:text-slate-800'
                  }`}
              >
                Wide
              </button>
            </div>
          </div>

          {/* Market Overview Statistics Card */}
          <div className="pt-2 border-t border-slate-100 space-y-2">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
              Market Overview
            </span>

            <div className="rounded-xl border border-slate-200/80 bg-slate-50/50 p-2.5 space-y-0.5">
              <div className="text-[10px] font-bold text-slate-400 uppercase">Areas</div>
              <div className="text-lg font-bold text-slate-900 font-normal">2,602</div>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-slate-50/50 p-2.5 space-y-0.5">
              <div className="text-[10px] font-bold text-[#1D68FE] uppercase">Loads A Day</div>
              <div className="text-lg font-bold text-slate-900 font-normal">469,379</div>
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-slate-50/50 p-2.5 space-y-0.5">
              <div className="text-[10px] font-bold text-emerald-600 uppercase">Avg $/mi</div>
              <div className="text-lg font-bold text-slate-900 font-normal">$3.49</div>
            </div>

            <button
              onClick={() =>
                toast.success('Market intel refreshed', {
                  description: 'Updated with latest DAT One & FMCSA freight indexes.',
                })
              }
              className="w-full py-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors shadow-2xs"
            >
              <RefreshCw size={12} />
              <span>Refresh</span>
            </button>
          </div>
        </div>

        {/* Live Leaflet Map Container */}
        <div className="flex-1 h-full relative overflow-hidden">
          <div ref={mapContainerRef} className="absolute inset-0 w-full h-full z-0" />

          {/* Floating Top Right: Best paying areas (Matching Image 4) */}
          {!selectedMarket && (
            <div className="absolute top-5 right-5 w-72 rounded-2xl border border-slate-200 bg-white/95 backdrop-blur-sm p-4 shadow-xl z-20 space-y-2.5">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <span className="text-xs font-bold text-slate-900">Best paying areas</span>
                <span className="text-[10px] text-slate-400 font-medium">median $/mi</span>
              </div>
              <div className="space-y-1.5 text-xs">
                {MARKETS.slice(2, 9).map((area, i) => (
                  <div
                    key={area.id}
                    onClick={() => setSelectedMarket(area)}
                    className="flex items-center justify-between p-1.5 rounded-lg hover:bg-blue-50/50 cursor-pointer transition-colors"
                  >
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] font-bold text-slate-400 w-3">{i + 1}</span>
                      <span className="font-semibold text-slate-800">{area.name}</span>
                    </div>
                    <span className="font-normal font-bold text-slate-900">
                      ${area.rate.toFixed(2)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Floating Selected Market Drawer (Matching Images 4 & 5) */}
          {selectedMarket && (
            <div className="absolute top-5 right-5 w-80 rounded-2xl border border-slate-200 bg-white/95 backdrop-blur-sm p-4 shadow-xl z-20 space-y-3.5 animate-in fade-in slide-in-from-right-4 duration-200">
              <div className="flex items-start justify-between border-b border-slate-100 pb-2.5">
                <div>
                  <h3 className="text-sm font-bold text-slate-900">{selectedMarket.name}</h3>
                  <p className="text-[11px] text-slate-400">{selectedMarket.truckType}</p>
                </div>
                <button
                  onClick={() => setSelectedMarket(null)}
                  className="p-1 text-slate-400 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition-colors"
                  title="Close market"
                >
                  <X size={14} />
                </button>
              </div>

              {/* Stat Boxes */}
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
                  <span className="text-[10px] font-bold text-slate-400 uppercase block">
                    Loads Leaving / Day
                  </span>
                  <span className="text-base font-extrabold text-slate-900 font-normal">
                    {selectedMarket.loadsPerDay}
                  </span>
                  <span className="text-[9px] text-slate-400 block mt-0.5 truncate">
                    {selectedMarket.rank}
                  </span>
                </div>

                <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
                  <span className="text-[10px] font-bold text-slate-400 uppercase block">
                    Median Pay
                  </span>
                  <span className="text-base font-extrabold text-slate-900 font-normal">
                    ${selectedMarket.rate.toFixed(2)}
                  </span>
                  <span className="text-[9px] text-slate-400 block mt-0.5">
                    per mile, last 14 days
                  </span>
                </div>
              </div>

              {/* Book Now Live Banner */}
              <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200/70 text-[11px] text-slate-600 space-y-1">
                <span className="font-bold text-slate-800 flex items-center gap-1.5 text-[10px] uppercase">
                  <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping inline-block" />
                  Book Now Live
                </span>
                <p className="text-slate-400 text-[10px] leading-tight">
                  No Vans, Standard (not specified) loads posted out of this area right now.
                </p>
              </div>

              {/* Where Freight From Here Goes */}
              <div className="space-y-2">
                <div className="flex items-center justify-between text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  <span>Where freight from here goes</span>
                  <span>last 14 days · by median $/mi</span>
                </div>

                {selectedMarket.lanes.length > 0 ? (
                  <div className="space-y-1.5 text-xs">
                    {selectedMarket.lanes.map((lane, i) => (
                      <div
                        key={i}
                        className="flex items-center justify-between p-2 rounded-xl bg-slate-50 hover:bg-blue-50/40 transition-colors"
                      >
                        <span className="font-semibold text-slate-800">→ {lane.dest}</span>
                        <div className="text-right font-normal">
                          <div className="font-bold text-slate-900">${lane.rate.toFixed(2)}</div>
                          <div className="text-[10px] text-slate-400">{lane.volume}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  /* Dunmor, KY empty state matching Image 5 */
                  <div className="p-4 rounded-xl border border-dashed border-slate-200 flex flex-col items-center justify-center text-center text-slate-400 text-xs space-y-1.5">
                    <AlertCircle size={18} className="text-slate-300" />
                    <span>Not enough market data out of this area.</span>
                  </div>
                )}
              </div>

              {/* Quick toggle between Eckley, CO & Dunmor, KY to see Image 4 & 5 replicas */}
              <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-slate-400">
                <span>View screenshots:</span>
                <div className="flex gap-1.5">
                  <button
                    onClick={() => setSelectedMarket(MARKETS[0])}
                    className={`px-2 py-0.5 rounded font-bold ${selectedMarket.id === 'eckley-co' ? 'bg-[#1D68FE] text-white' : 'bg-slate-100'
                      }`}
                  >
                    Eckley, CO (Image 4)
                  </button>
                  <button
                    onClick={() => setSelectedMarket(MARKETS[1])}
                    className={`px-2 py-0.5 rounded font-bold ${selectedMarket.id === 'dunmor-ky' ? 'bg-[#1D68FE] text-white' : 'bg-slate-100'
                      }`}
                  >
                    Dunmor, KY (Image 5)
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Floating Bottom Left: Median Pay per mile Legend (Matching Image 4 & 5) */}
          <div className="absolute bottom-6 left-6 rounded-2xl border border-slate-200/90 bg-white/95 backdrop-blur-sm p-3.5 shadow-lg z-20 space-y-2 w-72">
            <div className="text-xs font-bold text-slate-800">
              Median pay per mile · last 14 days
            </div>
            <div className="flex items-center justify-between text-[10px] font-semibold text-slate-400">
              <span>Pays less</span>
              <span>Pays more</span>
            </div>
            {/* Color Gradient Bar */}
            <div className="h-2 w-full rounded-full bg-gradient-to-r from-[#E29A5B] via-[#F1F5F9] to-[#2563EB]" />
            <div className="flex items-center justify-between text-[10px] font-normal text-slate-500 font-semibold">
              <span>$2.04</span>
              <span className="text-[9px] font-sans text-slate-400 font-normal">
                Middle is the typical area
              </span>
              <span>$4.58</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
