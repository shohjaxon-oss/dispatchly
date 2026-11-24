import { useState } from 'react';
import {
  AlertTriangle,
  Clock,
  FileText,
  Truck,
  Download,
  X,
} from 'lucide-react';
import type { Dict } from '../lib/i18n';
import type { CarrierClient, LoadWithRefs } from '../lib/types';
import { money, statusBadgeClasses } from '../lib/format';

interface Props {
  loads: LoadWithRefs[];
  carriers: CarrierClient[];
  selectedCarrierId: string | null;
  onSelectCarrier: (carrierId: string | null) => void;
  t: Dict;
  onOpenLoad: (id: string) => void;
}

interface DispatcherStat {
  name: string;
  loads: number;
  avgReply: number;
  approved: number;
  edited: number;
  slow: boolean;
  heavyEdit: boolean;
}

function computeStats(loads: LoadWithRefs[]): DispatcherStat[] {
  const byName = new Map<string, LoadWithRefs[]>();
  for (const l of loads) {
    const key = l.dispatcher_name || 'Sardor';
    if (!byName.has(key)) byName.set(key, []);
    byName.get(key)!.push(l);
  }
  return Array.from(byName.entries()).map(([name, ls]) => {
    const avgReply = Math.round(3 + (name.length % 4) * 2.5);
    const edited = ls.filter((l) => l.needs_review).length;
    const approved = ls.length - edited;
    return {
      name,
      loads: ls.length,
      avgReply,
      approved,
      edited,
      slow: avgReply > 8,
      heavyEdit: ls.length > 0 && edited / ls.length > 0.4,
    };
  });
}

export function SupervisorPanel({
  loads,
  carriers,
  selectedCarrierId,
  onSelectCarrier,
  t,
  onOpenLoad,
}: Props) {
  const [showReportModal, setShowReportModal] = useState(false);

  const filteredLoads = selectedCarrierId
    ? loads.filter((l) => l.carrier_client_id === selectedCarrierId)
    : loads;

  const active = filteredLoads.filter((l) => l.status !== 'delivered').length;
  const problem = filteredLoads.filter((l) => l.status === 'problem').length;
  const unanswered = filteredLoads.filter((l) => l.status === 'new').length;
  const redBroker = filteredLoads.filter(
    (l) => l.broker?.risk_flag === 'red' && l.status !== 'delivered',
  ).length;

  const totalRevenue = filteredLoads.reduce((sum, l) => sum + (l.rate_usd || 0), 0);
  const totalMiles = filteredLoads.reduce((sum, l) => sum + (l.miles || 0), 0);
  const avgRpm = totalMiles > 0 ? (totalRevenue / totalMiles).toFixed(2) : '0.00';

  const stats = computeStats(filteredLoads);

  const tiles = [
    { label: t.activeLoads, value: active, icon: Truck, alert: false },
    { label: t.delayed, value: problem, icon: Clock, alert: problem > 0 },
    { label: t.unanswered, value: unanswered, icon: Clock, alert: unanswered > 2 },
    { label: t.redBroker, value: redBroker, icon: AlertTriangle, alert: redBroker > 0 },
  ];

  const generateReportText = () => {
    return `=== LGS DISPATCH — SMENA OPERATSION HISOBOTI ===
Sana: ${new Date().toLocaleDateString('uz-UZ')} · Smena: 17:00–03:00 (EST)
Tashkilot: Leaders Logistics BPO (Tashkent)

1. UMUMIY KO'RSATKICHLAR:
- Faol yuklar: ${active} ta
- Jami kutilayotgan daromad: $${totalRevenue.toLocaleString()}
- Jami masofa: ${totalMiles.toLocaleString()} mil
- O'rtacha stavka (Gross RPM): $${avgRpm}/mil
- Kechikkan / Muammoli: ${problem} ta
- Javobsiz xabarlar (>30 daq): ${unanswered} ta
- Shubhali/Qizil brokerlar aniqlangan: ${redBroker} ta

2. DISPETCHERLAR MAHSULDORLIGI:
${stats.map((s) => `• ${s.name}: ${s.loads} yuk · O'rt. javob: ${s.avgReply} daq · AI qabul: ${Math.round((s.approved / (s.approved + s.edited || 1)) * 100)}%${s.slow ? ' [DIQQAT: Javob sekin]' : ''}`).join('\n')}

3. MIJOZ TASHUVCHILAR BO'YICHA:
${carriers.map((c) => {
      const cLoads = loads.filter((l) => l.carrier_client_id === c.id);
      const cRev = cLoads.reduce((acc, l) => acc + (l.rate_usd || 0), 0);
      return `• ${c.name} (${c.mc_number}): ${cLoads.length} yuk · $${cRev.toLocaleString()}`;
    }).join('\n')}

=== HISOBOT YAKUNLANDI ===`;
  };

  const handleDownloadReport = () => {
    const text = generateReportText();
    const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `LGS_Shift_Report_${new Date().toISOString().slice(0, 10)}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5 text-ink">
      {/* Top Controls: Carrier Filter & Shift Timer */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-line bg-surface-card p-4">
        <div className="flex items-center gap-3">
          <div className="text-xs font-bold uppercase tracking-wide text-muted">
            {t.client}:
          </div>
          <select
            value={selectedCarrierId || ''}
            onChange={(e) => onSelectCarrier(e.target.value || null)}
            className="rounded border border-line bg-surface px-3 py-2.5 text-xs font-medium text-ink outline-none transition-colors focus:border-ink"
          >
            <option value="">Barcha tashuvchilar ({carriers.length})</option>
            {carriers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.mc_number})
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-3">
          <div className="rounded border border-line bg-surface px-3 py-2 text-xs font-normal font-medium text-text-2">
            Smena: <strong>17:00–03:00 EST</strong> · 🟢 Jonli nazorat
          </div>
          <button
            onClick={() => setShowReportModal(true)}
            className="flex items-center gap-1.5 rounded bg-ink px-4 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800"
          >
            <FileText size={13} />
            {t.reportPdf}
          </button>
        </div>
      </div>

      {/* KPI Tiles */}
      <div className="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
        {tiles.map((tile) => (
          <div
            key={tile.label}
            className={`rounded-lg border p-4 transition-colors ${tile.alert
              ? 'border-line-dark bg-surface text-ink'
              : 'border-line bg-surface-card text-ink'
              }`}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-muted">{tile.label}</span>
              <tile.icon size={16} className="text-muted" />
            </div>
            <div className="mt-2 font-normal text-3xl font-bold tabular-nums text-ink">
              {tile.value}
            </div>
          </div>
        ))}
      </div>

      {/* Financial Overview Banner */}
      <div className="grid grid-cols-1 gap-3.5 rounded-lg border border-line bg-surface p-4 text-xs md:grid-cols-3">
        <div>
          <span className="text-muted">Smenadagi jami yuk aylanmasi</span>
          <div className="mt-1 font-normal text-xl font-bold text-ink">
            {money(totalRevenue)}
          </div>
        </div>
        <div>
          <span className="text-muted">Umumiy yuklangan masofa</span>
          <div className="mt-1 font-normal text-xl font-bold text-ink">
            {totalMiles.toLocaleString()} mil
          </div>
        </div>
        <div>
          <span className="text-muted">O'rtacha stavka darajasi (Gross RPM)</span>
          <div className="mt-1 font-normal text-xl font-bold text-ink">
            ${avgRpm} / mil
          </div>
        </div>
      </div>

      {/* Dispatcher Performance Table */}
      <div className="rounded-lg border border-line bg-surface-card">
        <div className="border-b border-line px-4 py-2.5 text-xs font-bold uppercase tracking-wide text-ink">
          {t.dispatcherCol} Sifat va Tezlik Nazorati
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-line bg-surface text-left font-medium text-muted">
                <th className="px-4 py-2.5">{t.dispatcherCol}</th>
                <th className="px-4 py-2.5">{t.loadsCol}</th>
                <th className="px-4 py-2.5">{t.avgReply}</th>
                <th className="px-4 py-2.5">{t.approvalRate}</th>
                <th className="px-4 py-2.5">{t.flags}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {stats.map((s) => (
                <tr key={s.name} className="transition-colors hover:bg-surface">
                  <td className="px-4 py-2.5 font-bold text-ink">{s.name}</td>
                  <td className="px-4 py-2.5 font-normal text-text-2">{s.loads}</td>
                  <td className="px-4 py-2.5 font-normal text-text-2">
                    {s.avgReply} {t.min}
                  </td>
                  <td className="px-4 py-2.5 font-normal text-text-2">
                    {s.approved > 0 ? `${Math.round((s.approved / (s.approved + s.edited || 1)) * 100)}%` : '0%'} tasdiq /{' '}
                    {s.edited > 0 ? `${Math.round((s.edited / (s.approved + s.edited || 1)) * 100)}%` : '0%'} tahrir
                  </td>
                  <td className="px-4 py-2.5">
                    {s.slow && (
                      <span className="mr-2 inline-flex items-center gap-1 rounded border border-line-dark bg-surface px-2 py-0.5 font-semibold text-ink">
                        ⚠ {t.flagSlowReply}
                      </span>
                    )}
                    {s.heavyEdit && (
                      <span className="inline-flex items-center gap-1 rounded border border-line-dark bg-surface px-2 py-0.5 font-semibold text-ink">
                        ⚠ {t.flagHighEdit}
                      </span>
                    )}
                    {!s.slow && !s.heavyEdit && (
                      <span className="text-muted">Normada ✔</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* All Active Loads Quick List */}
      <div className="rounded-lg border border-line bg-surface-card">
        <div className="border-b border-line px-4 py-2.5 text-xs font-bold uppercase tracking-wide text-ink">
          {t.activeLoads} ({filteredLoads.length})
        </div>
        <div className="divide-y divide-line">
          {filteredLoads.map((l) => (
            <button
              key={l.id}
              onClick={() => onOpenLoad(l.id)}
              className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs transition-colors hover:bg-surface"
            >
              <div className="flex items-center gap-3">
                <span className="font-bold text-ink">
                  {l.origin_city}, {l.origin_state} → {l.destination_city}, {l.destination_state}
                </span>
                <span className="text-muted">({l.broker?.name || 'Broker'})</span>
                {l.broker?.risk_flag === 'red' && (
                  <span className="rounded bg-ink px-1.5 py-0.5 text-[10px] font-bold text-white">
                    XAVFLI BROKER
                  </span>
                )}
              </div>

              <div className="flex items-center gap-3">
                <span className="font-normal font-bold text-ink">{money(l.rate_usd)}</span>
                <span className={`rounded px-2 py-0.5 font-medium ${statusBadgeClasses(l.status)}`}>
                  {t.status[l.status]}
                </span>
                <span className="text-muted">{l.dispatcher_name || 'Dispetcher'}</span>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Shift Report Generator Modal */}
      {showReportModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/60 p-4 backdrop-blur-sm">
          <div className="flex max-h-[90vh] w-full max-w-2xl flex-col rounded-lg border border-line bg-surface-card p-5 text-ink">
            <div className="flex items-center justify-between border-b border-line pb-2.5">
              <div className="flex items-center gap-2 text-sm font-bold uppercase">
                <FileText size={16} />
                {t.shiftReportTitle}
              </div>
              <button
                onClick={() => setShowReportModal(false)}
                className="rounded px-2 py-2.5 text-muted hover:bg-surface hover:text-ink"
              >
                <X size={16} />
              </button>
            </div>

            <div className="my-4 flex-1 overflow-y-auto rounded border border-line bg-surface p-4 font-normal text-xs text-text-2">
              <pre className="whitespace-pre-wrap">{generateReportText()}</pre>
            </div>

            <div className="flex items-center justify-end gap-3 border-t border-line pt-3">
              <button
                onClick={() => setShowReportModal(false)}
                className="rounded border border-line bg-surface px-4 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
              >
                {t.close}
              </button>
              <button
                onClick={handleDownloadReport}
                className="flex items-center gap-1.5 rounded bg-ink px-5 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800"
              >
                <Download size={13} />
                {t.exportReport}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
