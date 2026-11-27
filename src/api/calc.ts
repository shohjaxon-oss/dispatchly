import { apiFetch } from './client';

export interface ProfitCalculationRequest {
  load_id?: string;
  gross_rate_usd?: number | null;
  loaded_miles?: number | null;
  deadhead_miles?: number;
  diesel_price_per_gal?: number | null;
  truck_mpg?: number;
  other_cost_per_mile?: number;
  target_min_rpm?: number;
  target_margin_pct?: number;
}

export interface ProfitCalculationResponse {
  gross_rate_usd: number | null;
  loaded_miles: number | null;
  deadhead_miles: number;
  total_miles: number | null;
  gross_rpm: number | null;
  all_in_rpm: number | null;
  diesel_price_per_gal: number | null;
  truck_mpg: number;
  fuel_gallons: number | null;
  est_fuel_cost: number | null;
  other_cost_per_mile: number;
  est_other_cost: number | null;
  total_cost: number | null;
  net_profit: number | null;
  net_rpm: number | null;
  margin_pct: number | null;
  verdict: string;
  target_min_rpm: number;
  target_margin_pct: number;
  assumptions: Record<string, unknown>;
}

export async function calculateProfit(
  req: ProfitCalculationRequest
): Promise<ProfitCalculationResponse> {
  return apiFetch<ProfitCalculationResponse>('/v1/calc/profit', {
    method: 'POST',
    body: JSON.stringify(req),
  });
}
