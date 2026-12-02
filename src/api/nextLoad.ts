/**
 * Next-Load Deadhead Assistant API Client (Step 08.6)
 */

import { apiFetch } from './client';

export interface CandidateLoadRecommendation {
  load_id: string;
  reference_numbers: string[];
  origin: string;
  destination: string;
  equipment_type: string;
  pickup_window_start: string | null;
  pickup_window_end: string | null;
  deadhead_miles: number | null;
  loaded_miles: number | null;
  gross_rate_usd: number | null;
  estimated_net_profit_usd: number | null;
  net_rpm: number | null;
  appointment_feasible: boolean | null;
  broker_name: string | null;
  broker_verification_status: string;
  confidence: 'high' | 'medium' | 'low';
  assumptions: string[];
  missing_inputs: string[];
  action_draft_only: boolean;
}

export interface NextLoadRecommendResponse {
  hos_evaluated: false;
  hos_disclaimer: string;
  driver_available_hours_manual: number | null;
  driver_position_source: string;
  available_from_at: string;
  recommendations: CandidateLoadRecommendation[];
}

export async function recommendNextLoads(payload: {
  driver_id?: string;
  available_from_city?: string;
  available_from_state?: string;
  max_deadhead_miles?: number;
  window_hours?: number;
  driver_available_hours_manual?: number;
}): Promise<NextLoadRecommendResponse> {
  return apiFetch<NextLoadRecommendResponse>('/v1/next-load/recommend', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function createNextLoadDraftAssignment(
  loadId: string,
  driverId: string,
): Promise<{ status: string; hos_disclaimer: string }> {
  return apiFetch<{ status: string; hos_disclaimer: string }>(
    '/v1/next-load/draft-assignment',
    {
      method: 'POST',
      body: JSON.stringify({
        load_id: loadId,
        driver_id: driverId,
        dispatcher_confirmed: false,
      }),
    },
  );
}
