import { apiFetch } from './client';

export interface LaneSummary {
  origin_state: string;
  dest_state: string;
  sample_size: number;
  insufficient_data: boolean;
  median_rate: number | null;
  p25_rate: number | null;
  p75_rate: number | null;
  min_rate: number | null;
  max_rate: number | null;
  avg_rpm: number | null;
  earliest_date: string | null;
  latest_date: string | null;
  source: string;
}

export interface LaneDetailResponse {
  origin_state: string;
  dest_state: string;
  sample_size: number;
  insufficient_data: boolean;
  lookback_days: number;
  median_rate: number | null;
  p25_rate: number | null;
  p75_rate: number | null;
  min_rate: number | null;
  max_rate: number | null;
  avg_rpm: number | null;
  loads: Array<{
    load_id: string;
    rate: number;
    miles: number | null;
    created_at: string | null;
    status: string;
  }>;
  source: string;
  note: string;
}

export interface BrokerRateSummary {
  broker_id: string;
  sample_size: number;
  insufficient_data: boolean;
  avg_rate: number | null;
  min_rate: number | null;
  max_rate: number | null;
  last_rate: number | null;
  last_booked_date: string | null;
  source: string;
}

export async function getLaneSummaries(lookbackDays = 90): Promise<LaneSummary[]> {
  return apiFetch<LaneSummary[]>(`/v1/analytics/lanes?lookback_days=${lookbackDays}`);
}

export async function getLaneDetail(
  originState: string,
  destState: string,
  lookbackDays = 90
): Promise<LaneDetailResponse> {
  return apiFetch<LaneDetailResponse>(
    `/v1/analytics/lanes/${encodeURIComponent(originState)}/${encodeURIComponent(destState)}?lookback_days=${lookbackDays}`
  );
}

export async function getBrokerRates(
  brokerId: string,
  lookbackDays = 180
): Promise<BrokerRateSummary> {
  return apiFetch<BrokerRateSummary>(
    `/v1/analytics/brokers/${brokerId}/rates?lookback_days=${lookbackDays}`
  );
}
