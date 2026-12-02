import { useState } from 'react';
import { Radio, Plus, Trash2, BarChart3, Download, X } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  createSavedLaneSearch,
  deleteSavedLaneSearch,
  getBrokerScorecard,
  listRadarMatches,
  listSavedLaneSearches,
} from '../api/radar';
import { listBrokers } from '../api/brokers';

export function LoadRadarView() {
  const queryClient = useQueryClient();
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [name, setName] = useState('');
  const [originStates, setOriginStates] = useState('');
  const [destStates, setDestStates] = useState('');
  const [equipment, setEquipment] = useState('');
  const [minRpm, setMinRpm] = useState('');
  const [selectedBrokerId, setSelectedBrokerId] = useState('');

  const { data: searches = [] } = useQuery({
    queryKey: ['radar-searches'],
    queryFn: listSavedLaneSearches,
  });

  const { data: matches = [] } = useQuery({
    queryKey: ['radar-matches'],
    queryFn: listRadarMatches,
  });

  const { data: brokersData } = useQuery({
    queryKey: ['brokers'],
    queryFn: () => listBrokers(),
  });

  const { data: scorecard } = useQuery({
    queryKey: ['broker-scorecard', selectedBrokerId],
    queryFn: () => getBrokerScorecard(selectedBrokerId),
    enabled: !!selectedBrokerId,
  });

  const createMutation = useMutation({
    mutationFn: () =>
      createSavedLaneSearch({
        name: name.trim() || `${originStates || 'Any'} -> ${destStates || 'Any'}`,
        origin_states: originStates
          .split(',')
          .map((s) => s.trim().toUpperCase())
          .filter(Boolean),
        dest_states: destStates
          .split(',')
          .map((s) => s.trim().toUpperCase())
          .filter(Boolean),
        equipment_types: equipment
          .split(',')
          .map((s) => s.trim().toLowerCase())
          .filter(Boolean),
        min_rpm: minRpm.trim() ? minRpm.trim() : null,
      }),
    onSuccess: () => {
      toast.success('Saved lane search created (evaluating tenant loads)');
      setName('');
      setOriginStates('');
      setDestStates('');
      setEquipment('');
      setMinRpm('');
      setIsDrawerOpen(false);
      queryClient.invalidateQueries({ queryKey: ['radar-searches'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: deleteSavedLaneSearch,
    onSuccess: () => {
      toast.success('Saved lane removed');
      queryClient.invalidateQueries({ queryKey: ['radar-searches'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const handleExportScorecardCsv = () => {
    if (!scorecard) return;
    const rows = [
      ['Metric', 'Value', 'Unit', 'SampleSizeN', 'PeriodDays', 'Status', 'Explanation'],
      ...scorecard.metrics.map((m) => [
        m.name,
        m.value === null ? 'insufficient_data' : String(m.value),
        m.unit,
        String(m.n),
        String(m.period_days),
        m.status,
        m.explanation,
      ]),
    ];
    const csv = rows.map((r) => r.map((c) => `"${c.replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `scorecard-${scorecard.broker_name.toLowerCase().replace(/\s+/g, '-')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6 bg-[var(--color-bg)] text-[var(--color-ink)]">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[var(--color-border)] pb-4">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <Radio size={20} />
            <span>Saved Lane Radar &amp; Broker Scorecards</span>
          </h1>
          <p className="text-xs text-[var(--color-grey)] mt-1">
            Matches evaluated strictly against your tenant&apos;s own ingested loads and email confirmations. Zero external scraping.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setIsDrawerOpen(true)}
          className="px-3.5 py-2 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] text-xs font-semibold flex items-center gap-1.5 self-start"
        >
          <Plus size={14} />
          <span>New Saved Lane</span>
        </button>
      </div>

      {/* Saved Lane Rules */}
      <div className="space-y-2">
        <div className="text-xs font-semibold uppercase tracking-wider text-[var(--color-grey)]">
          Active Saved Searches ({searches.length})
        </div>
        {searches.length === 0 ? (
          <div className="p-6 border border-[var(--color-border)] rounded-lg text-xs text-[var(--color-grey)] text-center">
            No saved lane filters configured. Add a lane rule to receive notifications when matching tenant loads arrive.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {searches.map((s) => (
              <div key={s.id} className="p-3 border border-[var(--color-border)] rounded-lg flex items-start justify-between gap-3 text-xs">
                <div className="space-y-1">
                  <div className="font-semibold">{s.name}</div>
                  <div className="text-[11px] text-[var(--color-grey)]">
                    Origin: {s.origin_states.length ? s.origin_states.join(', ') : 'Any'} → Dest:{' '}
                    {s.dest_states.length ? s.dest_states.join(', ') : 'Any'}
                  </div>
                  <div className="text-[11px] text-[var(--color-grey)]">
                    Equip: {s.equipment_types.length ? s.equipment_types.join(', ') : 'Any'} • Min RPM:{' '}
                    {s.min_rpm ? `$${s.min_rpm}/mi` : 'Any'}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => deleteMutation.mutate(s.id)}
                  className="p-1 text-[var(--color-grey)] hover:text-[var(--color-ink)]"
                  title="Delete saved lane"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Recent Tenant Matches */}
      <div className="space-y-2">
        <div className="text-xs font-semibold uppercase tracking-wider text-[var(--color-grey)]">
          Recent Tenant Load Matches ({matches.length})
        </div>
        {matches.length === 0 ? (
          <div className="p-4 border border-[var(--color-border)] rounded-lg text-xs text-[var(--color-grey)] text-center">
            No matching tenant loads recorded yet.
          </div>
        ) : (
          <div className="border border-[var(--color-border)] rounded-lg divide-y divide-[var(--color-border)] text-xs">
            {matches.map((m) => (
              <div key={m.id} className="p-3 flex items-center justify-between gap-4">
                <div>
                  <div className="font-semibold">
                    {m.saved_search_name || 'Saved Lane'} • Load {m.load_id.slice(0, 8)}
                  </div>
                  <div className="text-[11px] text-[var(--color-grey)]">
                    {m.explanation.join(' • ')}
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <div className="font-semibold">
                    {m.rpm_computed ? `$${m.rpm_computed}/mi` : 'RPM N/A'}
                  </div>
                  <div className="text-[10px] text-[var(--color-grey)]">
                    {new Date(m.matched_at).toLocaleString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Tenant-History Broker Scorecard */}
      <div className="space-y-3 border-t border-[var(--color-border)] pt-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="text-xs font-semibold uppercase tracking-wider text-[var(--color-grey)] flex items-center gap-1.5">
            <BarChart3 size={14} />
            <span>Broker Scorecard (Tenant History Only)</span>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={selectedBrokerId}
              onChange={(e) => setSelectedBrokerId(e.target.value)}
              className="px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)] text-xs"
            >
              <option value="">Select broker to inspect...</option>
              {(brokersData?.items || []).map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name} {b.mc_number ? `(${b.mc_number})` : ''}
                </option>
              ))}
            </select>
            {scorecard && (
              <button
                type="button"
                onClick={handleExportScorecardCsv}
                className="px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg text-xs flex items-center gap-1 hover:border-[var(--color-ink)]"
              >
                <Download size={13} />
                <span>CSV</span>
              </button>
            )}
          </div>
        </div>

        {scorecard && (
          <div className="border border-[var(--color-border)] rounded-lg p-4 space-y-3 text-xs">
            <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2">
              <div className="font-semibold">{scorecard.broker_name}</div>
              <div className="text-[11px] text-[var(--color-grey)]">
                Total loads together: {scorecard.total_loads_together} • Window: {scorecard.period_days}d (min n={scorecard.min_sample_size})
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {scorecard.metrics.map((m) => (
                <div key={m.name} className="p-3 border border-[var(--color-border)] rounded-lg space-y-1">
                  <div className="text-[11px] text-[var(--color-grey)] uppercase">{m.name.replace(/_/g, ' ')}</div>
                  <div className="text-base font-bold">
                    {m.status === 'computed' && m.value !== null ? `${m.value} ${m.unit}` : 'Insufficient data'}
                  </div>
                  <div className="text-[11px] text-[var(--color-grey)]">
                    n={m.n} • {m.explanation}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Create Saved Lane Modal */}
      {isDrawerOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40">
          <div className="w-full max-w-md bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg p-4 space-y-3 text-xs">
            <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2">
              <span className="font-semibold text-sm">New Saved Lane Search</span>
              <button type="button" onClick={() => setIsDrawerOpen(false)}>
                <X size={16} />
              </button>
            </div>
            <div className="space-y-2">
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Rule name (e.g. Midwest to Texas Reefer)"
                className="w-full px-2.5 py-2 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="text"
                  value={originStates}
                  onChange={(e) => setOriginStates(e.target.value)}
                  placeholder="Origin states (e.g. IL, WI)"
                  className="px-2.5 py-2 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
                />
                <input
                  type="text"
                  value={destStates}
                  onChange={(e) => setDestStates(e.target.value)}
                  placeholder="Dest states (e.g. TX, GA)"
                  className="px-2.5 py-2 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="text"
                  value={equipment}
                  onChange={(e) => setEquipment(e.target.value)}
                  placeholder="Equipment (dry_van, reefer)"
                  className="px-2.5 py-2 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
                />
                <input
                  type="number"
                  step="0.05"
                  value={minRpm}
                  onChange={(e) => setMinRpm(e.target.value)}
                  placeholder="Min RPM (e.g. 2.60)"
                  className="px-2.5 py-2 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setIsDrawerOpen(false)}
                className="px-3 py-1.5 border border-[var(--color-border)] rounded-lg"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => createMutation.mutate()}
                disabled={createMutation.isPending}
                className="px-3 py-1.5 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold"
              >
                Save Lane Rule
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
