import React, { useState } from 'react';
import { X, Plus, Building2, CheckCircle2, ShieldCheck } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { createCarrier, listCarriers } from '../api/carriers';
import { ComplianceVaultModal } from './ComplianceVaultModal';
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
  const [vaultCarrier, setVaultCarrier] = useState<{ id: string; name: string } | null>(null);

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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--color-ink)]/40 p-4 animate-backdrop-in">
      <div className="bg-[var(--color-bg)] w-full max-w-xl rounded-xl border border-[var(--color-border)] flex flex-col max-h-[85vh] animate-panel-in">
        <div className="flex items-center justify-between p-5 border-b border-[var(--color-border)]">
          <h3 className="font-bold text-base text-[var(--color-ink)] flex items-center gap-2">
            <Building2 size={18} /> Carrier Clients Management
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-[var(--color-grey)] hover:text-[var(--color-ink)] transition-colors">
            <X size={18} />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-5 text-xs">
          {/* Create Form */}
          <form onSubmit={handleSubmit} className="p-4 rounded-xl bg-[var(--color-bg-sub)] border border-[var(--color-border)] space-y-3">
            <div className="font-semibold text-[var(--color-ink)]">
              Add New Motor Carrier Client
            </div>
            <div>
              <label className="block mb-1 font-medium text-[var(--color-ink)]">Legal Business Name *</label>
              <input
                type="text"
                required
                value={legalName}
                onChange={(e) => setLegalName(e.target.value)}
                placeholder="e.g. Samarkand Freightway LLC"
                className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 font-medium text-[var(--color-ink)]">MC Number</label>
                <input
                  type="text"
                  value={mcNumber}
                  onChange={(e) => setMcNumber(e.target.value)}
                  placeholder="MC-123456"
                  className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
                />
              </div>
              <div>
                <label className="block mb-1 font-medium text-[var(--color-ink)]">USDOT Number</label>
                <input
                  type="text"
                  value={dotNumber}
                  onChange={(e) => setDotNumber(e.target.value)}
                  placeholder="DOT-789012"
                  className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
                />
              </div>
            </div>
            <div>
              <label className="block mb-1 font-medium text-[var(--color-ink)]">Payment Terms</label>
              <select
                value={paymentTerms}
                onChange={(e) => setPaymentTerms(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-ink)] focus:border-[var(--color-ink)] outline-none transition-colors"
              >
                <option value="quickpay_2_percent">QuickPay 2% (24-48h)</option>
                <option value="standard_30_days">Net 30 Days</option>
                <option value="factoring">Factoring Assignment</option>
              </select>
            </div>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold hover:opacity-80 transition-opacity disabled:opacity-40 flex items-center gap-1.5"
            >
              <Plus size={14} /> {createMutation.isPending ? 'Adding…' : 'Add Carrier Client'}
            </button>
          </form>

          {/* List */}
          <div className="space-y-2">
            <div className="font-semibold text-[var(--color-ink)]">
              Active Carrier Accounts ({data?.items?.length || 0})
            </div>
            {isLoading ? (
              <div className="text-[var(--color-grey)] py-4 text-center">Loading carriers…</div>
            ) : data?.items?.length === 0 ? (
              <div className="text-[var(--color-grey)] py-4 text-center">No carriers found. Add your first carrier client above.</div>
            ) : (
              <div className="rounded-xl border border-[var(--color-border)] divide-y divide-[var(--color-border)]">
                {data?.items?.map((c) => (
                  <div key={c.id} className="p-3 bg-[var(--color-bg)] flex justify-between items-center">
                    <div>
                      <div className="font-bold text-[var(--color-ink)]">{c.legal_name}</div>
                      <div className="text-[11px] text-[var(--color-grey)] font-normal">
                        {c.mc_number || 'No MC'} • {c.dot_number || 'No DOT'} • {c.payment_terms}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => setVaultCarrier({ id: c.id, name: c.legal_name })}
                        className="px-2 py-1 rounded-lg border border-[var(--color-border)] text-[11px] text-[var(--color-ink)] hover:border-[var(--color-ink)] flex items-center gap-1"
                      >
                        <ShieldCheck size={12} /> Vault
                      </button>
                      <span className="inline-flex items-center gap-1 text-[var(--color-ink)] font-semibold text-[11px]">
                        <CheckCircle2 size={13} /> {c.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <ComplianceVaultModal
        isOpen={!!vaultCarrier}
        carrierId={vaultCarrier?.id || ''}
        carrierName={vaultCarrier?.name || ''}
        onClose={() => setVaultCarrier(null)}
      />
    </div>
  );
}
