import { apiFetch } from './client';
import { Carrier } from './types';

export interface ListCarriersResponse {
  items: Carrier[];
  total: number;
}

export async function listCarriers(search?: string): Promise<ListCarriersResponse> {
  const query = search ? `?search=${encodeURIComponent(search)}` : '';
  return apiFetch<ListCarriersResponse>(`/v1/carriers${query}`);
}

export async function getCarrier(id: string): Promise<Carrier> {
  return apiFetch<Carrier>(`/v1/carriers/${id}`);
}

export async function createCarrier(data: Partial<Carrier>): Promise<Carrier> {
  return apiFetch<Carrier>('/v1/carriers', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateCarrier(
  id: string,
  data: Partial<Carrier>,
  ifMatchVersion?: number
): Promise<Carrier> {
  const headers: HeadersInit = {};
  if (ifMatchVersion !== undefined) {
    headers['If-Match'] = ifMatchVersion.toString();
  }
  return apiFetch<Carrier>(`/v1/carriers/${id}`, {
    method: 'PUT',
    headers,
    body: JSON.stringify(data),
  });
}

export async function deleteCarrier(id: string): Promise<void> {
  return apiFetch<void>(`/v1/carriers/${id}`, {
    method: 'DELETE',
  });
}
