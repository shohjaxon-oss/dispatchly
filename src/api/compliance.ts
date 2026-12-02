/**
 * Compliance Vault & Expiry Monitoring API Client (Step 08.4)
 */

import { apiFetch } from './client';

export interface ComplianceDoc {
  id: string;
  carrier_id: string;
  driver_id: string | null;
  doc_category: string;
  version: number;
  is_current_version: boolean;
  original_filename: string;
  proposed_expiry_date: string | null;
  proposed_policy_number: string | null;
  confirmed_expiry_date: string | null;
  confirmed_policy_number: string | null;
  confirmation_status: 'unconfirmed' | 'confirmed' | 'rejected';
  is_sensitive_driver_cred: boolean;
  privacy_notice: string | null;
  download_url: string | null;
}

export interface ExpiringComplianceItem {
  document_id: string;
  carrier_id: string;
  doc_category: string;
  original_filename: string;
  confirmed_expiry_date: string;
  days_remaining: number;
  matched_offset: number | null;
}

export interface CarrierPacketResult {
  complete: boolean;
  missing_categories: string[];
  included_documents: string[];
  sha256: string | null;
  size_bytes: number | null;
  queued_for_delivery: boolean;
}

export async function listComplianceDocuments(carrierId?: string): Promise<ComplianceDoc[]> {
  const qs = carrierId ? `?carrier_id=${encodeURIComponent(carrierId)}` : '';
  return apiFetch<ComplianceDoc[]>(`/v1/compliance/documents${qs}`);
}

export async function listExpiringDocuments(): Promise<ExpiringComplianceItem[]> {
  return apiFetch<ExpiringComplianceItem[]>('/v1/compliance/expiring');
}

export async function confirmComplianceDocument(
  documentId: string,
  confirmedExpiryDate?: string,
  confirmedPolicyNumber?: string,
): Promise<ComplianceDoc> {
  return apiFetch<ComplianceDoc>(`/v1/compliance/documents/${documentId}/confirm`, {
    method: 'POST',
    body: JSON.stringify({
      confirmed_expiry_date: confirmedExpiryDate || null,
      confirmed_policy_number: confirmedPolicyNumber || null,
    }),
  });
}

export async function generateCarrierPacket(
  carrierId: string,
  brokerName: string,
): Promise<CarrierPacketResult> {
  return apiFetch<CarrierPacketResult>('/v1/compliance/carrier-packet', {
    method: 'POST',
    body: JSON.stringify({
      carrier_id: carrierId,
      broker_name: brokerName,
      send_via_email: false,
      approved_by_dispatcher: false,
    }),
  });
}
