import React, { useState } from 'react';
import { X, Plus, User, CheckCircle2 } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { createDriver, listDrivers } from '../api/drivers';
import { listCarriers } from '../api/carriers';
import { toast } from 'sonner';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export function DriversModal({ isOpen, onClose }: Props) {
  const queryClient = useQueryClient();
  const [carrierId, setCarrierId] = useState('');
  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [language, setLanguage] = useState('uz');

  const { data: carriersData } = useQuery({
    queryKey: ['carriers'],
    queryFn: () => listCarriers(),
    enabled: isOpen,
  });

  const { data: driversData, isLoading } = useQuery({
    queryKey: ['drivers'],
    queryFn: () => listDrivers(),
    enabled: isOpen,
  });

  const createMutation = useMutation({
    mutationFn: createDriver,
    onSuccess: () => {
      toast.success('Driver enrolled successfully');
      queryClient.invalidateQueries({ queryKey: ['drivers'] });
      setFullName('');
      setPhone('');
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Failed to create driver');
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
      full_name: fullName,
      phone: phone || null,
      language,
      is_active: true,
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div className="bg-white dark:bg-[#0B0F17] w-full max-w-xl rounded-2xl border border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col max-h-[85vh]">
        <div className="flex items-center justify-between p-5 border-b border-slate-200 dark:border-slate-800">
          <h3 className="font-bold text-base text-slate-900 dark:text-white flex items-center gap-2">
            <User size={18} /> Driver Roster Management
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:text-slate-600">
            <X size={18} />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-5 text-xs">
          {/* Create Form */}
          <form onSubmit={handleSubmit} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="font-semibold text-slate-700 dark:text-slate-300">
              Enroll Driver to Fleet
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
                    {c.legal_name} ({c.mc_number || 'No MC'})
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium">Driver Full Name *</label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Jasur Alimov"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
              <div>
                <label className="block mb-1 font-medium">Phone Number</label>
                <input
                  type="text"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+1 (555) 000-0000"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
            </div>
            <div>
              <label className="block mb-1 font-medium">Preferred Dispatch Language</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                <option value="uz">O'zbekcha (UZ)</option>
                <option value="ru">Русский (RU)</option>
                <option value="en">English (EN)</option>
              </select>
            </div>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold transition-all disabled:opacity-50 flex items-center gap-1.5"
            >
              <Plus size={14} /> Enroll Driver
            </button>
          </form>

          {/* List */}
          <div className="space-y-2">
            <div className="font-semibold text-slate-700 dark:text-slate-300">
              Drivers Roster ({driversData?.items?.length || 0})
            </div>
            {isLoading ? (
              <div className="text-slate-400 py-4 text-center">Loading drivers...</div>
            ) : driversData?.items?.length === 0 ? (
              <div className="text-slate-400 py-4 text-center">No drivers enrolled yet. Add your first driver above.</div>
            ) : (
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 divide-y divide-slate-100 dark:divide-slate-800">
                {driversData?.items?.map((d) => (
                  <div key={d.id} className="p-3 bg-white dark:bg-slate-900 flex justify-between items-center">
                    <div>
                      <div className="font-bold text-slate-900 dark:text-white">{d.full_name}</div>
                      <div className="text-[11px] text-slate-500 font-mono">
                        {d.phone || 'No phone'} • Language: {d.language.toUpperCase()} • Telegram:{' '}
                        {d.telegram_link_state}
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-semibold text-[11px]">
                      <CheckCircle2 size={13} /> {d.is_active ? 'Active' : 'Inactive'}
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
