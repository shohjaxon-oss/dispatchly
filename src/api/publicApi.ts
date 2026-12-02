/**
 * Public API Keys, Webhooks & Export/Import Client (Step 08.8)
 */

import { apiFetch } from './client';

export interface TenantApiKeyRecord {
  id: string;
  name: string;
  key_prefix: string;
  scopes: string[];
  rate_limit_per_min: number;
  last_used_at: string | null;
  revoked_at: string | null;
  created_at: string;
  raw_key?: string;
}

export interface WebhookEndpointRecord {
  id: string;
  url: string;
  description: string | null;
  events: string[];
  is_active: boolean;
  consecutive_failures: number;
  disabled_reason: string | null;
  signing_secret?: string;
}

export async function listApiKeys(): Promise<TenantApiKeyRecord[]> {
  return apiFetch<TenantApiKeyRecord[]>('/v1/developer/api-keys');
}

export async function createApiKey(name: string, scopes: string[]): Promise<TenantApiKeyRecord> {
  return apiFetch<TenantApiKeyRecord>('/v1/developer/api-keys', {
    method: 'POST',
    body: JSON.stringify({ name, scopes, rate_limit_per_min: 60 }),
  });
}

export async function revokeApiKey(keyId: string): Promise<TenantApiKeyRecord> {
  return apiFetch<TenantApiKeyRecord>(`/v1/developer/api-keys/${keyId}/revoke`, {
    method: 'POST',
  });
}

export async function listWebhooks(): Promise<WebhookEndpointRecord[]> {
  return apiFetch<WebhookEndpointRecord[]>('/v1/developer/webhooks');
}

export async function registerWebhook(url: string, events: string[]): Promise<WebhookEndpointRecord> {
  return apiFetch<WebhookEndpointRecord>('/v1/developer/webhooks', {
    method: 'POST',
    body: JSON.stringify({ url, events }),
  });
}

export async function exportTenantData(
  entity: 'loads' | 'brokers' | 'invoices',
  format: 'csv' | 'json',
): Promise<{ row_count: number; content: string | null; async_job_queued: boolean }> {
  return apiFetch('/v1/developer/export', {
    method: 'POST',
    body: JSON.stringify({ entity, format }),
  });
}
