import { apiFetch } from './client';

export interface InboundAddress {
  id: string;
  organization_id: string;
  carrier_id: string | null;
  token: string;
  email_address: string;
  local_part: string;
  description: string | null;
  is_active: boolean;
  allowed_domains: string[] | null;
  daily_quota: number;
  messages_count: number;
  created_at: string;
}

export interface Attachment {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  sha256_hash: string;
  extraction_status: string;
  extracted_text: string | null;
  ocr_confidence: number | null;
  page_count: number | null;
  download_url: string | null;
  created_at: string;
}

export interface InboundMessage {
  id: string;
  organization_id: string;
  inbound_address_id: string | null;
  carrier_id: string | null;
  load_id: string | null;
  channel: string;
  status: 'new' | 'processing' | 'needs_review' | 'linked' | 'ignored' | 'failed';
  stage: string;
  sender: string;
  recipient: string;
  subject: string;
  clean_text: string;
  snippet: string;
  thread_key: string | null;
  spf_result: string | null;
  dkim_result: string | null;
  dmarc_result: string | null;
  is_quarantined: boolean;
  quarantine_reason: string | null;
  extra_metadata: Record<string, unknown>;
  attachments: Attachment[];
  created_at: string;
}

export async function listInboundAddresses(): Promise<InboundAddress[]> {
  return apiFetch<InboundAddress[]>('/v1/inbound/addresses');
}

export async function createInboundAddress(data: {
  carrier_id?: string;
  description?: string;
  allowed_domains?: string[];
  daily_quota?: number;
}): Promise<InboundAddress> {
  return apiFetch<InboundAddress>('/v1/inbound/addresses', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function rotateInboundAddress(id: string): Promise<InboundAddress> {
  return apiFetch<InboundAddress>(`/v1/inbound/addresses/${id}/rotate`, {
    method: 'POST',
  });
}

export async function revokeInboundAddress(id: string): Promise<void> {
  return apiFetch<void>(`/v1/inbound/addresses/${id}`, {
    method: 'DELETE',
  });
}

export async function listInboundMessages(params: {
  status?: string;
  channel?: string;
  carrier_id?: string;
  search?: string;
  limit?: number;
  offset?: number;
} = {}): Promise<{ items: InboundMessage[]; total: number }> {
  const q = new URLSearchParams();
  if (params.status) q.append('status', params.status);
  if (params.channel) q.append('channel', params.channel);
  if (params.carrier_id) q.append('carrier_id', params.carrier_id);
  if (params.search) q.append('search', params.search);
  if (params.limit) q.append('limit', String(params.limit));
  if (params.offset) q.append('offset', String(params.offset));

  const qs = q.toString();
  return apiFetch<{ items: InboundMessage[]; total: number }>(`/v1/inbound/messages${qs ? `?${qs}` : ''}`);
}

export async function getInboundMessage(id: string): Promise<InboundMessage> {
  return apiFetch<InboundMessage>(`/v1/inbound/messages/${id}`);
}

export async function updateInboundMessage(
  id: string,
  data: { status?: string; carrier_id?: string | null; load_id?: string | null }
): Promise<InboundMessage> {
  return apiFetch<InboundMessage>(`/v1/inbound/messages/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
}

export async function pasteInboundMessage(data: {
  carrier_id?: string;
  load_id?: string;
  subject?: string;
  content: string;
}): Promise<InboundMessage> {
  return apiFetch<InboundMessage>('/v1/inbound/paste', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function uploadInboundFile(
  file: File,
  carrier_id?: string,
  load_id?: string
): Promise<InboundMessage> {
  const form = new FormData();
  form.append('file', file);
  if (carrier_id) form.append('carrier_id', carrier_id);
  if (load_id) form.append('load_id', load_id);

  return apiFetch<InboundMessage>('/v1/inbound/upload', {
    method: 'POST',
    body: form,
  });
}
