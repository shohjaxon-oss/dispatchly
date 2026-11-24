import type { Load } from './types';

export interface ProfitBreakdown {
  loadedMiles: number;
  deadheadMiles: number;
  totalMiles: number;
  rateUsd: number;
  grossRpm: number;
  dieselPricePerGal: number;
  truckMpg: number;
  fuelGallons: number;
  estFuelCost: number;
  estTollsCost: number;
  totalVariableCost: number;
  netProfit: number;
  netRpm: number;
  historicalLaneAvgRpm: number;
  historicalLaneAvgTotal: number;
  rateVsHistoricalPct: number;
  recommendation: 'strong_profit' | 'fair_market' | 'low_rate';
  recommendedCounterOffer: number;
  profitMarginPct: number;
}

// Typical US diesel price and truck consumption
export const DIESEL_PRICE_PER_GAL = 3.85;
export const TRUCK_MPG = 6.5;

// Approximate historical market rates for common lanes ($/mile)
const HISTORICAL_LANE_RATES: Record<string, number> = {
  'IL-TX': 2.58,
  'TX-IL': 2.25,
  'GA-FL': 2.75,
  'FL-GA': 1.85, // notorious outbound Florida backhaul
  'CA-AZ': 2.95,
  'AZ-CA': 2.10,
  'OH-PA': 3.10,
  'PA-OH': 2.65,
  'NC-NJ': 2.85,
  'NJ-NC': 2.40,
  'MO-TN': 2.70,
  'TN-MO': 2.50,
};

export function getHistoricalLaneRpm(originState: string, destState: string): number {
  const key = `${originState.toUpperCase()}-${destState.toUpperCase()}`;
  return HISTORICAL_LANE_RATES[key] || 2.45;
}

export function calculateProfit(
  load: Partial<Load>,
  deadheadOverride?: number,
  dieselPrice: number = DIESEL_PRICE_PER_GAL,
  mpg: number = TRUCK_MPG,
): ProfitBreakdown {
  const loadedMiles = load.miles || 500;
  const deadheadMiles = deadheadOverride ?? load.deadhead_mi ?? 45;
  const totalMiles = loadedMiles + deadheadMiles;
  const rateUsd = load.rate_usd || 0;

  const grossRpm = loadedMiles > 0 ? rateUsd / loadedMiles : 0;
  const fuelGallons = totalMiles / mpg;
  const estFuelCost = Math.round(fuelGallons * dieselPrice);

  // Estimate tolls: roughly $0.05/mile average across US interstate system
  const estTollsCost = Math.round(loadedMiles * 0.05);
  const totalVariableCost = estFuelCost + estTollsCost;
  const netProfit = rateUsd - totalVariableCost;
  const netRpm = totalMiles > 0 ? netProfit / totalMiles : 0;

  const historicalLaneAvgRpm = getHistoricalLaneRpm(load.origin_state || '', load.destination_state || '');
  const historicalLaneAvgTotal = Math.round(loadedMiles * historicalLaneAvgRpm);

  const rateVsHistoricalPct = historicalLaneAvgTotal > 0
    ? Math.round(((rateUsd - historicalLaneAvgTotal) / historicalLaneAvgTotal) * 100)
    : 0;

  let recommendation: 'strong_profit' | 'fair_market' | 'low_rate' = 'fair_market';
  let recommendedCounterOffer = rateUsd;

  if (rateVsHistoricalPct >= 6) {
    recommendation = 'strong_profit';
    recommendedCounterOffer = rateUsd;
  } else if (rateVsHistoricalPct < -4) {
    recommendation = 'low_rate';
    // Recommend at least historic average + 5% negotiation cushion
    recommendedCounterOffer = Math.ceil((historicalLaneAvgTotal * 1.06) / 25) * 25;
  } else {
    recommendation = 'fair_market';
    recommendedCounterOffer = Math.ceil((rateUsd + 150) / 25) * 25;
  }

  const profitMarginPct = rateUsd > 0 ? Math.round((netProfit / rateUsd) * 100) : 0;

  return {
    loadedMiles,
    deadheadMiles,
    totalMiles,
    rateUsd,
    grossRpm: parseFloat(grossRpm.toFixed(2)),
    dieselPricePerGal: dieselPrice,
    truckMpg: mpg,
    fuelGallons: Math.round(fuelGallons),
    estFuelCost,
    estTollsCost,
    totalVariableCost,
    netProfit,
    netRpm: parseFloat(netRpm.toFixed(2)),
    historicalLaneAvgRpm,
    historicalLaneAvgTotal,
    rateVsHistoricalPct,
    recommendation,
    recommendedCounterOffer,
    profitMarginPct,
  };
}
