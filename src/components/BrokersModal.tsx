import React, { useState } from 'react';
import { X, Plus, ShieldCheck } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { createBroker, listBrokers } from '../api/brokers';
import { toast } from 'sonner';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export function BrokersModal({ isOpen, onClose }: Props) {
  const queryClient = useQueryClient();
  const [name, setName] = useState('');
  const [mcNumber, setMcNumber] = useState('');
  const [contactName, setContactName] = useState('');
  const [contactEmail, setContactEmail] = useState('');

  const { data: brokersData, isLoading } = useQuery({
    queryKey: ['brokers'],
    queryFn: () => listBrokers(),
    enabled: isOpen,
  });

  const createMutation = useMutation({
    mutationFn: createBroker,
    onSuccess: () => {
      toast.success('Broker added successfully');
      queryClient.invalidateQueries({ queryKey: ['brokers'] });
      setName('');
      setMcNumber('');
      setContactName('');
      setContactEmail('');
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Failed to add broker');
    },
  });

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate({
      name,
      mc_number: mcNumber || null,
      verification_status: 'unknown',
      contacts: contactName
        ? [
            {
              id: '',
              organization_id: '',
              broker_id: '',
              full_name: contactName,
              email: contactEmail || null,
              phone: null,
              role: 'rep',
              created_at: '',
            },
          ]
        : [],
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div className="bg-white dark:bg-[#0B0F17] w-full max-w-xl rounded-2xl border border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col max-h-[85vh]">
        <div className="flex items-center justify-between p-5 border-b border-slate-200 dark:border-slate-800">
          <h3 className="font-bold text-base text-slate-900 dark:text-white flex items-center gap-2">
            <ShieldCheck size={18} /> Broker Accounts &amp; Reps
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:text-slate-600">
            <X size={18} />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-5 text-xs">
          {/* Create Form */}
          <form onSubmit={handleSubmit} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="font-semibold text-slate-700 dark:text-slate-300">
              Register Brokerage Partner
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium">Brokerage Name *</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. C.H. Robinson"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
              <div>
                <label className="block mb-1 font-medium">Broker MC Number</label>
                <input
                  type="text"
                  value={mcNumber}
                  onChange={(e) => setMcNumber(e.target.value)}
                  placeholder="MC-140000"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium">Primary Rep Name</label>
                <input
                  type="text"
                  value={contactName}
                  onChange={(e) => setContactName(e.target.value)}
                  placeholder="Sarah Connor"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
              <div>
                <label className="block mb-1 font-medium">Rep Email</label>
                <input
                  type="email"
                  value={contactEmail}
                  onChange={(e) => setContactEmail(e.target.value)}
                  placeholder="rep@brokerage.com"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold transition-all disabled:opacity-50 flex items-center gap-1.5"
            >
              <Plus size={14} /> Add Brokerage
            </button>
          </form>

          {/* List */}
          <div className="space-y-2">
            <div className="font-semibold text-slate-700 dark:text-slate-300">
              Verified &amp; Registered Brokers ({brokersData?.items?.length || 0})
            </div>
            {isLoading ? (
              <div className="text-slate-400 py-4 text-center">Loading brokers...</div>
            ) : brokersData?.items?.length === 0 ? (
              <div className="text-slate-400 py-4 text-center">No brokers registered yet.</div>
            ) : (
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 divide-y divide-slate-100 dark:divide-slate-800">
                {brokersData?.items?.map((b) => (
                  <div key={b.id} className="p-3 bg-white dark:bg-slate-900 flex justify-between items-center">
                    <div>
                      <div className="font-bold text-slate-900 dark:text-white">{b.name}</div>
                      <div className="text-[11px] text-slate-500 font-mono">
                        {b.mc_number || 'No MC'} • Contacts: {b.contacts?.length || 0}
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 text-slate-600 dark:text-slate-400 font-semibold text-[11px]">
                      Status: {b.verification_status}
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
