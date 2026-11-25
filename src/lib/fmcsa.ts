import type { RiskFlag } from './types';

export interface FMCSAResult {
  mcNumber: string | null;
  dotNumber: string | null;
  legalName: string;
  dbaName?: string;
  authorityStatus: 'AUTHORIZED' | 'NOT_AUTHORIZED' | 'PENDING' | 'UNKNOWN';
  operatingType: 'BROKER' | 'CARRIER' | 'FREIGHT_FORWARDER' | 'UNKNOWN';
  bondStatus: 'ACTIVE' | 'INACTIVE' | 'EXPIRED' | 'UNKNOWN';
  bondAmount: number | null;
  bondUnderwriter: string | null;
  safetyRating: 'Satisfactory' | 'Conditional' | 'Unsatisfactory' | 'None' | 'Unknown';
  inspectionScorePct: number | null;
  daysActive: number | null;
  riskFlag: RiskFlag;
  riskReasons: string[];
  fraudSignals: string[];
  source: 'unconnected' | 'demo_fixture';
}

/**
 * Truth-first FMCSA verification stub.
 * Real FMCSA verification is implemented in Step 06 on the backend.
 * Never fabricates green "AUTHORIZED" results or mock safety ratings.
 */
export function verifyBrokerFMCSA(name: string, mcNumber?: string | null): FMCSAResult {
  const cleanName = name.trim() || 'Unknown Broker';
  const cleanMc = mcNumber?.trim() || null;

  return {
    mcNumber: cleanMc,
    dotNumber: null,
    legalName: cleanName,
    authorityStatus: 'UNKNOWN',
    operatingType: 'UNKNOWN',
    bondStatus: 'UNKNOWN',
    bondAmount: null,
    bondUnderwriter: null,
    safetyRating: 'Unknown',
    inspectionScorePct: null,
    daysActive: null,
    riskFlag: 'yellow',
    riskReasons: ['FMCSA verification backend is not connected yet (Step 06).'],
    fraudSignals: [],
    source: import.meta.env.VITE_DEMO_MODE === 'true' ? 'demo_fixture' : 'unconnected',
  };
}
