import type { Broker, CarrierClient, Driver, Load, LoadWithRefs } from './types';

export function money(n: number | null | undefined): string {
  if (n === null || n === undefined) return '—';
  return '$' + Number(n).toLocaleString('en-US', { maximumFractionDigits: 0 });
}

export function rpm(load: Load): number | null {
  if (load.rate_usd === null || !load.miles) return null;
  return load.rate_usd / load.miles;
}

export function netEstimate(load: Load): number | null {
  if (load.rate_usd === null) return null;
  const fuel = load.est_fuel_usd ?? 0;
  return load.rate_usd - fuel;
}

export function netRpm(load: Load): number | null {
  if (!load.miles) return null;
  const net = netEstimate(load);
  if (net === null) return null;
  return net / load.miles;
}

export function trustPct(c: number): string {
  return Math.round(c * 100) + '%';
}

export function riskBadgeClasses(flag: Broker['risk_flag']): string {
  switch (flag) {
    case 'green':
      return 'bg-surface text-ink border border-line font-medium';
    case 'yellow':
      return 'bg-surface text-text-2 border border-line-dark font-medium';
    case 'red':
      return 'bg-ink text-white border border-ink font-semibold';
  }
}

export function statusBadgeClasses(status: Load['status']): string {
  switch (status) {
    case 'new':
      return 'bg-ink text-white border border-ink font-medium';
    case 'negotiating':
      return 'bg-surface text-ink border border-line-dark font-semibold';
    case 'assigned':
      return 'bg-surface text-text-2 border border-line';
    case 'in_transit':
      return 'bg-ink-800 text-white font-medium border border-ink-800';
    case 'delivered':
      return 'bg-surface text-muted border border-line';
    case 'problem':
      return 'bg-ink text-white border border-ink font-bold';
  }
}

export function lane(load: Load): string {
  return `${load.origin_city}, ${load.origin_state} → ${load.destination_city}, ${load.destination_state}`;
}

export function attachRefs(
  loads: Load[],
  brokers: Broker[],
  carriers: CarrierClient[],
  drivers: Driver[],
): LoadWithRefs[] {
  return loads.map((l) => ({
    ...l,
    broker: brokers.find((b) => b.id === l.broker_id),
    carrier: carriers.find((c) => c.id === l.carrier_client_id),
    driver: drivers.find((d) => d.carrier_client_id === l.carrier_client_id),
  }));
}
