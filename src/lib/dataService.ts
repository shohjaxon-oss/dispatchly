import type { Broker, CarrierClient, Driver, Load, LoadEvent, LoadStatus, LoadWithRefs } from './types';
import { verifyBrokerFMCSA } from './fmcsa';
import {
  DEMO_BROKERS,
  DEMO_CARRIERS,
  DEMO_DRIVERS,
  DEMO_EVENTS,
  DEMO_LOADS,
  DEMO_ORG,
} from '../demo/demoSeeds';

const STORAGE_KEY = 'yolbars_demo_state_v1';

interface LocalState {
  loads: Load[];
  brokers: Broker[];
  carriers: CarrierClient[];
  drivers: Driver[];
  events: LoadEvent[];
}

function emptyState(): LocalState {
  return {
    loads: [],
    brokers: [],
    carriers: [],
    drivers: [],
    events: [],
  };
}

function isDemoEnabled(): boolean {
  return import.meta.env.VITE_DEMO_MODE === 'true';
}

function loadDemoState(): LocalState {
  if (!isDemoEnabled()) {
    return emptyState();
  }

  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<LocalState>;
      if (Array.isArray(parsed.loads) && parsed.loads.length > 0) {
        return {
          loads: parsed.loads,
          brokers: parsed.brokers ?? [],
          carriers: parsed.carriers ?? [],
          drivers: parsed.drivers ?? [],
          events: parsed.events ?? [],
        };
      }
    }
  } catch (e) {
    console.warn('Failed to parse demo state:', e);
  }

  const initial: LocalState = {
    loads: DEMO_LOADS,
    brokers: DEMO_BROKERS,
    carriers: DEMO_CARRIERS,
    drivers: DEMO_DRIVERS,
    events: DEMO_EVENTS,
  };
  saveDemoState(initial);
  return initial;
}

function saveDemoState(state: LocalState): void {
  if (!isDemoEnabled()) return;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch (e) {
    console.warn('Failed to persist demo state:', e);
  }
}

type Listener = () => void;
const listeners = new Set<Listener>();

function notify(): void {
  listeners.forEach((l) => l());
}

export const dataService = {
  subscribe(fn: Listener) {
    listeners.add(fn);
    return () => {
      listeners.delete(fn);
    };
  },

  async getCarriers(): Promise<CarrierClient[]> {
    if (!isDemoEnabled()) return [];
    return loadDemoState().carriers;
  },

  async getBrokers(): Promise<Broker[]> {
    if (!isDemoEnabled()) return [];
    return loadDemoState().brokers;
  },

  async getDrivers(): Promise<Driver[]> {
    if (!isDemoEnabled()) return [];
    return loadDemoState().drivers;
  },

  async getLoads(carrierId?: string): Promise<LoadWithRefs[]> {
    if (!isDemoEnabled()) return [];
    const state = loadDemoState();
    const loads = carrierId
      ? state.loads.filter((l) => l.carrier_client_id === carrierId)
      : state.loads;

    return loads.map((l) => ({
      ...l,
      broker: state.brokers.find((b) => b.id === l.broker_id),
      carrier: state.carriers.find((c) => c.id === l.carrier_client_id),
      driver: state.drivers.find((d) => d.carrier_client_id === l.carrier_client_id),
      events: state.events.filter((e) => e.load_id === l.id),
    }));
  },

  async createLoad(loadData: Partial<Load> & { broker_name?: string; broker_mc?: string }): Promise<Load> {
    if (!isDemoEnabled()) {
      throw new Error('Backend API is not connected yet (Steps 02–03).');
    }

    const state = loadDemoState();
    let broker = state.brokers.find(
      (b) =>
        (loadData.broker_name && b.name.toLowerCase() === loadData.broker_name.toLowerCase()) ||
        (loadData.broker_mc && b.mc_number === loadData.broker_mc),
    );

    if (!broker && loadData.broker_name) {
      const fmcsa = verifyBrokerFMCSA(loadData.broker_name, loadData.broker_mc);
      const createdBroker: Broker = {
        id: `demo-broker-${Date.now()}`,
        organization_id: DEMO_ORG.id,
        name: loadData.broker_name,
        mc_number: fmcsa.mcNumber,
        dot_number: fmcsa.dotNumber,
        risk_flag: fmcsa.riskFlag,
        risk_note: fmcsa.riskReasons.join('; '),
        safety_rating: fmcsa.safetyRating,
        bond_amount: fmcsa.bondAmount ?? undefined,
        bond_active: fmcsa.bondStatus === 'ACTIVE',
        fraud_warning: fmcsa.fraudSignals.join('; '),
      };
      state.brokers.push(createdBroker);
      broker = createdBroker;
    }

    const newLoad: Load = {
      id: `demo-load-${Date.now()}`,
      organization_id: DEMO_ORG.id,
      carrier_client_id: loadData.carrier_client_id || state.carriers[0]?.id || null,
      broker_id: broker?.id || null,
      dispatcher_name: loadData.dispatcher_name || 'Demo Dispatcher',
      status: 'new',
      origin_city: loadData.origin_city || '',
      origin_state: loadData.origin_state || '',
      destination_city: loadData.destination_city || '',
      destination_state: loadData.destination_state || '',
      pickup_window: loadData.pickup_window || '',
      delivery_window: loadData.delivery_window || '',
      equipment: loadData.equipment || 'dry_van',
      weight_lb: loadData.weight_lb ?? null,
      miles: loadData.miles ?? null,
      rate_usd: loadData.rate_usd ?? null,
      deadhead_mi: loadData.deadhead_mi ?? null,
      est_fuel_usd: loadData.est_fuel_usd ?? null,
      confidence: loadData.confidence ?? 0,
      confidence_scores: loadData.confidence_scores,
      source_spans: loadData.source_spans,
      needs_review: loadData.needs_review ?? true,
      draft_reply_en: loadData.draft_reply_en || null,
      source_text: loadData.source_text || null,
      source_type: loadData.source_type || 'paste',
      commodity: loadData.commodity || '',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };

    state.loads.unshift(newLoad);
    saveDemoState(state);
    notify();
    return newLoad;
  },

  async updateLoadStatus(loadId: string, status: LoadStatus, note?: string): Promise<void> {
    if (!isDemoEnabled()) return;
    const state = loadDemoState();
    const load = state.loads.find((l) => l.id === loadId);
    if (!load) return;

    load.status = status;
    load.updated_at = new Date().toISOString();
    state.events.push({
      id: `demo-event-${Date.now()}`,
      load_id: loadId,
      kind: 'status',
      text: note || `Status updated: ${status.toUpperCase()}`,
      actor: load.dispatcher_name || 'Dispatcher',
      created_at: new Date().toISOString(),
    });
    saveDemoState(state);
    notify();
  },

  async updateDraft(loadId: string, draftText: string): Promise<void> {
    if (!isDemoEnabled()) return;
    const state = loadDemoState();
    const load = state.loads.find((l) => l.id === loadId);
    if (!load) return;
    load.draft_reply_en = draftText;
    load.updated_at = new Date().toISOString();
    saveDemoState(state);
    notify();
  },

  async approveAndSendDraft(loadId: string, draftText: string): Promise<void> {
    if (!isDemoEnabled()) return;
    const state = loadDemoState();
    const load = state.loads.find((l) => l.id === loadId);
    if (!load) return;
    load.status = 'negotiating';
    load.draft_reply_en = draftText;
    load.updated_at = new Date().toISOString();
    saveDemoState(state);
    notify();
  },

  async recordDriverEvent(
    loadId: string,
    eventText: string,
    driverName: string,
    documentUrl?: string,
  ): Promise<void> {
    if (!isDemoEnabled()) return;
    const state = loadDemoState();
    const load = state.loads.find((l) => l.id === loadId);
    if (!load) return;
    load.last_driver_event = eventText;
    load.last_driver_event_time = 'Just now';
    if (documentUrl) {
      if (eventText.includes('BOL')) load.bol_document_url = documentUrl;
      if (eventText.includes('POD')) load.pod_document_url = documentUrl;
    }
    state.events.push({
      id: `demo-event-${Date.now()}`,
      load_id: loadId,
      kind: 'driver',
      text: `${driverName}: ${eventText}`,
      actor: driverName,
      created_at: new Date().toISOString(),
    });
    saveDemoState(state);
    notify();
  },

  async assignDriver(loadId: string, driverId: string): Promise<void> {
    if (!isDemoEnabled()) return;
    const state = loadDemoState();
    const load = state.loads.find((l) => l.id === loadId);
    const driver = state.drivers.find((d) => d.id === driverId);
    if (!load || !driver) return;
    load.carrier_client_id = driver.carrier_client_id;
    load.status = 'assigned';
    load.updated_at = new Date().toISOString();
    saveDemoState(state);
    notify();
  },
};
