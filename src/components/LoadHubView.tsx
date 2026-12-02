import React, { useState } from 'react';
import {
  Search,
  Plus,
  RotateCcw,
  Clock,
  CheckCircle2,
  Truck,
  AlertCircle,
  X,
  Building2,
  User,
  ShieldCheck,
  MapPin,
  Navigation,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { listLoads } from '../api/loads';
import { Load } from '../api/types';
import { LoadDetailDrawer } from './LoadDetailDrawer';
import { NewLoadModal } from './NewLoadModal';
import { CarriersModal } from './CarriersModal';
import { DriversModal } from './DriversModal';
import { EquipmentModal } from './EquipmentModal';
import { BrokersModal } from './BrokersModal';
import { NextLoadAssistantModal } from './NextLoadAssistantModal';
import { translations } from '../lib/i18n';

const STATUS_FILTERS = [
  { id: '', label: 'All Statuses' },
  { id: 'new', label: 'New' },
  { id: 'negotiating', label: 'Negotiating' },
  { id: 'booked', label: 'Booked' },
  { id: 'picked_up', label: 'Picked Up' },
  { id: 'in_transit', label: 'In Transit' },
  { id: 'delivered', label: 'Delivered' },
  { id: 'invoiced', label: 'Invoiced' },
  { id: 'paid', label: 'Paid' },
  { id: 'problem', label: 'Problem' },
  { id: 'cancelled', label: 'Cancelled' },
];

export function LoadHubView() {
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedLoad, setSelectedLoad] = useState<Load | null>(null);

  // Modals
  const [isNewLoadModalOpen, setIsNewLoadModalOpen] = useState(false);
  const [isCarriersModalOpen, setIsCarriersModalOpen] = useState(false);
  const [isDriversModalOpen, setIsDriversModalOpen] = useState(false);
  const [isEquipmentModalOpen, setIsEquipmentModalOpen] = useState(false);
  const [isBrokersModalOpen, setIsBrokersModalOpen] = useState(false);
  const [isNextLoadOpen, setIsNextLoadOpen] = useState(false);

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['loads', statusFilter, searchQuery],
    queryFn: () =>
      listLoads({
        status: statusFilter || undefined,
        search: searchQuery || undefined,
      }),
  });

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

  const loads = data?.items || [];

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden bg-white dark:bg-[#0B0F17]">
      {/* Top Toolbar */}
      <div className="border-b border-slate-200 dark:border-slate-800 px-6 py-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            Load Hub <span className="text-xs font-semibold text-slate-400">({loads.length} live loads)</span>
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Active dispatch board with multi-stop routing and state machine lifecycle
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setIsCarriersModalOpen(true)}
            className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-700/50 flex items-center gap-1.5"
          >
            <Building2 size={14} /> Carriers
          </button>
          <button
            onClick={() => setIsDriversModalOpen(true)}
            className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-700/50 flex items-center gap-1.5"
          >
            <User size={14} /> Drivers
          </button>
          <button
            onClick={() => setIsEquipmentModalOpen(true)}
            className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-700/50 flex items-center gap-1.5"
          >
            <Truck size={14} /> Equipment
          </button>
          <button
            onClick={() => setIsBrokersModalOpen(true)}
            className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-700/50 flex items-center gap-1.5"
          >
            <ShieldCheck size={14} /> Brokers
          </button>

          <button
            onClick={() => setIsNextLoadOpen(true)}
            className="px-3 py-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] text-xs font-semibold flex items-center gap-1.5 hover:border-[var(--color-ink)]"
          >
            <Navigation size={14} /> Next Load
          </button>

          <button
            onClick={() => setIsNewLoadModalOpen(true)}
            className="px-4 py-1.5 rounded-lg bg-[var(--color-ink)] hover:opacity-80 text-[var(--color-bg)] text-xs font-semibold flex items-center gap-1.5 transition-opacity"
          >
            <Plus size={14} /> New Load
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="border-b border-slate-200 dark:border-slate-800 px-6 py-3 flex flex-wrap items-center justify-between gap-3 bg-slate-50/50 dark:bg-slate-900/30">
        <div className="flex items-center gap-2 flex-1 max-w-md">
          <div className="relative w-full">
            <Search size={14} className="absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by commodity, equipment type..."
              className="w-full text-xs pl-8 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white"
            />
          </div>
          <button
            onClick={() => refetch()}
            className="p-2 rounded-xl text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            title="Refresh"
          >
            <RotateCcw size={14} />
          </button>
        </div>

        {/* Status Pills */}
        <div className="flex items-center gap-1.5 overflow-x-auto text-xs py-1">
          {STATUS_FILTERS.map((f) => (
            <button
              key={f.id}
              onClick={() => setStatusFilter(f.id)}
              className={`px-3 py-1 rounded-full font-semibold transition-all shrink-0 ${statusFilter === f.id
                ? 'bg-[var(--color-ink)] text-[var(--color-bg)]'
                : 'bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:border-slate-400'
                }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {/* Loads List / Board */}
      <div className="flex-1 overflow-y-auto p-6">
        {isLoading ? (
          <div className="space-y-0 divide-y divide-[var(--color-border)] rounded-xl border border-[var(--color-border)] overflow-hidden">
            {[1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="flex items-center justify-between gap-4 px-4 py-3.5">
                <div className="flex items-center gap-3">
                  <div className="sk h-8 w-8 rounded-full" aria-hidden="true" />
                  <div className="space-y-1.5">
                    <div className="sk h-3 w-48" aria-hidden="true" />
                    <div className="sk h-2.5 w-24" aria-hidden="true" />
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="sk h-3 w-16" aria-hidden="true" />
                  <div className="sk h-4 w-20" aria-hidden="true" />
                  <div className="sk h-7 w-24 rounded-lg" aria-hidden="true" />
                </div>
              </div>
            ))}
          </div>
        ) : loads.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-64 text-slate-400 text-xs space-y-3">
            <div className="p-4 rounded-full bg-slate-100 dark:bg-slate-800">
              <Truck size={28} className="text-slate-400" />
            </div>
            <div className="font-semibold text-slate-700 dark:text-slate-300 text-sm">
              No loads found on your dispatch board
            </div>
            <p className="text-slate-500 max-w-sm text-center">
              All loads shown here are backed by the live database. Create a new load or adjust filters to view dispatch items.
            </p>
            <button
              onClick={() => setIsNewLoadModalOpen(true)}
              className="px-4 py-2 rounded-lg bg-[var(--color-ink)] hover:opacity-80 text-[var(--color-bg)] font-semibold flex items-center gap-1.5 transition-opacity"
            >
              <Plus size={14} /> Add First Load
            </button>
          </div>
        ) : (
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 overflow-hidden divide-y divide-slate-100 dark:divide-slate-800">
            {loads.map((ld) => {
              const pickup = ld.stops.find((s) => s.stop_type === 'pickup');
              const delivery = [...ld.stops].reverse().find((s) => s.stop_type === 'delivery');
              const totalRate = ld.rate_items.reduce((acc, r) => acc + Number(r.amount), 0);
              const activeAssignment = ld.assignments.find((a) => a.is_active);

              return (
                <div
                  key={ld.id}
                  onClick={() => setSelectedLoad(ld)}
                  className="p-4 bg-white dark:bg-slate-900 hover:bg-slate-50/80 dark:hover:bg-slate-800/50 cursor-pointer transition-colors flex flex-col md:flex-row md:items-center justify-between gap-4"
                >
                  <div className="space-y-1.5 flex-1 min-w-0">
                    <div className="flex items-center gap-3">
                      {getStatusBadge(ld.status)}
                      <span className="font-bold text-sm text-slate-900 dark:text-white flex items-center gap-1.5 truncate">
                        <MapPin size={14} className="text-blue-600 shrink-0" />
                        {pickup ? `${pickup.city}, ${pickup.state}` : 'Origin'} →{' '}
                        {delivery ? `${delivery.city}, ${delivery.state}` : 'Destination'}
                      </span>
                      <span className="text-[11px] font-normal text-slate-400">
                        ({ld.stops.length} stops)
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
                      <span>Equip: <strong className="text-slate-700 dark:text-slate-300 capitalize">{ld.equipment_type.replace('_', ' ')}</strong></span>
                      {ld.commodity && <span>Commodity: <strong className="text-slate-700 dark:text-slate-300">{ld.commodity}</strong></span>}
                      {ld.weight_lbs && <span>Weight: <strong className="text-slate-700 dark:text-slate-300">{Number(ld.weight_lbs).toLocaleString()} lbs</strong></span>}
                      {activeAssignment ? (
                        <span className="text-emerald-600 dark:text-emerald-400 font-semibold flex items-center gap-1">
                          <User size={12} /> Assigned Driver
                        </span>
                      ) : (
                        <span className="text-amber-600 dark:text-amber-400 font-semibold">
                          Unassigned
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-6 shrink-0 self-end md:self-center">
                    <div className="text-right">
                      <div className="text-base font-extrabold font-normal text-slate-900 dark:text-white">
                        ${totalRate.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </div>
                      <div className="text-[10px] text-slate-400 font-normal">
                        {ld.currency} total approved
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Modals & Drawers */}
      <LoadDetailDrawer
        load={selectedLoad}
        onClose={() => setSelectedLoad(null)}
      />

      <NewLoadModal
        isOpen={isNewLoadModalOpen}
        onClose={() => {
          setIsNewLoadModalOpen(false);
          refetch();
        }}
        carriers={[]}
        selectedCarrierId={null}
        t={translations.en}
        onLoadCreated={() => {
          refetch();
        }}
      />

      <CarriersModal
        isOpen={isCarriersModalOpen}
        onClose={() => setIsCarriersModalOpen(false)}
      />

      <DriversModal
        isOpen={isDriversModalOpen}
        onClose={() => setIsDriversModalOpen(false)}
      />

      <EquipmentModal
        isOpen={isEquipmentModalOpen}
        onClose={() => setIsEquipmentModalOpen(false)}
      />

      <BrokersModal
        isOpen={isBrokersModalOpen}
        onClose={() => setIsBrokersModalOpen(false)}
      />

      <NextLoadAssistantModal
        isOpen={isNextLoadOpen}
        onClose={() => setIsNextLoadOpen(false)}
      />
    </div>
  );
}
