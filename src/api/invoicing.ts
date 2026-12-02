/**
 * Invoicing & Factoring Packet API Client (Step 08.3)
 */

import { apiFetch } from './client';

export interface InvoiceLineItem {
  id: string;
  item_type: string;
  description: string;
  quantity: string;
  unit_rate_usd: string;
  amount_usd: string;
  evidence_document_id: string | null;
}

export interface InvoicePaymentRecord {
  id: string;
  amount_usd: string;
  paid_at: string;
  payment_method: string;
  reference: string | null;
  notes: string | null;
}

export interface InvoiceRecord {
  id: string;
  load_id: string;
  carrier_id: string;
  broker_id: string | null;
  invoice_number: string;
  status: 'draft' | 'sent' | 'partially_paid' | 'paid' | 'void';
  currency: string;
  payment_terms: string;
  due_date: string | null;
  issued_at: string;
  sent_at: string | null;
  paid_at: string | null;
  subtotal_usd: string;
  total_usd: string;
  amount_paid_usd: string;
  immutable_pdf_sha256: string | null;
  recipient_email: string | null;
  submission_channel: string | null;
  tax_note: string;
  lines: InvoiceLineItem[];
  payments: InvoicePaymentRecord[];
}

export interface PacketCompleteness {
  complete: boolean;
  missing_documents: string[];
  confirmed_documents: string[];
  packet_format: 'pdf' | 'zip';
  sha256: string | null;
  size_bytes: number | null;
}

export interface AccessorialCalcResult {
  computable: boolean;
  claim_type: string;
  amount_usd: string | null;
  billable_hours: string | null;
  total_dwell_hours: string | null;
  reason: string | null;
  evidence_summary: string | null;
}

export async function listInvoices(): Promise<InvoiceRecord[]> {
  return apiFetch<InvoiceRecord[]>('/v1/invoices');
}

export async function createLoadInvoice(
  loadId: string,
  paymentTerms = 'Net 30',
  locale: 'en' | 'uz' | 'ru' = 'en',
): Promise<InvoiceRecord> {
  return apiFetch<InvoiceRecord>(`/v1/loads/${loadId}/invoices`, {
    method: 'POST',
    body: JSON.stringify({
      payment_terms: paymentTerms,
      due_days: 30,
      include_load_rate_items: true,
      locale,
    }),
  });
}

export async function checkFactoringPacket(
  invoiceId: string,
  packetFormat: 'pdf' | 'zip' = 'pdf',
): Promise<PacketCompleteness> {
  return apiFetch<PacketCompleteness>(
    `/v1/invoices/${invoiceId}/packet?packet_format=${packetFormat}`,
    { method: 'POST' },
  );
}

export async function sendInvoicePacket(
  invoiceId: string,
  recipientEmail: string,
  channel: 'broker_email' | 'factor_email' | 'download_only',
  approvedByDispatcher: boolean,
): Promise<InvoiceRecord> {
  return apiFetch<InvoiceRecord>(`/v1/invoices/${invoiceId}/send`, {
    method: 'POST',
    body: JSON.stringify({
      recipient_email: recipientEmail,
      submission_channel: channel,
      approved_by_dispatcher: approvedByDispatcher,
      include_packet: true,
      packet_format: 'pdf',
    }),
  });
}

export async function recordInvoicePayment(
  invoiceId: string,
  amountUsd: string,
  reference?: string,
): Promise<InvoiceRecord> {
  return apiFetch<InvoiceRecord>(`/v1/invoices/${invoiceId}/payments`, {
    method: 'POST',
    body: JSON.stringify({
      amount_usd: amountUsd,
      reference,
    }),
  });
}

export async function calculateAccessorialClaim(
  loadId: string,
  claimType: 'detention' | 'layover',
): Promise<AccessorialCalcResult> {
  return apiFetch<AccessorialCalcResult>(
    `/v1/loads/${loadId}/accessorial-claims/calculate`,
    {
      method: 'POST',
      body: JSON.stringify({ claim_type: claimType }),
    },
  );
}
