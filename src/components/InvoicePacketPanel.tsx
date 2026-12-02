import { useState } from 'react';
import { FileCheck2, FileText, Send, CheckCircle2, AlertTriangle, Calculator } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  calculateAccessorialClaim,
  checkFactoringPacket,
  createLoadInvoice,
  listInvoices,
  recordInvoicePayment,
  sendInvoicePacket,
} from '../api/invoicing';

interface Props {
  loadId: string;
}

export function InvoicePacketPanel({ loadId }: Props) {
  const queryClient = useQueryClient();
  const [recipientEmail, setRecipientEmail] = useState('');
  const [channel, setChannel] = useState<'broker_email' | 'factor_email' | 'download_only'>('broker_email');
  const [approved, setApproved] = useState(false);
  const [paymentAmount, setPaymentAmount] = useState('');
  const [paymentRef, setPaymentRef] = useState('');

  const { data: invoices = [] } = useQuery({
    queryKey: ['invoices'],
    queryFn: listInvoices,
  });

  const loadInvoice = invoices.find((inv) => inv.load_id === loadId);

  const createMutation = useMutation({
    mutationFn: () => createLoadInvoice(loadId),
    onSuccess: (inv) => {
      toast.success(`Draft invoice ${inv.invoice_number} created`);
      queryClient.invalidateQueries({ queryKey: ['invoices'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const packetMutation = useMutation({
    mutationFn: (invoiceId: string) => checkFactoringPacket(invoiceId, 'pdf'),
    onSuccess: (res) => {
      if (res.complete) {
        toast.success(`Factoring packet ready (${res.confirmed_documents.length} confirmed docs)`);
      } else {
        toast.warning(`Missing confirmed docs: ${res.missing_documents.join(', ')}`);
      }
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const sendMutation = useMutation({
    mutationFn: (invoiceId: string) =>
      sendInvoicePacket(invoiceId, recipientEmail, channel, approved),
    onSuccess: (inv) => {
      toast.success(`Invoice ${inv.invoice_number} queued for submission`);
      queryClient.invalidateQueries({ queryKey: ['invoices'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const paymentMutation = useMutation({
    mutationFn: (invoiceId: string) =>
      recordInvoicePayment(invoiceId, paymentAmount, paymentRef || undefined),
    onSuccess: (inv) => {
      toast.success(`Payment recorded — status: ${inv.status}`);
      setPaymentAmount('');
      setPaymentRef('');
      queryClient.invalidateQueries({ queryKey: ['invoices'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const detentionMutation = useMutation({
    mutationFn: () => calculateAccessorialClaim(loadId, 'detention'),
    onSuccess: (res) => {
      if (res.computable) {
        toast.success(`Detention computed: $${res.amount_usd} (${res.billable_hours}h billable)`);
      } else {
        toast.warning(res.reason || 'Detention not computable (missing data)');
      }
    },
    onError: (err: Error) => toast.error(err.message),
  });

  return (
    <div className="space-y-3 border border-[var(--color-border)] rounded-lg p-3 bg-[var(--color-bg)] text-xs text-[var(--color-ink)]">
      <div className="flex items-center justify-between">
        <div className="font-semibold flex items-center gap-2">
          <FileText size={15} />
          <span>Invoicing &amp; Factoring Packet</span>
        </div>
        <button
          type="button"
          onClick={() => detentionMutation.mutate()}
          disabled={detentionMutation.isPending}
          className="px-2 py-1 border border-[var(--color-border)] rounded-lg text-[11px] flex items-center gap-1 hover:border-[var(--color-ink)]"
        >
          <Calculator size={12} />
          <span>Calc Detention</span>
        </button>
      </div>

      {!loadInvoice ? (
        <div className="space-y-2">
          <p className="text-[var(--color-grey)]">
            No invoice created for this load yet. Requires confirmed BOL &amp; POD before external submission.
          </p>
          <button
            type="button"
            onClick={() => createMutation.mutate()}
            disabled={createMutation.isPending}
            className="w-full py-2 px-3 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold"
          >
            {createMutation.isPending ? 'Creating Draft...' : 'Generate Draft Invoice'}
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2">
            <div>
              <div className="font-semibold">{loadInvoice.invoice_number}</div>
              <div className="text-[11px] text-[var(--color-grey)]">
                Status: {loadInvoice.status} • Terms: {loadInvoice.payment_terms}
              </div>
            </div>
            <div className="text-right">
              <div className="font-semibold">${loadInvoice.total_usd}</div>
              <div className="text-[11px] text-[var(--color-grey)]">
                Paid: ${loadInvoice.amount_paid_usd}
              </div>
            </div>
          </div>

          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => packetMutation.mutate(loadInvoice.id)}
              disabled={packetMutation.isPending}
              className="flex-1 py-1.5 px-2.5 border border-[var(--color-border)] rounded-lg flex items-center justify-center gap-1.5 hover:border-[var(--color-ink)]"
            >
              <FileCheck2 size={13} />
              <span>Check Packet Completeness</span>
            </button>
          </div>

          {packetMutation.data && (
            <div className="p-2 border border-[var(--color-border)] rounded-lg text-[11px] flex items-start gap-2">
              {packetMutation.data.complete ? (
                <CheckCircle2 size={14} className="shrink-0 mt-0.5" />
              ) : (
                <AlertTriangle size={14} className="shrink-0 mt-0.5" />
              )}
              <div>
                {packetMutation.data.complete
                  ? `Packet complete (${packetMutation.data.confirmed_documents.join(', ')})`
                  : `Missing confirmed docs: ${packetMutation.data.missing_documents.join(', ')}`}
              </div>
            </div>
          )}

          {loadInvoice.status === 'draft' && (
            <div className="space-y-2 border-t border-[var(--color-border)] pt-2">
              <div className="text-[11px] font-semibold">Approved Submission</div>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="email"
                  value={recipientEmail}
                  onChange={(e) => setRecipientEmail(e.target.value)}
                  placeholder="billing@broker.com"
                  className="px-2 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
                />
                <select
                  value={channel}
                  onChange={(e) => setChannel(e.target.value as typeof channel)}
                  className="px-2 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
                >
                  <option value="broker_email">Broker Email</option>
                  <option value="factor_email">Factoring Email</option>
                  <option value="download_only">Freeze Snapshot Only</option>
                </select>
              </div>
              <label className="flex items-center gap-2 text-[11px]">
                <input
                  type="checkbox"
                  checked={approved}
                  onChange={(e) => setApproved(e.target.checked)}
                />
                <span>Dispatcher confirms amounts &amp; docs before sending externally</span>
              </label>
              <button
                type="button"
                onClick={() => sendMutation.mutate(loadInvoice.id)}
                disabled={sendMutation.isPending || !approved || !recipientEmail.trim()}
                className="w-full py-1.5 px-3 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold flex items-center justify-center gap-1.5 disabled:opacity-40"
              >
                <Send size={13} />
                <span>Queue Approved Invoice</span>
              </button>
            </div>
          )}

          {(loadInvoice.status === 'sent' || loadInvoice.status === 'partially_paid') && (
            <div className="space-y-2 border-t border-[var(--color-border)] pt-2">
              <div className="text-[11px] font-semibold">Manual Payment Tracking</div>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  step="0.01"
                  value={paymentAmount}
                  onChange={(e) => setPaymentAmount(e.target.value)}
                  placeholder="Amount USD"
                  className="px-2 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
                />
                <input
                  type="text"
                  value={paymentRef}
                  onChange={(e) => setPaymentRef(e.target.value)}
                  placeholder="ACH / Check Ref"
                  className="px-2 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
                />
              </div>
              <button
                type="button"
                onClick={() => paymentMutation.mutate(loadInvoice.id)}
                disabled={paymentMutation.isPending || !paymentAmount}
                className="w-full py-1.5 px-3 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold disabled:opacity-40"
              >
                Record Manual Payment
              </button>
            </div>
          )}

          <div className="text-[10px] text-[var(--color-grey)]">{loadInvoice.tax_note}</div>
        </div>
      )}
    </div>
  );
}
