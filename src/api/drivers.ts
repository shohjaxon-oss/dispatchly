import { apiFetch } from './client';
import { Driver } from './types';

export interface ListDriversResponse {
  items: Driver[];
  total: number;
}

export async function listDrivers(carrierId?: string): Promise<ListDriversResponse> {
  const query = carrierId ? `?carrier_id=${encodeURIComponent(carrierId)}` : '';
  return apiFetch<ListDriversResponse>(`/v1/drivers${query}`);
}

export async function getDriver(id: string): Promise<Driver> {
  return apiFetch<Driver>(`/v1/drivers/${id}`);
}

export async function createDriver(data: Partial<Driver>): Promise<Driver> {
  return apiFetch<Driver>('/v1/drivers', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateDriver(id: string, data: Partial<Driver>): Promise<Driver> {
  return apiFetch<Driver>(`/v1/drivers/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function deleteDriver(id: string): Promise<void> {
  return apiFetch<void>(`/v1/drivers/${id}`, {
    method: 'DELETE',
  });
}
