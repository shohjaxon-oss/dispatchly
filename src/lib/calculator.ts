import type { Load } from './types';

export interface ProfitBreakdown {
  loadedMiles: number | null;
  deadheadMiles: number;
  totalMiles: number | null;
  rateUsd: number | null;
  grossRpm: number | null;
  dieselPricePerGal: number | null;
  truckMpg: number | null;
  fuelGallons: number | null;
  estFuelCost: number | null;
  estTollsCost: number | null;
  totalVariableCost: number | null;
  netProfit: number | null;
  netRpm: number | null;
  historicalLaneAvgRpm: number | null;
  historicalLaneAvgTotal: number | null;
  rateVsHistoricalPct: number | null;
  recommendation: 'strong_profit' | 'fair_market' | 'low_rate' | 'insufficient_data';
  recommendedCounterOffer: number | null;
  profitMarginPct: number | null;
}

/**
 * Computes profit breakdown strictly from explicit inputs.
 * Missing inputs return null rather than fabricated lane rates or default fuel prices.
 */
export function calculateProfit(
  load: Partial<Load>,
  deadheadOverride?: number,
  dieselPrice?: number,
  mpg?: number,
): ProfitBreakdown {
  const loadedMiles = typeof load.miles === 'number' && load.miles > 0 ? load.miles : null;
  const deadheadMiles = Math.max(0, deadheadOverride ?? load.deadhead_mi ?? 0);
  const totalMiles = loadedMiles !== null ? loadedMiles + deadheadMiles : null;
  const rateUsd = typeof load.rate_usd === 'number' && load.rate_usd >= 0 ? load.rate_usd : null;

  const grossRpm =
    rateUsd !== null && loadedMiles !== null && loadedMiles > 0
      ? parseFloat((rateUsd / loadedMiles).toFixed(2))
      : null;

  const validDiesel = typeof dieselPrice === 'number' && dieselPrice > 0 ? dieselPrice : null;
  const validMpg = typeof mpg === 'number' && mpg > 0 ? mpg : null;

  const fuelGallons =
    totalMiles !== null && validMpg !== null ? Math.round(totalMiles / validMpg) : null;
  const estFuelCost =
    totalMiles !== null && validMpg !== null && validDiesel !== null
      ? Math.round((totalMiles / validMpg) * validDiesel)
      : null;

  const estTollsCost = null;
  const totalVariableCost = estFuelCost;
  const netProfit =
    rateUsd !== null && totalVariableCost !== null ? rateUsd - totalVariableCost : null;
  const netRpm =
    netProfit !== null && totalMiles !== null && totalMiles > 0
      ? parseFloat((netProfit / totalMiles).toFixed(2))
      : null;
  const profitMarginPct =
    netProfit !== null && rateUsd !== null && rateUsd > 0
      ? Math.round((netProfit / rateUsd) * 100)
      : null;

  return {
    loadedMiles,
    deadheadMiles,
    totalMiles,
    rateUsd,
    grossRpm,
    dieselPricePerGal: validDiesel,
    truckMpg: validMpg,
    fuelGallons,
    estFuelCost,
    estTollsCost,
    totalVariableCost,
    netProfit,
    netRpm,
    historicalLaneAvgRpm: null,
    historicalLaneAvgTotal: null,
    rateVsHistoricalPct: null,
    recommendation: 'insufficient_data',
    recommendedCounterOffer: null,
    profitMarginPct,
  };
}
