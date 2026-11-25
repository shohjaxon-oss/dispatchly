import { apiFetch } from './client';
import { DashboardSummary } from './types';

export async function getDashboardSummary(): Promise<DashboardSummary> {
  return apiFetch<DashboardSummary>('/v1/dashboard/summary');
}
