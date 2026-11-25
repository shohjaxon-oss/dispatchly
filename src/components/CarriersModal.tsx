import React, { useState } from 'react';
import { X, Plus, Building2, CheckCircle2 } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { createCarrier, listCarriers } from '../api/carriers';
import { toast } from 'sonner';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export function CarriersModal({ isOpen, onClose }: Props) {
  const queryClient = useQueryClient();
  const [legalName, setLegalName] = useState('');
  const [mcNumber, setMcNumber] = useState('');
  const [dotNumber, setDotNumber] = useState('');
  const [paymentTerms, setPaymentTerms] = useState('quickpay_2_percent');

  const { data, isLoading } = useQuery({
    queryKey: ['carriers'],
    queryFn: () => listCarriers(),
    enabled: isOpen,
  });

  const createMutation = useMutation({
    mutationFn: createCarrier,
    onSuccess: () => {
      toast.success('Carrier client created successfully');
      queryClient.invalidateQueries({ queryKey: ['carriers'] });
      setLegalName('');
      setMcNumber('');
      setDotNumber('');
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Failed to create carrier');
    },
  });

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate({
      legal_name: legalName,
      mc_number: mcNumber || null,
      dot_number: dotNumber || null,
      payment_terms: paymentTerms,
      status: 'active',
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div className="bg-white dark:bg-[#0B0F17] w-full max-w-xl rounded-2xl border border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col max-h-[85vh]">
        <div className="flex items-center justify-between p-5 border-b border-slate-200 dark:border-slate-800">
          <h3 className="font-bold text-base text-slate-900 dark:text-white flex items-center gap-2">
            <Building2 size={18} /> Carrier Clients Management
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:text-slate-600">
            <X size={18} />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-5 text-xs">
          {/* Create Form */}
          <form onSubmit={handleSubmit} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="font-semibold text-slate-700 dark:text-slate-300">
              Add New Motor Carrier Client
            </div>
            <div>
              <label className="block mb-1 font-medium">Legal Business Name *</label>
              <input
                type="text"
                required
                value={legalName}
                onChange={(e) => setLegalName(e.target.value)}
                placeholder="e.g. Samarkand Freightway LLC"
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium">MC Number</label>
                <input
                  type="text"
                  value={mcNumber}
                  onChange={(e) => setMcNumber(e.target.value)}
                  placeholder="MC-123456"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
              <div>
                <label className="block mb-1 font-medium">USDOT Number</label>
                <input
                  type="text"
                  value={dotNumber}
                  onChange={(e) => setDotNumber(e.target.value)}
                  placeholder="DOT-789012"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
              </div>
            </div>
            <div>
              <label className="block mb-1 font-medium">Payment Terms</label>
              <select
                value={paymentTerms}
                onChange={(e) => setPaymentTerms(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                <option value="quickpay_2_percent">QuickPay 2% (24-48h)</option>
                <option value="standard_30_days">Net 30 Days</option>
                <option value="factoring">Factoring Assignment</option>
              </select>
            </div>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold transition-all disabled:opacity-50 flex items-center gap-1.5"
            >
              <Plus size={14} /> Add Carrier Client
            </button>
          </form>

          {/* List */}
          <div className="space-y-2">
            <div className="font-semibold text-slate-700 dark:text-slate-300">
              Active Carrier Accounts ({data?.items?.length || 0})
            </div>
            {isLoading ? (
              <div className="text-slate-400 py-4 text-center">Loading carriers...</div>
            ) : data?.items?.length === 0 ? (
              <div className="text-slate-400 py-4 text-center">No carriers found. Add your first carrier client above.</div>
            ) : (
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 divide-y divide-slate-100 dark:divide-slate-800">
                {data?.items?.map((c) => (
                  <div key={c.id} className="p-3 bg-white dark:bg-slate-900 flex justify-between items-center">
                    <div>
                      <div className="font-bold text-slate-900 dark:text-white">{c.legal_name}</div>
                      <div className="text-[11px] text-slate-500 font-mono">
                        {c.mc_number || 'No MC'} • {c.dot_number || 'No DOT'} • {c.payment_terms}
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-semibold text-[11px]">
                      <CheckCircle2 size={13} /> {c.status}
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
