import { apiFetch } from './client';

export interface VerificationSignal {
  id: string;
  rule_code: string;
  severity: 'info' | 'warning' | 'critical';
  title: string;
  description: string;
  factual_basis?: Record<string, unknown>;
}

export interface BrokerVerificationResponse {
  id: string;
  broker_id: string;
  dot_number: string | null;
  mc_number: string | null;
  legal_name: string;
  dba_name: string | null;
  operating_status: string;
  is_authorized_broker: boolean;
  bond_status: string;
  bond_amount_usd: number | null;
  bond_carrier: string | null;
  safety_rating: string | null;
  is_override: boolean;
  override_notes: string | null;
  verification_status: 'verified' | 'warning' | 'dnu' | 'unknown';
  source_endpoint: string;
  retrieved_at: string;
  signals: VerificationSignal[];
}

export interface OverrideVerificationRequest {
  status: 'verified' | 'warning' | 'dnu';
  reason: string;
}

export async function getBrokerVerification(brokerId: string): Promise<BrokerVerificationResponse> {
  return apiFetch<BrokerVerificationResponse>(`/v1/brokers/${brokerId}/verification`);
}

export async function triggerBrokerVerification(brokerId: string): Promise<BrokerVerificationResponse> {
  return apiFetch<BrokerVerificationResponse>(`/v1/brokers/${brokerId}/verify`, {
    method: 'POST',
  });
}

export async function getBrokerVerificationHistory(brokerId: string): Promise<BrokerVerificationResponse[]> {
  return apiFetch<BrokerVerificationResponse[]>(`/v1/brokers/${brokerId}/verification/history`);
}

export async function overrideBrokerVerification(
  brokerId: string,
  request: OverrideVerificationRequest
): Promise<BrokerVerificationResponse> {
  return apiFetch<BrokerVerificationResponse>(`/v1/brokers/${brokerId}/verification/override`, {
    method: 'POST',
    body: JSON.stringify(request),
  });
}
