/**
 * Saved Lane Radar & Broker Scorecard API Client (Step 08.5)
 */

import { apiFetch } from './client';

export interface SavedLaneSearch {
  id: string;
  name: string;
  origin_states: string[];
  dest_states: string[];
  equipment_types: string[];
  min_rpm: string | null;
  broker_ids: string[];
  window_days: number;
  is_active: boolean;
  created_at: string;
}

export interface LaneMatchRecord {
  id: string;
  saved_search_id: string;
  saved_search_name: string | null;
  load_id: string;
  rpm_computed: string | null;
  explanation: string[];
  matched_at: string;
}

export interface ScorecardMetric {
  name: string;
  value: number | null;
  unit: string;
  n: number;
  min_sample_size: number;
  period_days: number;
  status: 'computed' | 'insufficient_data';
  explanation: string;
}

export interface BrokerScorecard {
  broker_id: string;
  broker_name: string;
  period_days: number;
  min_sample_size: number;
  total_loads_together: number;
  metrics: ScorecardMetric[];
  generated_at: string;
}

export async function listSavedLaneSearches(): Promise<SavedLaneSearch[]> {
  return apiFetch<SavedLaneSearch[]>('/v1/radar/searches');
}

export async function createSavedLaneSearch(payload: {
  name: string;
  origin_states: string[];
  dest_states: string[];
  equipment_types: string[];
  min_rpm?: string | null;
  window_days?: number;
}): Promise<SavedLaneSearch> {
  return apiFetch<SavedLaneSearch>('/v1/radar/searches', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function deleteSavedLaneSearch(id: string): Promise<void> {
  await apiFetch<void>(`/v1/radar/searches/${id}`, { method: 'DELETE' });
}

export async function listRadarMatches(): Promise<LaneMatchRecord[]> {
  return apiFetch<LaneMatchRecord[]>('/v1/radar/matches');
}

export async function getBrokerScorecard(
  brokerId: string,
  periodDays = 180,
): Promise<BrokerScorecard> {
  return apiFetch<BrokerScorecard>(
    `/v1/brokers/${brokerId}/scorecard?period_days=${periodDays}`,
  );
}
