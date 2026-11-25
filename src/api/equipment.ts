import { apiFetch } from './client';
import { EquipmentUnit } from './types';

export interface ListEquipmentResponse {
  items: EquipmentUnit[];
  total: number;
}

export async function listEquipment(carrierId?: string): Promise<ListEquipmentResponse> {
  const query = carrierId ? `?carrier_id=${encodeURIComponent(carrierId)}` : '';
  return apiFetch<ListEquipmentResponse>(`/v1/equipment${query}`);
}

export async function getEquipment(id: string): Promise<EquipmentUnit> {
  return apiFetch<EquipmentUnit>(`/v1/equipment/${id}`);
}

export async function createEquipment(data: Partial<EquipmentUnit>): Promise<EquipmentUnit> {
  return apiFetch<EquipmentUnit>('/v1/equipment', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateEquipment(id: string, data: Partial<EquipmentUnit>): Promise<EquipmentUnit> {
  return apiFetch<EquipmentUnit>(`/v1/equipment/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function deleteEquipment(id: string): Promise<void> {
  return apiFetch<void>(`/v1/equipment/${id}`, {
    method: 'DELETE',
  });
}
