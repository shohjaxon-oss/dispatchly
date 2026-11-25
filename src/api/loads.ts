import { apiFetch } from './client';
import {
  Load,
  LoadAssignment,
  LoadRateItem,
  LoadStop,
} from './types';

export interface ListLoadsParams {
  status?: string;
  search?: string;
  carrier_id?: string;
  broker_id?: string;
  limit?: number;
  offset?: number;
}

export interface ListLoadsResponse {
  items: Load[];
  total: number;
}

export async function listLoads(params?: ListLoadsParams): Promise<ListLoadsResponse> {
  const searchParams = new URLSearchParams();
  if (params?.status) searchParams.set('status', params.status);
  if (params?.search) searchParams.set('search', params.search);
  if (params?.carrier_id) searchParams.set('carrier_id', params.carrier_id);
  if (params?.broker_id) searchParams.set('broker_id', params.broker_id);
  if (params?.limit) searchParams.set('limit', params.limit.toString());
  if (params?.offset) searchParams.set('offset', params.offset.toString());

  const query = searchParams.toString();
  return apiFetch<ListLoadsResponse>(`/v1/loads${query ? `?${query}` : ''}`);
}

export async function getLoad(id: string): Promise<Load> {
  return apiFetch<Load>(`/v1/loads/${id}`);
}

export interface CreateLoadStopInput {
  stop_sequence: number;
  stop_type: 'pickup' | 'delivery';
  address_raw: string;
  city: string;
  state: string;
  postal_code?: string | null;
  country?: string;
  window_start: string;
  window_end: string;
  appointment_ref?: string | null;
}

export interface CreateLoadRateItemInput {
  item_type: 'linehaul' | 'fuel_surcharge' | 'detention' | 'lumper' | 'tonu' | 'other';
  amount: number;
  currency?: string;
  notes?: string | null;
}

export interface CreateLoadInput {
  carrier_id?: string;
  broker_id?: string;
  reference_numbers?: string[];
  equipment_type: string;
  weight_lbs?: number;
  piece_count?: number;
  commodity?: string;
  temperature_f?: number;
  target_rate?: number;
  target_rpm?: number;
  currency?: string;
  notes?: string;
  stops: CreateLoadStopInput[];
  rate_items?: CreateLoadRateItemInput[];
}

export async function createLoad(data: CreateLoadInput): Promise<Load> {
  return apiFetch<Load>('/v1/loads', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateLoad(
  id: string,
  data: Partial<Load>,
  ifMatchVersion?: number
): Promise<Load> {
  const headers: HeadersInit = {};
  if (ifMatchVersion !== undefined) {
    headers['If-Match'] = ifMatchVersion.toString();
  }
  return apiFetch<Load>(`/v1/loads/${id}`, {
    method: 'PUT',
    headers,
    body: JSON.stringify(data),
  });
}

export async function addLoadStop(
  id: string,
  stop: Omit<LoadStop, 'id' | 'organization_id' | 'load_id' | 'created_at'>
): Promise<LoadStop> {
  return apiFetch<LoadStop>(`/v1/loads/${id}/stops`, {
    method: 'POST',
    body: JSON.stringify(stop),
  });
}

export async function addLoadRateItem(
  id: string,
  item: Omit<LoadRateItem, 'id' | 'organization_id' | 'load_id' | 'created_at'>
): Promise<LoadRateItem> {
  return apiFetch<LoadRateItem>(`/v1/loads/${id}/rates`, {
    method: 'POST',
    body: JSON.stringify(item),
  });
}

export async function assignLoadDriver(
  id: string,
  assignment: { driver_id: string; tractor_id?: string; trailer_id?: string }
): Promise<LoadAssignment> {
  return apiFetch<LoadAssignment>(`/v1/loads/${id}/assign`, {
    method: 'POST',
    body: JSON.stringify(assignment),
  });
}

export async function transitionLoadStatus(
  id: string,
  targetStatus: string,
  reason?: string
): Promise<Load> {
  return apiFetch<Load>(`/v1/loads/${id}/transition`, {
    method: 'POST',
    body: JSON.stringify({ target_status: targetStatus, reason }),
  });
}

export async function deleteLoad(id: string): Promise<void> {
  return apiFetch<void>(`/v1/loads/${id}`, {
    method: 'DELETE',
  });
}
