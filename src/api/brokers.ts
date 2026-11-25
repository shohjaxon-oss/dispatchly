import { apiFetch } from './client';
import { Broker, BrokerContact } from './types';

export interface ListBrokersResponse {
  items: Broker[];
  total: number;
}

export async function listBrokers(search?: string): Promise<ListBrokersResponse> {
  const query = search ? `?search=${encodeURIComponent(search)}` : '';
  return apiFetch<ListBrokersResponse>(`/v1/brokers${query}`);
}

export async function getBroker(id: string): Promise<Broker> {
  return apiFetch<Broker>(`/v1/brokers/${id}`);
}

export async function createBroker(data: Partial<Broker>): Promise<Broker> {
  return apiFetch<Broker>('/v1/brokers', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateBroker(
  id: string,
  data: Partial<Broker>,
  ifMatchVersion?: number
): Promise<Broker> {
  const headers: HeadersInit = {};
  if (ifMatchVersion !== undefined) {
    headers['If-Match'] = ifMatchVersion.toString();
  }
  return apiFetch<Broker>(`/v1/brokers/${id}`, {
    method: 'PUT',
    headers,
    body: JSON.stringify(data),
  });
}

export async function addBrokerContact(
  brokerId: string,
  contact: Partial<BrokerContact>
): Promise<BrokerContact> {
  return apiFetch<BrokerContact>(`/v1/brokers/${brokerId}/contacts`, {
    method: 'POST',
    body: JSON.stringify(contact),
  });
}
