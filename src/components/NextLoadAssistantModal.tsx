import { useState } from 'react';
import { Navigation, AlertTriangle, X, CheckCircle2 } from 'lucide-react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import { listDrivers } from '../api/drivers';
import { createNextLoadDraftAssignment, recommendNextLoads } from '../api/nextLoad';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export function NextLoadAssistantModal({ isOpen, onClose }: Props) {
  const [driverId, setDriverId] = useState('');
  const [city, setCity] = useState('');
  const [stateCode, setStateCode] = useState('');
  const [maxDeadhead, setMaxDeadhead] = useState('250');
  const [manualHosHours, setManualHosHours] = useState('');

  const { data: driversData } = useQuery({
    queryKey: ['drivers'],
    queryFn: () => listDrivers(),
    enabled: isOpen,
  });

  const recommendMutation = useMutation({
    mutationFn: () =>
      recommendNextLoads({
        driver_id: driverId || undefined,
        available_from_city: city.trim() || undefined,
        available_from_state: stateCode.trim().toUpperCase() || undefined,
        max_deadhead_miles: Number(maxDeadhead) || 250,
        driver_available_hours_manual: manualHosHours ? Number(manualHosHours) : undefined,
      }),
    onError: (err: Error) => toast.error(err.message),
  });

  const draftMutation = useMutation({
    mutationFn: (vars: { loadId: string; drvId: string }) =>
      createNextLoadDraftAssignment(vars.loadId, vars.drvId),
    onSuccess: (res) => {
      toast.success('Draft assignment created (dispatcher confirmation required)');
      if (res.hos_disclaimer) {
        toast.warning(res.hos_disclaimer);
      }
    },
    onError: (err: Error) => toast.error(err.message),
  });

  if (!isOpen) return null;

  const result = recommendMutation.data;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40">
      <div className="w-full max-w-3xl bg-[var(--color-bg)] text-[var(--color-ink)] border border-[var(--color-border)] rounded-lg overflow-hidden flex flex-col max-h-[88vh]">
        <div className="px-4 py-3 border-b border-[var(--color-border)] flex items-center justify-between">
          <div className="font-semibold text-sm flex items-center gap-2">
            <Navigation size={16} />
            <span>Next-Load Deadhead Assistant</span>
          </div>
          <button type="button" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <div className="p-4 overflow-y-auto space-y-4 text-xs">
          {/* Mandatory HOS Disclaimer */}
          <div className="p-3 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg-sub)] flex items-start gap-2">
            <AlertTriangle size={15} className="shrink-0 mt-0.5" />
            <div>
              <div className="font-semibold">HOS not evaluated</div>
              <div className="text-[11px] text-[var(--color-grey)]">
                This tool does not model or validate FMCSA Hours of Service (ELD clocks). Dispatchers must enter available hours manually and verify legal feasibility before dispatching.
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
            <select
              value={driverId}
              onChange={(e) => setDriverId(e.target.value)}
              className="sm:col-span-2 px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
            >
              <option value="">Select driver (GPS / delivery stop)...</option>
              {(driversData?.items || []).map((d) => (
                <option key={d.id} value={d.id}>
                  {d.full_name}
                </option>
              ))}
            </select>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="Or city (e.g. Chicago)"
              className="px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
            />
            <input
              type="text"
              value={stateCode}
              onChange={(e) => setStateCode(e.target.value)}
              placeholder="State (IL)"
              className="px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
            />
            <input
              type="number"
              value={manualHosHours}
              onChange={(e) => setManualHosHours(e.target.value)}
              placeholder="Manual HOS hrs"
              className="px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
            />
          </div>

          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="text-[11px] text-[var(--color-grey)]">Max deadhead (mi):</span>
              <input
                type="number"
                value={maxDeadhead}
                onChange={(e) => setMaxDeadhead(e.target.value)}
                className="w-20 px-2 py-1 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
              />
            </div>
            <button
              type="button"
              onClick={() => recommendMutation.mutate()}
              disabled={recommendMutation.isPending}
              className="px-3.5 py-1.5 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold"
            >
              {recommendMutation.isPending ? 'Ranking...' : 'Find & Rank Next Loads'}
            </button>
          </div>

          {result && (
            <div className="space-y-2">
              <div className="text-[11px] text-[var(--color-grey)]">
                Position source: {result.driver_position_source} • {result.hos_disclaimer}
              </div>
              {result.recommendations.length === 0 ? (
                <div className="p-4 border border-[var(--color-border)] rounded-lg text-center text-[var(--color-grey)]">
                  No unassigned tenant loads found within deadhead/time window.
                </div>
              ) : (
                <div className="space-y-2">
                  {result.recommendations.map((rec) => (
                    <div key={rec.load_id} className="p-3 border border-[var(--color-border)] rounded-lg space-y-2">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <div className="font-semibold">
                            {rec.origin} → {rec.destination} ({rec.equipment_type})
                          </div>
                          <div className="text-[11px] text-[var(--color-grey)]">
                            Deadhead: {rec.deadhead_miles !== null ? `${rec.deadhead_miles} mi` : 'Unknown'} • Loaded:{' '}
                            {rec.loaded_miles !== null ? `${rec.loaded_miles} mi` : 'Unknown'} • Confidence: {rec.confidence}
                          </div>
                        </div>
                        <div className="text-right shrink-0">
                          <div className="font-bold">
                            {rec.estimated_net_profit_usd !== null
                              ? `Est. Net $${rec.estimated_net_profit_usd}`
                              : 'Net Profit N/A'}
                          </div>
                          <div className="text-[11px] text-[var(--color-grey)]">
                            Gross: {rec.gross_rate_usd ? `$${rec.gross_rate_usd}` : 'N/A'} • Broker:{' '}
                            {rec.broker_verification_status}
                          </div>
                        </div>
                      </div>
                      <div className="text-[11px] text-[var(--color-grey)]">
                        Assumptions: {rec.assumptions.join(' | ')}
                      </div>
                      {driverId && (
                        <button
                          type="button"
                          onClick={() => draftMutation.mutate({ loadId: rec.load_id, drvId: driverId })}
                          disabled={draftMutation.isPending}
                          className="px-2.5 py-1 border border-[var(--color-border)] rounded-lg hover:border-[var(--color-ink)] inline-flex items-center gap-1"
                        >
                          <CheckCircle2 size={12} />
                          <span>Prepare Draft Assignment</span>
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
