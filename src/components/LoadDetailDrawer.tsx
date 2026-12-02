import React, { useState } from 'react';
import {
  X,
  MapPin,
  Calendar,
  DollarSign,
  Truck,
  AlertCircle,
  CheckCircle2,
  Clock,
  ArrowRight,
} from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Load } from '../api/types';
import { assignLoadDriver, transitionLoadStatus } from '../api/loads';
import { listDrivers } from '../api/drivers';
import { listEquipment } from '../api/equipment';
import { InvoicePacketPanel } from './InvoicePacketPanel';
import { toast } from 'sonner';

interface Props {
  load: Load | null;
  onClose: () => void;
}

export function LoadDetailDrawer({ load, onClose }: Props) {
  const queryClient = useQueryClient();
  const [selectedDriverId, setSelectedDriverId] = useState<string>('');
  const [selectedTractorId, setSelectedTractorId] = useState<string>('');
  const [selectedTrailerId, setSelectedTrailerId] = useState<string>('');
  const [problemReason, setProblemReason] = useState<string>('');
  const [isProblemModalOpen, setIsProblemModalOpen] = useState<boolean>(false);

  const { data: driversData } = useQuery({
    queryKey: ['drivers'],
    queryFn: () => listDrivers(),
    enabled: !!load,
  });

  const { data: equipmentData } = useQuery({
    queryKey: ['equipment'],
    queryFn: () => listEquipment(),
    enabled: !!load,
  });

  const assignMutation = useMutation({
    mutationFn: (vars: { driverId: string; tractorId?: string; trailerId?: string }) =>
      assignLoadDriver(load!.id, {
        driver_id: vars.driverId,
        tractor_id: vars.tractorId || undefined,
        trailer_id: vars.trailerId || undefined,
      }),
    onSuccess: () => {
      toast.success('Driver assigned successfully');
      queryClient.invalidateQueries({ queryKey: ['loads'] });
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Failed to assign driver');
    },
  });

  const transitionMutation = useMutation({
    mutationFn: (vars: { targetStatus: string; reason?: string }) =>
      transitionLoadStatus(load!.id, vars.targetStatus, vars.reason),
    onSuccess: (updated) => {
      toast.success(`Load status updated to '${updated.status}'`);
      queryClient.invalidateQueries({ queryKey: ['loads'] });
      setIsProblemModalOpen(false);
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Status transition rejected');
    },
  });

  if (!load) return null;

  const activeAssignment = load.assignments.find((a) => a.is_active);
  const totalRate = load.rate_items.reduce((acc, r) => acc + Number(r.amount), 0);

  // Status badge helper
  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'new':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-200">
            <Clock size={13} /> New
          </span>
        );
      case 'negotiating':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300">
            <Clock size={13} /> Negotiating
          </span>
        );
      case 'booked':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300">
            <CheckCircle2 size={13} /> Booked
          </span>
        );
      case 'picked_up':
      case 'in_transit':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300">
            <Truck size={13} /> {status === 'picked_up' ? 'Picked Up' : 'In Transit'}
          </span>
        );
      case 'delivered':
      case 'invoiced':
      case 'paid':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
            <CheckCircle2 size={13} /> {status.toUpperCase()}
          </span>
        );
      case 'problem':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300">
            <AlertCircle size={13} /> Problem
          </span>
        );
      case 'cancelled':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400">
            <X size={13} /> Cancelled
          </span>
        );
      default:
        return <span>{status}</span>;
    }
  };

  const handleAssign = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDriverId) return;
    assignMutation.mutate({
      driverId: selectedDriverId,
      tractorId: selectedTractorId,
      trailerId: selectedTrailerId,
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-[var(--color-ink)]/30 animate-backdrop-in">
      <div className="w-full max-w-2xl bg-[var(--color-bg)] h-full flex flex-col border-l border-[var(--color-border)] animate-drawer-in">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 dark:border-slate-800">
          <div className="flex items-center gap-3">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              Load Details
            </h2>
            {getStatusBadge(load.status)}
            <span className="text-xs text-slate-400 font-normal">v{load.version}</span>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {/* Transition Action Bar */}
          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="text-xs font-bold text-slate-500 uppercase tracking-wider">
              Lifecycle State Machine
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {load.status === 'new' && (
                <button
                  onClick={() => transitionMutation.mutate({ targetStatus: 'negotiating' })}
                  disabled={transitionMutation.isPending}
                  className="px-3 py-1.5 rounded-xl bg-[#131B2B] hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  Start Negotiation <ArrowRight size={13} />
                </button>
              )}
              {load.status === 'negotiating' && (
                <button
                  onClick={() => transitionMutation.mutate({ targetStatus: 'booked' })}
                  disabled={transitionMutation.isPending}
                  className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  Book Load (Rate Lock) <ArrowRight size={13} />
                </button>
              )}
              {load.status === 'booked' && (
                <button
                  onClick={() => transitionMutation.mutate({ targetStatus: 'picked_up' })}
                  disabled={transitionMutation.isPending}
                  className="px-3 py-1.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  Confirm Pickup <ArrowRight size={13} />
                </button>
              )}
              {load.status === 'picked_up' && (
                <button
                  onClick={() => transitionMutation.mutate({ targetStatus: 'in_transit' })}
                  disabled={transitionMutation.isPending}
                  className="px-3 py-1.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  Mark In Transit <ArrowRight size={13} />
                </button>
              )}
              {load.status === 'in_transit' && (
                <button
                  onClick={() => transitionMutation.mutate({ targetStatus: 'delivered' })}
                  disabled={transitionMutation.isPending}
                  className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  Confirm Delivery <ArrowRight size={13} />
                </button>
              )}
              {load.status === 'delivered' && (
                <button
                  onClick={() => transitionMutation.mutate({ targetStatus: 'invoiced' })}
                  disabled={transitionMutation.isPending}
                  className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  Generate Invoice <ArrowRight size={13} />
                </button>
              )}
              {load.status === 'invoiced' && (
                <button
                  onClick={() => transitionMutation.mutate({ targetStatus: 'paid' })}
                  disabled={transitionMutation.isPending}
                  className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  Mark Paid <ArrowRight size={13} />
                </button>
              )}

              {load.status !== 'problem' && load.status !== 'paid' && load.status !== 'cancelled' && (
                <button
                  onClick={() => setIsProblemModalOpen(true)}
                  className="px-3 py-1.5 rounded-xl border border-red-200 dark:border-red-800/60 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30 text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  <AlertCircle size={13} /> Report Problem
                </button>
              )}

              {['new', 'negotiating', 'booked'].includes(load.status) && (
                <button
                  onClick={() => transitionMutation.mutate({ targetStatus: 'cancelled' })}
                  disabled={transitionMutation.isPending}
                  className="px-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold flex items-center gap-1.5 transition-all"
                >
                  <X size={13} /> Cancel
                </button>
              )}
            </div>

            {/* Problem Report Modal / Input */}
            {isProblemModalOpen && (
              <div className="pt-3 border-t border-slate-200 dark:border-slate-800 space-y-2">
                <input
                  type="text"
                  value={problemReason}
                  onChange={(e) => setProblemReason(e.target.value)}
                  placeholder="Describe problem (e.g., breakdown, detention > 2h, broker dispute)..."
                  className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
                <div className="flex gap-2">
                  <button
                    onClick={() =>
                      transitionMutation.mutate({
                        targetStatus: 'problem',
                        reason: problemReason,
                      })
                    }
                    className="px-3 py-1 rounded-md bg-red-600 text-white text-xs font-semibold"
                  >
                    Confirm Problem
                  </button>
                  <button
                    onClick={() => setIsProblemModalOpen(false)}
                    className="px-3 py-1 rounded-md text-xs text-slate-500"
                  >
                    Dismiss
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Stops Routing Timeline */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <MapPin size={16} /> Stops Routing Timeline ({load.stops.length} stops)
            </h3>
            <div className="relative pl-6 space-y-4 border-l-2 border-slate-200 dark:border-slate-800 ml-3">
              {load.stops.map((stop) => (
                <div key={stop.id} className="relative">
                  <div
                    className={`absolute -left-[31px] top-1 w-4 h-4 rounded-full border-2 bg-white dark:bg-[#0B0F17] flex items-center justify-center text-[9px] font-bold ${stop.stop_type === 'pickup'
                      ? 'border-blue-600 text-blue-600'
                      : 'border-emerald-600 text-emerald-600'
                      }`}
                  >
                    {stop.stop_sequence}
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-xs uppercase tracking-wider text-slate-700 dark:text-slate-300">
                        {stop.stop_type} • {stop.city}, {stop.state}
                      </span>
                      <span className="text-[11px] text-slate-400 font-normal">
                        Stop #{stop.stop_sequence}
                      </span>
                    </div>
                    <div className="text-xs text-slate-600 dark:text-slate-400 mt-1">
                      {stop.address_raw}
                    </div>
                    <div className="flex items-center gap-3 text-[11px] text-slate-500 mt-2">
                      <span className="flex items-center gap-1">
                        <Calendar size={12} />
                        Window: {new Date(stop.window_start).toLocaleDateString()} -{' '}
                        {new Date(stop.window_end).toLocaleDateString()}
                      </span>
                      {stop.appointment_ref && (
                        <span className="font-normal text-slate-400">
                          Appt: {stop.appointment_ref}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Rate Items Breakdown */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <DollarSign size={16} /> Rate Breakdown
            </h3>
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden divide-y divide-slate-100 dark:divide-slate-800 text-xs">
              {load.rate_items.map((rate) => (
                <div key={rate.id} className="flex justify-between items-center p-3 bg-white dark:bg-slate-900">
                  <span className="font-medium text-slate-700 dark:text-slate-300 capitalize">
                    {rate.item_type.replace('_', ' ')}
                  </span>
                  <span className="font-normal font-bold text-slate-900 dark:text-white">
                    ${Number(rate.amount).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                  </span>
                </div>
              ))}
              <div className="flex justify-between items-center p-3 bg-slate-50 dark:bg-slate-950 font-bold text-sm">
                <span>Total Approved Rate</span>
                <span className="text-blue-600 dark:text-blue-400 font-normal">
                  ${totalRate.toLocaleString('en-US', { minimumFractionDigits: 2 })} {load.currency}
                </span>
              </div>
            </div>
          </div>

          {/* Driver & Equipment Assignment */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Truck size={16} /> Driver &amp; Equipment Assignment
            </h3>

            {activeAssignment ? (
              <div className="p-4 rounded-xl border border-emerald-200 dark:border-emerald-900/40 bg-emerald-50/50 dark:bg-emerald-950/20 text-xs space-y-1">
                <div className="font-bold text-emerald-800 dark:text-emerald-300 flex items-center gap-1.5">
                  <CheckCircle2 size={14} /> Active Assignment Active
                </div>
                <div className="text-slate-600 dark:text-slate-400">
                  Driver ID: <span className="font-normal">{activeAssignment.driver_id}</span>
                </div>
                {activeAssignment.tractor_id && (
                  <div className="text-slate-600 dark:text-slate-400">
                    Tractor ID: <span className="font-normal">{activeAssignment.tractor_id}</span>
                  </div>
                )}
                {activeAssignment.trailer_id && (
                  <div className="text-slate-600 dark:text-slate-400">
                    Trailer ID: <span className="font-normal">{activeAssignment.trailer_id}</span>
                  </div>
                )}
              </div>
            ) : (
              <form onSubmit={handleAssign} className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 space-y-3 text-xs">
                <div>
                  <label className="block font-medium text-slate-700 dark:text-slate-300 mb-1">
                    Select Driver *
                  </label>
                  <select
                    required
                    value={selectedDriverId}
                    onChange={(e) => setSelectedDriverId(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                  >
                    <option value="">-- Choose active driver --</option>
                    {driversData?.items
                      ?.filter((d) => d.is_active)
                      .map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.full_name} ({d.phone || 'no phone'}) • {d.language.toUpperCase()}
                        </option>
                      ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block font-medium text-slate-700 dark:text-slate-300 mb-1">
                      Tractor (Power unit)
                    </label>
                    <select
                      value={selectedTractorId}
                      onChange={(e) => setSelectedTractorId(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                    >
                      <option value="">-- Optional --</option>
                      {equipmentData?.items
                        ?.filter((e) => e.unit_type === 'tractor' && e.is_active)
                        .map((eq) => (
                          <option key={eq.id} value={eq.id}>
                            #{eq.unit_number} ({eq.equipment_type})
                          </option>
                        ))}
                    </select>
                  </div>
                  <div>
                    <label className="block font-medium text-slate-700 dark:text-slate-300 mb-1">
                      Trailer Unit
                    </label>
                    <select
                      value={selectedTrailerId}
                      onChange={(e) => setSelectedTrailerId(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                    >
                      <option value="">-- Optional --</option>
                      {equipmentData?.items
                        ?.filter((e) => e.unit_type === 'trailer' && e.is_active)
                        .map((eq) => (
                          <option key={eq.id} value={eq.id}>
                            #{eq.unit_number} ({eq.equipment_type})
                          </option>
                        ))}
                    </select>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={assignMutation.isPending || !selectedDriverId}
                  className="w-full py-2 px-3 rounded-lg bg-[#131B2B] hover:bg-blue-700 text-white font-semibold transition-all disabled:opacity-50"
                >
                  {assignMutation.isPending ? 'Assigning...' : 'Assign Driver & Equipment'}
                </button>
              </form>
            )}
          </div>

          {/* Invoicing & Factoring Packet (Step 08.3) */}
          <InvoicePacketPanel loadId={load.id} />

          {/* Audit / Event Timeline */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Clock size={16} /> Audit &amp; Event Log ({load.events.length} events)
            </h3>
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 divide-y divide-slate-100 dark:divide-slate-800 text-xs">
              {load.events.map((evt) => (
                <div key={evt.id} className="p-3 bg-white dark:bg-slate-900 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-800 dark:text-slate-200">
                      {evt.text}
                    </span>
                    <span className="text-[11px] text-slate-400 font-normal">
                      {new Date(evt.occurred_at).toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-500 flex gap-2">
                    <span>Actor: {evt.actor_email || 'system'}</span>
                    <span>•</span>
                    <span className="uppercase font-semibold">{evt.event_type}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
