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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--color-ink)]/40 p-4 animate-backdrop-in">
      <div className="bg-[var(--color-bg)] w-full max-w-xl rounded-xl border border-[var(--color-border)] flex flex-col max-h-[85vh] animate-panel-in">
        <div className="flex items-center justify-between p-5 border-b border-[var(--color-border)]">
          <h3 className="font-bold text-base text-[var(--color-ink)] flex items-center gap-2">
            <User size={18} /> Driver Roster Management
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-[var(--color-grey)] hover:text-[var(--color-ink)] transition-colors">
            <X size={18} />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-5 text-xs">
          {/* Create Form */}
          <form onSubmit={handleSubmit} className="p-4 rounded-xl bg-[var(--color-bg-sub)] border border-[var(--color-border)] space-y-3">
            <div className="font-semibold text-[var(--color-ink)]">
              Enroll Driver to Fleet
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
                    {c.legal_name} ({c.mc_number || 'No MC'})
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium text-[var(--color-ink)]">Driver Full Name *</label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Jasur Alimov"
                  className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
                />
              </div>
              <div>
                <label className="block mb-1 font-medium text-[var(--color-ink)]">Phone Number</label>
                <input
                  type="text"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+1 (555) 000-0000"
                  className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
                />
              </div>
            </div>
            <div>
              <label className="block mb-1 font-medium text-[var(--color-ink)]">Preferred Dispatch Language</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
              >
                <option value="uz">O'zbekcha (UZ)</option>
                <option value="ru">Русский (RU)</option>
                <option value="en">English (EN)</option>
              </select>
            </div>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold hover:opacity-80 transition-opacity disabled:opacity-40 flex items-center gap-1.5"
            >
              <Plus size={14} /> {createMutation.isPending ? 'Enrolling…' : 'Enroll Driver'}
            </button>
          </form>

          {/* List */}
          <div className="space-y-2">
            <div className="font-semibold text-[var(--color-ink)]">
              Drivers Roster ({driversData?.items?.length || 0})
            </div>
            {isLoading ? (
              <div className="text-[var(--color-grey)] py-4 text-center">Loading drivers…</div>
            ) : driversData?.items?.length === 0 ? (
              <div className="text-[var(--color-grey)] py-4 text-center">No drivers enrolled yet. Add your first driver above.</div>
            ) : (
              <div className="rounded-xl border border-[var(--color-border)] divide-y divide-[var(--color-border)]">
                {driversData?.items?.map((d) => (
                  <div key={d.id} className="p-3 bg-[var(--color-bg)] flex justify-between items-center">
                    <div>
                      <div className="font-bold text-[var(--color-ink)]">{d.full_name}</div>
                      <div className="text-[11px] text-[var(--color-grey)] font-normal">
                        {d.phone || 'No phone'} • Language: {d.language.toUpperCase()} • Telegram:{' '}
                        {d.telegram_link_state}
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 text-[var(--color-ink)] font-semibold text-[11px]">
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
