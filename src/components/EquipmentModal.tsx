import React, { useState } from 'react';
import { X, Plus, Truck, CheckCircle2 } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { createEquipment, listEquipment } from '../api/equipment';
import { listCarriers } from '../api/carriers';
import { toast } from 'sonner';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export function EquipmentModal({ isOpen, onClose }: Props) {
  const queryClient = useQueryClient();
  const [carrierId, setCarrierId] = useState('');
  const [unitType, setUnitType] = useState<'tractor' | 'trailer'>('tractor');
  const [unitNumber, setUnitNumber] = useState('');
  const [equipmentType, setEquipmentType] = useState('dry_van');
  const [maxWeight, setMaxWeight] = useState('');

  const { data: carriersData } = useQuery({
    queryKey: ['carriers'],
    queryFn: () => listCarriers(),
    enabled: isOpen,
  });

  const { data: equipData, isLoading } = useQuery({
    queryKey: ['equipment'],
    queryFn: () => listEquipment(),
    enabled: isOpen,
  });

  const createMutation = useMutation({
    mutationFn: createEquipment,
    onSuccess: () => {
      toast.success('Equipment unit added successfully');
      queryClient.invalidateQueries({ queryKey: ['equipment'] });
      setUnitNumber('');
      setMaxWeight('');
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Failed to add equipment unit');
    },
  });

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!carrierId) {
      toast.error('Please select a carrier client');
      return;
    }
    createMutation.mutate({
      carrier_id: carrierId,
      unit_type: unitType,
      unit_number: unitNumber,
      equipment_type: equipmentType,
      max_weight_lbs: maxWeight ? Number(maxWeight) : null,
      is_active: true,
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--color-ink)]/40 p-4 animate-backdrop-in">
      <div className="bg-[var(--color-bg)] w-full max-w-xl rounded-xl border border-[var(--color-border)] flex flex-col max-h-[85vh] animate-panel-in">
        <div className="flex items-center justify-between p-5 border-b border-[var(--color-border)]">
          <h3 className="font-bold text-base text-[var(--color-ink)] flex items-center gap-2">
            <Truck size={18} /> Equipment Fleet (Tractors &amp; Trailers)
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-[var(--color-grey)] hover:text-[var(--color-ink)] transition-colors">
            <X size={18} />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-5 text-xs">
          {/* Create Form */}
          <form onSubmit={handleSubmit} className="p-4 rounded-xl bg-[var(--color-bg-sub)] border border-[var(--color-border)] space-y-3">
            <div className="font-semibold text-[var(--color-ink)]">
              Register New Power or Trailer Unit
            </div>
            <div>
              <label className="block mb-1 font-medium text-[var(--color-ink)]">Carrier Client *</label>
              <select
                required
                value={carrierId}
                onChange={(e) => setCarrierId(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
              >
                <option value="">-- Choose Carrier --</option>
                {carriersData?.items?.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.legal_name}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium text-[var(--color-ink)]">Unit Classification</label>
                <select
                  value={unitType}
                  onChange={(e) => setUnitType(e.target.value as 'tractor' | 'trailer')}
                  className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
                >
                  <option value="tractor">Tractor (Power Unit)</option>
                  <option value="trailer">Trailing Equipment</option>
                </select>
              </div>
              <div>
                <label className="block mb-1 font-medium text-[var(--color-ink)]">Unit Number *</label>
                <input
                  type="text"
                  required
                  value={unitNumber}
                  onChange={(e) => setUnitNumber(e.target.value)}
                  placeholder="e.g. TRK-101 / TRL-501"
                  className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium text-[var(--color-ink)]">Equipment Type</label>
                <select
                  value={equipmentType}
                  onChange={(e) => setEquipmentType(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
                >
                  <option value="dry_van">53' Dry Van</option>
                  <option value="reefer">53' Reefer (Temperature-Controlled)</option>
                  <option value="flatbed">Flatbed / Stepdeck</option>
                  <option value="power_only">Power Only</option>
                </select>
              </div>
              <div>
                <label className="block mb-1 font-medium text-[var(--color-ink)]">Max Payload (lbs)</label>
                <input
                  type="number"
                  value={maxWeight}
                  onChange={(e) => setMaxWeight(e.target.value)}
                  placeholder="45000"
                  className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold hover:opacity-80 transition-opacity disabled:opacity-40 flex items-center gap-1.5"
            >
              <Plus size={14} /> {createMutation.isPending ? 'Registering…' : 'Register Equipment Unit'}
            </button>
          </form>

          {/* List */}
          <div className="space-y-2">
            <div className="font-semibold text-[var(--color-ink)]">
              Registered Fleet Equipment ({equipData?.items?.length || 0})
            </div>
            {isLoading ? (
              <div className="text-[var(--color-grey)] py-4 text-center">Loading equipment…</div>
            ) : equipData?.items?.length === 0 ? (
              <div className="text-[var(--color-grey)] py-4 text-center">No equipment registered yet.</div>
            ) : (
              <div className="rounded-xl border border-[var(--color-border)] divide-y divide-[var(--color-border)]">
                {equipData?.items?.map((eq) => (
                  <div key={eq.id} className="p-3 bg-[var(--color-bg)] flex justify-between items-center">
                    <div>
                      <div className="font-bold text-[var(--color-ink)]">
                        #{eq.unit_number} • <span className="capitalize">{eq.unit_type}</span>
                      </div>
                      <div className="text-[11px] text-[var(--color-grey)] font-normal">
                        Type: {eq.equipment_type} {eq.max_weight_lbs ? `• Max: ${eq.max_weight_lbs.toLocaleString()} lbs` : ''}
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 text-[var(--color-ink)] font-semibold text-[11px]">
                      <CheckCircle2 size={13} /> {eq.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
