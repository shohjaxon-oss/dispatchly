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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div className="bg-white dark:bg-[#0B0F17] w-full max-w-xl rounded-2xl border border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col max-h-[85vh]">
        <div className="flex items-center justify-between p-5 border-b border-slate-200 dark:border-slate-800">
          <h3 className="font-bold text-base text-slate-900 dark:text-white flex items-center gap-2">
            <Truck size={18} /> Equipment Fleet (Tractors &amp; Trailers)
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:text-slate-600">
            <X size={18} />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-5 text-xs">
          {/* Create Form */}
          <form onSubmit={handleSubmit} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="font-semibold text-slate-700 dark:text-slate-300">
              Register New Power or Trailer Unit
            </div>
            <div>
              <label className="block mb-1 font-medium">Carrier Client *</label>
              <select
                required
                value={carrierId}
                onChange={(e) => setCarrierId(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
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
                <label className="block mb-1 font-medium">Unit Classification</label>
                <select
                  value={unitType}
                  onChange={(e) => setUnitType(e.target.value as 'tractor' | 'trailer')}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                >
                  <option value="tractor">Tractor (Power Unit)</option>
                  <option value="trailer">Trailing Equipment</option>
                </select>
              </div>
              <div>
                <label className="block mb-1 font-medium">Unit Number *</label>
                <input
                  type="text"
                  required
                  value={unitNumber}
                  onChange={(e) => setUnitNumber(e.target.value)}
                  placeholder="e.g. TRK-101 / TRL-501"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium">Equipment Type</label>
                <select
                  value={equipmentType}
                  onChange={(e) => setEquipmentType(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                >
                  <option value="dry_van">53' Dry Van</option>
                  <option value="reefer">53' Reefer (Temperature-Controlled)</option>
                  <option value="flatbed">Flatbed / Stepdeck</option>
                  <option value="power_only">Power Only</option>
                </select>
              </div>
              <div>
                <label className="block mb-1 font-medium">Max Payload (lbs)</label>
                <input
                  type="number"
                  value={maxWeight}
                  onChange={(e) => setMaxWeight(e.target.value)}
                  placeholder="45000"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold transition-all disabled:opacity-50 flex items-center gap-1.5"
            >
              <Plus size={14} /> Register Equipment Unit
            </button>
          </form>

          {/* List */}
          <div className="space-y-2">
            <div className="font-semibold text-slate-700 dark:text-slate-300">
              Registered Fleet Equipment ({equipData?.items?.length || 0})
            </div>
            {isLoading ? (
              <div className="text-slate-400 py-4 text-center">Loading equipment...</div>
            ) : equipData?.items?.length === 0 ? (
              <div className="text-slate-400 py-4 text-center">No equipment registered yet.</div>
            ) : (
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 divide-y divide-slate-100 dark:divide-slate-800">
                {equipData?.items?.map((eq) => (
                  <div key={eq.id} className="p-3 bg-white dark:bg-slate-900 flex justify-between items-center">
                    <div>
                      <div className="font-bold text-slate-900 dark:text-white">
                        #{eq.unit_number} • <span className="capitalize">{eq.unit_type}</span>
                      </div>
                      <div className="text-[11px] text-slate-500 font-mono">
                        Type: {eq.equipment_type} {eq.max_weight_lbs ? `• Max: ${eq.max_weight_lbs.toLocaleString()} lbs` : ''}
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-semibold text-[11px]">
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
