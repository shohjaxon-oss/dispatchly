import { useState, useMemo } from 'react';
import { Plus, MessageSquare, AlertTriangle } from 'lucide-react';
import type { Dict } from '../lib/i18n';
import type { LoadWithRefs } from '../lib/types';
import { money, statusBadgeClasses, trustPct } from '../lib/format';

interface Props {
  loads: LoadWithRefs[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onOpenNewModal: () => void;
  t: Dict;
}

export function Inbox({ loads, selectedId, onSelect, onOpenNewModal, t }: Props) {
  const [filter, setFilter] = useState<string>('all');

  const filteredLoads = useMemo(() => {
    if (filter === 'all') return loads;
    if (filter === 'new') return loads.filter((l) => l.status === 'new');
    if (filter === 'transit') return loads.filter((l) => l.status === 'in_transit' || l.status === 'assigned');
    if (filter === 'problem') return loads.filter((l) => l.status === 'problem' || l.needs_review || l.broker?.risk_flag === 'red');
    return loads;
  }, [loads, filter]);

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-lg border border-line bg-surface-card text-ink">
      {/* Header with New Button */}
      <div className="flex items-center justify-between border-b border-line px-3.5 py-2.5">
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold uppercase tracking-wide text-ink">{t.inbox}</span>
          <span className="rounded-lg border border-line bg-surface px-1.5 py-0.5 font-normal text-xs font-bold text-text-2 tabular-nums">
            {loads.length}
          </span>
        </div>
        <button
          onClick={onOpenNewModal}
          className="flex items-center gap-1 rounded-lg bg-ink px-2.5 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800"
        >
          <Plus size={13} />
          {t.addNewLoad}
        </button>
      </div>

      {/* Filter Tabs */}
      <div className="flex border-b border-line bg-surface p-1 text-[11px] font-medium">
        <button
          onClick={() => setFilter('all')}
          className={`flex-1 rounded-lg py-2.5 transition-colors ${filter === 'all' ? 'bg-surface-card font-bold text-ink border border-line' : 'text-muted hover:text-ink'
            }`}
        >
          Hammasi ({loads.length})
        </button>
        <button
          onClick={() => setFilter('new')}
          className={`flex-1 rounded-lg py-2.5 transition-colors ${filter === 'new' ? 'bg-surface-card font-bold text-ink border border-line' : 'text-muted hover:text-ink'
            }`}
        >
          Yangi ({loads.filter((l) => l.status === 'new').length})
        </button>
        <button
          onClick={() => setFilter('transit')}
          className={`flex-1 rounded-lg py-2.5 transition-colors ${filter === 'transit' ? 'bg-surface-card font-bold text-ink border border-line' : 'text-muted hover:text-ink'
            }`}
        >
          Yo'lda ({loads.filter((l) => l.status === 'in_transit' || l.status === 'assigned').length})
        </button>
        <button
          onClick={() => setFilter('problem')}
          className={`flex-1 rounded-lg py-2.5 transition-colors ${filter === 'problem' ? 'bg-surface-card font-bold text-ink border border-line' : 'text-muted hover:text-ink'
            }`}
        >
          Xavf ({loads.filter((l) => l.status === 'problem' || l.needs_review || l.broker?.risk_flag === 'red').length})
        </button>
      </div>

      {/* Load List */}
      <div className="flex-1 divide-y divide-line overflow-y-auto">
        {filteredLoads.length === 0 && (
          <div className="p-8 text-center text-xs text-muted">
            Yuklar topilmadi
          </div>
        )}

        {filteredLoads.map((l) => {
          const active = l.id === selectedId;
          const isHighRisk = l.broker?.risk_flag === 'red';

          return (
            <button
              key={l.id}
              onClick={() => onSelect(l.id)}
              className={`block w-full px-3.5 py-2.5 text-left transition-colors ${active ? 'bg-surface border-l-4 border-ink' : 'hover:bg-surface'
                }`}
            >
              <div className="flex items-center justify-between gap-1">
                <div className="flex items-center gap-1.5 truncate">
                  <span className="font-semibold text-ink">
                    {l.origin_city}, {l.origin_state} → {l.destination_city}, {l.destination_state}
                  </span>
                  {l.needs_review && (
                    <AlertTriangle size={12} className="shrink-0 text-text-2" />
                  )}
                </div>
                <span className="shrink-0 font-normal text-xs font-bold text-ink">
                  {money(l.rate_usd)}
                </span>
              </div>

              <div className="mt-1 flex items-center justify-between text-xs">
                <div className="flex items-center gap-1.5 text-muted">
                  <span className="truncate font-medium text-text-2">{l.broker?.name ?? 'Broker'}</span>
                  {l.broker?.mc_number && (
                    <span className="font-normal text-[10px] text-muted">({l.broker.mc_number})</span>
                  )}
                  {isHighRisk && (
                    <span className="inline-flex items-center gap-0.5 rounded-lg border border-rose-500 bg-rose-50 px-1.5 py-0.5 text-[9px] font-bold text-rose-900">
                      <AlertTriangle size={10} aria-hidden="true" />
                      HIGH RISK
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="font-normal text-[11px] text-muted">
                    {trustPct(l.confidence)}
                  </span>
                  <span className={`rounded-lg px-1.5 py-0.5 text-[10px] font-medium ${statusBadgeClasses(l.status)}`}>
                    {t.status[l.status]}
                  </span>
                </div>
              </div>

              <div className="mt-1 truncate font-normal text-[11px] text-muted">
                <MessageSquare size={10} className="mr-1 inline text-muted" />
                {l.source_text ? l.source_text.slice(0, 52) : `${l.equipment} · ${l.pickup_window}`}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
