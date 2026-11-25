import type { Broker, CarrierClient, Driver, Load, LoadEvent } from '../lib/types';

export const DEMO_ORG = {
  id: 'demo-org-001',
  name: 'Demo Dispatch Team',
  created_at: '2026-11-24T00:00:00.000Z',
};

export const DEMO_CARRIERS: CarrierClient[] = [
  {
    id: 'demo-carrier-1',
    organization_id: 'demo-org-001',
    mc_number: 'MC-000101',
    dot_number: '0001010',
    name: 'Demo Carrier Alpha LLC',
    contact_phone: '+1 (555) 010-0101',
    contact_email: 'dispatch@demo-carrier.example',
    active_units: 10,
  },
];

export const DEMO_BROKERS: Broker[] = [
  {
    id: 'demo-broker-1',
    organization_id: 'demo-org-001',
    name: 'Demo Freight Brokerage',
    mc_number: 'MC-000201',
    dot_number: '0002010',
    risk_flag: 'yellow',
    risk_note: 'DEMO FIXTURE: Not verified against live FMCSA.',
    safety_rating: 'Unknown',
    bond_amount: 0,
    bond_active: false,
  },
];

export const DEMO_DRIVERS: Driver[] = [
  {
    id: 'demo-driver-1',
    organization_id: 'demo-org-001',
    carrier_client_id: 'demo-carrier-1',
    name: 'Demo Driver 1',
    language: 'uz',
    telegram_id: '@demo_driver_1',
    phone: '+1 (555) 010-0199',
    current_location: 'Chicago, IL (Demo)',
    assigned_unit: 'Unit 01 (Dry Van)',
    status: 'available',
  },
];

export const DEMO_LOADS: Load[] = [
  {
    id: 'demo-load-1',
    organization_id: 'demo-org-001',
    carrier_client_id: 'demo-carrier-1',
    broker_id: 'demo-broker-1',
    dispatcher_name: 'Demo Dispatcher',
    status: 'new',
    origin_city: 'Chicago',
    origin_state: 'IL',
    destination_city: 'Dallas',
    destination_state: 'TX',
    pickup_window: 'Demo Window',
    delivery_window: 'Demo Window',
    equipment: 'dry_van',
    weight_lb: 38000,
    miles: 920,
    rate_usd: 2450,
    deadhead_mi: 40,
    est_fuel_usd: 560,
    confidence: 0.0,
    needs_review: true,
    draft_reply_en: 'DEMO DRAFT: Replace with real backend draft in Step 05.',
    source_text: 'DEMO FIXTURE ONLY',
    source_type: 'paste',
    commodity: 'Demo Freight',
    created_at: '2026-11-24T00:00:00.000Z',
    updated_at: '2026-11-24T00:00:00.000Z',
  },
];

export const DEMO_EVENTS: LoadEvent[] = [
  {
    id: 'demo-event-1',
    load_id: 'demo-load-1',
    kind: 'status',
    text: 'Demo fixture loaded (VITE_DEMO_MODE=true)',
    actor: 'Demo Seed',
    created_at: '2026-11-24T00:00:00.000Z',
  },
];

export interface DemoLoadHubItem {
  id: string;
  broker: string;
  origin: string;
  destination: string;
  distanceMiles: number;
  equipment: string;
  pickupDate: string;
  rateOffer: number;
}

export const DEMO_LOAD_HUB_ITEMS: DemoLoadHubItem[] = [
  {
    id: 'DEMO-101',
    broker: 'Demo Freight Brokerage',
    origin: 'Chicago, IL',
    destination: 'Dallas, TX',
    distanceMiles: 920,
    equipment: '53 Dry Van',
    pickupDate: 'Demo Date',
    rateOffer: 2450,
  },
  {
    id: 'DEMO-102',
    broker: 'Arrive Logistics (Demo)',
    origin: 'Atlanta, GA',
    destination: 'Miami, FL',
    distanceMiles: 660,
    equipment: '53 Reefer',
    pickupDate: 'Demo Date',
    rateOffer: 1950,
  },
];

export interface DemoMarketArea {
  id: string;
  name: string;
  state: string;
  lat: number;
  lng: number;
  rate: number;
  loadsPerDay: number;
  rank: string;
  truckType: string;
  lanes: { dest: string; rate: number; volume: string }[];
}

export const DEMO_MARKETS: DemoMarketArea[] = [
  {
    id: 'demo-eckley-co',
    name: 'Eckley, CO (Demo)',
    state: 'CO',
    lat: 40.113,
    lng: -102.4899,
    rate: 2.61,
    loadsPerDay: 11,
    rank: 'Demo fixture only',
    truckType: 'Vans, Standard (Demo)',
    lanes: [{ dest: 'Chicago, IL', rate: 2.13, volume: 'Demo' }],
  },
  {
    id: 'demo-dunmor-ky',
    name: 'Dunmor, KY (Demo)',
    state: 'KY',
    lat: 37.0789,
    lng: -87.0142,
    rate: 4.88,
    loadsPerDay: 0.7,
    rank: 'Demo fixture only',
    truckType: 'Vans, Standard (Demo)',
    lanes: [],
  },
];
