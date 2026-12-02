import { useState } from 'react';
import { ShieldCheck, FileText, AlertTriangle, CheckCircle2, X } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  confirmComplianceDocument,
  generateCarrierPacket,
  listComplianceDocuments,
  listExpiringDocuments,
} from '../api/compliance';

interface Props {
  isOpen: boolean;
  carrierId: string;
  carrierName: string;
  onClose: () => void;
}

export function ComplianceVaultModal({ isOpen, carrierId, carrierName, onClose }: Props) {
  const queryClient = useQueryClient();
  const [brokerName, setBrokerName] = useState('');

  const { data: docs = [] } = useQuery({
    queryKey: ['compliance-docs', carrierId],
    queryFn: () => listComplianceDocuments(carrierId),
    enabled: isOpen && !!carrierId,
  });

  const { data: expiring = [] } = useQuery({
    queryKey: ['compliance-expiring'],
    queryFn: listExpiringDocuments,
    enabled: isOpen,
  });

  const confirmMutation = useMutation({
    mutationFn: (docId: string) => confirmComplianceDocument(docId),
    onSuccess: () => {
      toast.success('Compliance metadata confirmed as authoritative');
      queryClient.invalidateQueries({ queryKey: ['compliance-docs', carrierId] });
      queryClient.invalidateQueries({ queryKey: ['compliance-expiring'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const packetMutation = useMutation({
    mutationFn: () => generateCarrierPacket(carrierId, brokerName.trim() || 'Prospective Broker'),
    onSuccess: (res) => {
      if (res.complete) {
        toast.success(`Onboarding packet built (${res.included_documents.length} docs)`);
      } else {
        toast.warning(`Missing confirmed docs: ${res.missing_categories.join(', ')}`);
      }
    },
    onError: (err: Error) => toast.error(err.message),
  });

  if (!isOpen) return null;

  const carrierExpiring = expiring.filter((e) => e.carrier_id === carrierId);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40">
      <div className="w-full max-w-2xl bg-[var(--color-bg)] text-[var(--color-ink)] border border-[var(--color-border)] rounded-lg overflow-hidden flex flex-col max-h-[85vh]">
        <div className="px-4 py-3 border-b border-[var(--color-border)] flex items-center justify-between">
          <div className="flex items-center gap-2 font-semibold text-sm">
            <ShieldCheck size={16} />
            <span>Compliance Vault — {carrierName}</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 text-[var(--color-grey)] hover:text-[var(--color-ink)]"
          >
            <X size={16} />
          </button>
        </div>

        <div className="p-4 overflow-y-auto space-y-4 text-xs">
          {carrierExpiring.length > 0 && (
            <div className="p-3 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg-sub)] space-y-1">
              <div className="font-semibold flex items-center gap-1.5">
                <AlertTriangle size={14} />
                <span>Confirmed Expiring Items ({carrierExpiring.length})</span>
              </div>
              {carrierExpiring.map((item) => (
                <div key={item.document_id} className="text-[11px] text-[var(--color-grey)]">
                  {item.doc_category}: {item.original_filename} — {item.days_remaining} day(s) remaining
                </div>
              ))}
            </div>
          )}

          <div className="space-y-2">
            <div className="font-semibold text-[11px] uppercase tracking-wider text-[var(--color-grey)]">
              Vault Documents ({docs.length})
            </div>
            {docs.length === 0 ? (
              <div className="p-4 border border-[var(--color-border)] rounded-lg text-center text-[var(--color-grey)]">
                No compliance documents uploaded for this carrier yet (authority, COI, W-9, NOA).
              </div>
            ) : (
              <div className="divide-y divide-[var(--color-border)] border border-[var(--color-border)] rounded-lg">
                {docs.map((doc) => (
                  <div key={doc.id} className="p-3 flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <div className="font-semibold flex items-center gap-1.5">
                        <FileText size={13} />
                        <span>{doc.doc_category}</span>
                        <span className="text-[10px] text-[var(--color-grey)]">v{doc.version}</span>
                      </div>
                      <div className="text-[11px] text-[var(--color-grey)] truncate">
                        {doc.original_filename} • Status: {doc.confirmation_status}
                      </div>
                      {doc.confirmed_expiry_date && (
                        <div className="text-[10px] text-[var(--color-grey)]">
                          Confirmed expiry: {new Date(doc.confirmed_expiry_date).toLocaleDateString()}
                        </div>
                      )}
                      {!doc.confirmed_expiry_date && doc.proposed_expiry_date && (
                        <div className="text-[10px] text-[var(--color-grey)]">
                          Proposed OCR expiry (unconfirmed): {new Date(doc.proposed_expiry_date).toLocaleDateString()}
                        </div>
                      )}
                    </div>

                    {doc.confirmation_status === 'unconfirmed' ? (
                      <button
                        type="button"
                        onClick={() => confirmMutation.mutate(doc.id)}
                        disabled={confirmMutation.isPending}
                        className="px-2.5 py-1 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold shrink-0"
                      >
                        Confirm Dates
                      </button>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-[11px] text-[var(--color-grey)] shrink-0">
                        <CheckCircle2 size={13} />
                        <span>Authoritative</span>
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="border-t border-[var(--color-border)] pt-3 space-y-2">
            <div className="font-semibold text-[11px]">Broker Onboarding Packet Generator</div>
            <div className="flex gap-2">
              <input
                type="text"
                value={brokerName}
                onChange={(e) => setBrokerName(e.target.value)}
                placeholder="Broker name (e.g. Echo Global)"
                className="flex-1 px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
              />
              <button
                type="button"
                onClick={() => packetMutation.mutate()}
                disabled={packetMutation.isPending}
                className="px-3 py-1.5 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold"
              >
                Assemble Packet PDF
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
