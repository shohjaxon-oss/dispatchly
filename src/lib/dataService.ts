import type { Broker, CarrierClient, Driver, Load, LoadEvent, LoadStatus, LoadWithRefs } from './types';
import { verifyBrokerFMCSA } from './fmcsa';

const STORAGE_KEY = 'lgs_dispatch_state_v1';

// Seed Initial Data
const SEED_ORG = {
  id: 'org-001',
  name: 'Leaders Logistics BPO (Tashkent)',
  created_at: new Date().toISOString(),
};

const SEED_CARRIERS: CarrierClient[] = [
  {
    id: 'carrier-1',
    organization_id: 'org-001',
    mc_number: 'MC-1192834',
    dot_number: '3582190',
    name: 'Silk Road Freight LLC',
    contact_phone: '+1 (312) 555-0149',
    contact_email: 'dispatch@silkroadfreight.us',
    active_units: 18,
  },
  {
    id: 'carrier-2',
    organization_id: 'org-001',
    mc_number: 'MC-982143',
    dot_number: '2891024',
    name: 'ABC Transport USA',
    contact_phone: '+1 (773) 555-8821',
    contact_email: 'ops@abctransport.us',
    active_units: 12,
  },
  {
    id: 'carrier-3',
    organization_id: 'org-001',
    mc_number: 'MC-1405921',
    dot_number: '3819201',
    name: 'Oasis Hauling Corp',
    contact_phone: '+1 (469) 555-3920',
    contact_email: 'loads@oasishauling.com',
    active_units: 8,
  },
];

const SEED_BROKERS: Broker[] = [
  {
    id: 'broker-1',
    organization_id: 'org-001',
    name: 'TQL',
    mc_number: 'MC-248762',
    dot_number: '2227181',
    risk_flag: 'green',
    risk_note: 'Active authority 25+ yrs, $75,000 BMC-84 bond active, Satisfactory rating',
    safety_rating: 'Satisfactory',
    bond_amount: 75000,
    bond_active: true,
  },
  {
    id: 'broker-2',
    organization_id: 'org-001',
    name: 'C.H. Robinson',
    mc_number: 'MC-107012',
    dot_number: '2224141',
    risk_flag: 'green',
    risk_note: 'Tier-1 Enterprise Broker, excellent credit rating, fast pay on ratecon',
    safety_rating: 'Satisfactory',
    bond_amount: 75000,
    bond_active: true,
  },
  {
    id: 'broker-3',
    organization_id: 'org-001',
    name: 'Echo Global Logistics',
    mc_number: 'MC-510006',
    dot_number: '2230190',
    risk_flag: 'green',
    risk_note: 'Verified freight broker, direct shipper accounts, quick pay approved',
    safety_rating: 'Satisfactory',
    bond_amount: 75000,
    bond_active: true,
  },
  {
    id: 'broker-4',
    organization_id: 'org-001',
    name: 'Coyote Logistics',
    mc_number: 'MC-561391',
    dot_number: '2235914',
    risk_flag: 'green',
    risk_note: 'Enterprise brokerage, clear detention policies, automated tracking',
    safety_rating: 'Satisfactory',
    bond_amount: 75000,
    bond_active: true,
  },
  {
    id: 'broker-5',
    organization_id: 'org-001',
    name: 'Apex Freight Alliance',
    mc_number: 'MC-1492041',
    dot_number: '3920192',
    risk_flag: 'yellow',
    risk_note: 'MC active less than 1 year. Proceed with caution and verify email domain.',
    safety_rating: 'Conditional',
    bond_amount: 75000,
    bond_active: true,
    fraud_warning: 'Newer authority (< 12 months)',
  },
  {
    id: 'broker-6',
    organization_id: 'org-001',
    name: 'FastTrans LLC',
    mc_number: 'MC-1602931',
    dot_number: '4192039',
    risk_flag: 'red',
    risk_note: 'HIGH RISK: Operating authority suspended. Free Gmail domain on load post. Double-brokering complaints.',
    safety_rating: 'Unsatisfactory',
    bond_amount: 0,
    bond_active: false,
    fraud_warning: 'Double-brokering alerts on Carrier411. Do NOT book!',
  },
];

const SEED_DRIVERS: Driver[] = [
  {
    id: 'driver-1',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-1',
    name: 'Aziz Karimov',
    language: 'uz',
    telegram_id: '@aziz_driver_14',
    phone: '+1 (312) 555-1029',
    current_location: 'Joliet, IL',
    assigned_unit: 'Unit 14 (Dry van 53\')',
    status: 'available',
  },
  {
    id: 'driver-2',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-1',
    name: 'Rustam Nazarov',
    language: 'ru',
    telegram_id: '@rustam_trucker',
    phone: '+1 (404) 555-9182',
    current_location: 'Atlanta, GA',
    assigned_unit: 'Unit 28 (Reefer 53\')',
    status: 'available',
  },
  {
    id: 'driver-3',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-2',
    name: 'Javohir Alimov',
    language: 'uz',
    telegram_id: '@javohir_trans',
    phone: '+1 (214) 555-4011',
    current_location: 'Dallas, TX',
    assigned_unit: 'Unit 09 (Flatbed)',
    status: 'on_load',
  },
  {
    id: 'driver-4',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-3',
    name: 'Dmitriy Sidorov',
    language: 'ru',
    telegram_id: '@dmitriy_dispatch',
    phone: '+1 (213) 555-7733',
    current_location: 'Los Angeles, CA',
    assigned_unit: 'Unit 33 (Dry van 53\')',
    status: 'available',
  },
];

const SEED_LOADS: Load[] = [
  {
    id: 'load-1',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-1',
    broker_id: 'broker-1',
    dispatcher_name: 'Sardor',
    status: 'new',
    origin_city: 'Chicago',
    origin_state: 'IL',
    destination_city: 'Dallas',
    destination_state: 'TX',
    pickup_window: 'Tomorrow 08:00 AM CST',
    delivery_window: 'Nov 26 02:00 PM CST',
    equipment: 'dry_van',
    weight_lb: 38000,
    miles: 920,
    rate_usd: 2450,
    deadhead_mi: 42,
    est_fuel_usd: 569,
    confidence: 0.94,
    needs_review: false,
    draft_reply_en: 'Hi Team,\n\nWe have Unit 14 empty in Joliet, IL ready for this run to Dallas, TX. Clean 53\' dry van with tracking. Can you do $2,650 all-in?\n\nMC# 1192834 (Silk Road Freight). Thanks,\nSardor - Dispatch',
    source_text: 'TQL POST: Chicago, IL to Dallas, TX. 53V 38k lbs. PU: tomorrow 0800 FCFS. Paying $2450. Call or reply.',
    source_type: 'email',
    commodity: 'Consumer packaged goods',
    created_at: new Date(Date.now() - 1000 * 60 * 18).toISOString(),
    updated_at: new Date(Date.now() - 1000 * 60 * 18).toISOString(),
  },
  {
    id: 'load-2',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-1',
    broker_id: 'broker-2',
    dispatcher_name: 'Malika',
    status: 'negotiating',
    origin_city: 'Atlanta',
    origin_state: 'GA',
    destination_city: 'Miami',
    destination_state: 'FL',
    pickup_window: 'Today 16:00 EST',
    delivery_window: 'Tomorrow 12:00 EST',
    equipment: 'reefer',
    weight_lb: 41200,
    miles: 660,
    rate_usd: 1950,
    deadhead_mi: 28,
    est_fuel_usd: 407,
    confidence: 0.91,
    needs_review: false,
    draft_reply_en: 'Hello C.H. Robinson team,\n\nUnit 28 Reefer is ready in Atlanta. Continuous temperature monitoring available. Counter offer sent at $2,100 all-in.\n\nMC# 1192834.',
    source_text: 'CH ROBINSON: Atlanta, GA to Miami, FL. Reefer required (34F continuous). 41.2k lbs produce. $1950 flat. Appt PU.',
    source_type: 'paste',
    commodity: 'Fresh produce (34F)',
    created_at: new Date(Date.now() - 1000 * 60 * 45).toISOString(),
    updated_at: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
  },
  {
    id: 'load-3',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-3',
    broker_id: 'broker-3',
    dispatcher_name: 'Sherzod',
    status: 'in_transit',
    origin_city: 'Los Angeles',
    origin_state: 'CA',
    destination_city: 'Phoenix',
    destination_state: 'AZ',
    pickup_window: 'Yesterday 14:00 PST',
    delivery_window: 'Today 18:00 MST',
    equipment: 'dry_van',
    weight_lb: 32000,
    miles: 372,
    rate_usd: 1200,
    deadhead_mi: 15,
    est_fuel_usd: 229,
    confidence: 0.96,
    needs_review: false,
    draft_reply_en: 'Confirmed with broker. Driver is in transit on I-10 East.',
    source_text: 'Echo Global: Los Angeles, CA -> Phoenix, AZ. 53V 32k lbs. $1200 rate con issued.',
    source_type: 'email',
    commodity: 'Retail merchandise',
    last_driver_event: 'Yo\'ldaman (I-10 East, 120 miles to delivery)',
    last_driver_event_time: '24 min ago',
    created_at: new Date(Date.now() - 1000 * 60 * 60 * 14).toISOString(),
    updated_at: new Date(Date.now() - 1000 * 60 * 24).toISOString(),
  },
  {
    id: 'load-4',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-2',
    broker_id: 'broker-4',
    dispatcher_name: 'Sardor',
    status: 'assigned',
    origin_city: 'Philadelphia',
    origin_state: 'PA',
    destination_city: 'Columbus',
    destination_state: 'OH',
    pickup_window: 'Nov 25 10:00 EST',
    delivery_window: 'Nov 26 09:00 EST',
    equipment: 'flatbed',
    weight_lb: 44000,
    miles: 475,
    rate_usd: 1550,
    deadhead_mi: 35,
    est_fuel_usd: 302,
    confidence: 0.88,
    needs_review: false,
    draft_reply_en: 'Rate con signed. Driver Javohir dispatched for pickup.',
    source_text: 'Coyote: Philly PA to Columbus OH. 48ft Flatbed steel coils. $1550. Tarps required.',
    source_type: 'paste',
    commodity: 'Steel Coils (Tarps required)',
    created_at: new Date(Date.now() - 1000 * 60 * 85).toISOString(),
    updated_at: new Date(Date.now() - 1000 * 60 * 50).toISOString(),
  },
  {
    id: 'load-5',
    organization_id: 'org-001',
    carrier_client_id: 'carrier-1',
    broker_id: 'broker-6',
    dispatcher_name: 'Malika',
    status: 'problem',
    origin_city: 'Charlotte',
    origin_state: 'NC',
    destination_city: 'Newark',
    destination_state: 'NJ',
    pickup_window: 'Today 19:00 EST',
    delivery_window: 'Tomorrow 10:00 EST',
    equipment: 'dry_van',
    weight_lb: 43500,
    miles: 590,
    rate_usd: 2100,
    deadhead_mi: 60,
    est_fuel_usd: 385,
    confidence: 0.72,
    needs_review: true,
    draft_reply_en: 'DO NOT DISPATCH. Broker FastTrans LLC has suspended authority and active Carrier411 double-brokering alerts.',
    source_text: 'FastTrans email: Charlotte NC to Newark NJ high paying load $2100! Email fastloads777@gmail.com immediately!',
    source_type: 'email',
    commodity: 'General Goods',
    created_at: new Date(Date.now() - 1000 * 60 * 110).toISOString(),
    updated_at: new Date(Date.now() - 1000 * 60 * 10).toISOString(),
  },
];

const SEED_EVENTS: LoadEvent[] = [
  {
    id: 'event-1',
    load_id: 'load-1',
    kind: 'status',
    text: 'Yuk tizimga tushdi (TQL email orqali)',
    actor: 'AI Ingest',
    created_at: new Date(Date.now() - 1000 * 60 * 18).toISOString(),
  },
  {
    id: 'event-2',
    load_id: 'load-2',
    kind: 'status',
    text: 'Dispetcher Malika brokerga qarshi taklif qoralamasini yubordi ($2,100)',
    actor: 'Malika',
    created_at: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
  },
  {
    id: 'event-3',
    load_id: 'load-3',
    kind: 'driver',
    text: 'Haydovchi Dmitriy Sidorov status: "Yo\'ldaman" (I-10 East)',
    actor: 'Dmitriy Sidorov (Telegram)',
    created_at: new Date(Date.now() - 1000 * 60 * 24).toISOString(),
  },
  {
    id: 'event-4',
    load_id: 'load-5',
    kind: 'flag',
    text: 'XAVF BAYROG\'I: FastTrans LLC MC-1602931 FMCSA tekshiruvida o\'tmadi (Bond bekor qilingan, soxta email)',
    actor: 'FMCSA Safety Guard',
    created_at: new Date(Date.now() - 1000 * 60 * 105).toISOString(),
  },
];

interface LocalState {
  loads: Load[];
  brokers: Broker[];
  carriers: CarrierClient[];
  drivers: Driver[];
  events: LoadEvent[];
}

function loadLocalState(): LocalState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed.loads && parsed.loads.length > 0) {
        return parsed;
      }
    }
  } catch (e) {
    console.debug('Failed to load local storage state:', e);
  }

  const initial: LocalState = {
    loads: SEED_LOADS,
    brokers: SEED_BROKERS,
    carriers: SEED_CARRIERS,
    drivers: SEED_DRIVERS,
    events: SEED_EVENTS,
  };
  saveLocalState(initial);
  return initial;
}

function saveLocalState(state: LocalState) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch (e) {
    console.debug('Failed to save local storage state:', e);
  }
}

// Event bus listeners for reactive updates
type Listener = () => void;
const listeners = new Set<Listener>();

function notify() {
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
    const state = loadLocalState();
    return state.carriers;
  },

  async getBrokers(): Promise<Broker[]> {
    const state = loadLocalState();
    return state.brokers;
  },

  async getDrivers(): Promise<Driver[]> {
    const state = loadLocalState();
    return state.drivers;
  },

  async getLoads(carrierId?: string): Promise<LoadWithRefs[]> {
    const state = loadLocalState();
    let loads = state.loads;
    if (carrierId) {
      loads = loads.filter((l) => l.carrier_client_id === carrierId);
    }
    return loads.map((l) => ({
      ...l,
      broker: state.brokers.find((b) => b.id === l.broker_id),
      carrier: state.carriers.find((c) => c.id === l.carrier_client_id),
      driver: state.drivers.find((d) => d.carrier_client_id === l.carrier_client_id),
      events: state.events.filter((e) => e.load_id === l.id),
    }));
  },

  async createLoad(loadData: Partial<Load> & { broker_name?: string; broker_mc?: string }): Promise<Load> {
    const state = loadLocalState();

    let broker = state.brokers.find(
      (b) => (loadData.broker_name && b.name.toLowerCase() === loadData.broker_name.toLowerCase()) ||
             (loadData.broker_mc && b.mc_number === loadData.broker_mc),
    );

    if (!broker && loadData.broker_name) {
      const fmcsa = verifyBrokerFMCSA(loadData.broker_name, loadData.broker_mc);
      broker = {
        id: `broker-${Date.now()}`,
        organization_id: SEED_ORG.id,
        name: loadData.broker_name,
        mc_number: fmcsa.mcNumber,
        dot_number: fmcsa.dotNumber,
        risk_flag: fmcsa.riskFlag,
        risk_note: fmcsa.riskReasons.join('; '),
        safety_rating: fmcsa.safetyRating,
        bond_amount: fmcsa.bondAmount,
        bond_active: fmcsa.bondStatus === 'ACTIVE',
        fraud_warning: fmcsa.fraudSignals.join('; '),
      };
      state.brokers.push(broker);
    }

    const newLoad: Load = {
      id: `load-${Date.now()}`,
      organization_id: SEED_ORG.id,
      carrier_client_id: loadData.carrier_client_id || state.carriers[0]?.id || null,
      broker_id: broker?.id || null,
      dispatcher_name: loadData.dispatcher_name || 'Sardor',
      status: 'new',
      origin_city: loadData.origin_city || '',
      origin_state: loadData.origin_state || '',
      destination_city: loadData.destination_city || '',
      destination_state: loadData.destination_state || '',
      pickup_window: loadData.pickup_window || '',
      delivery_window: loadData.delivery_window || '',
      equipment: loadData.equipment || 'dry_van',
      weight_lb: loadData.weight_lb || null,
      miles: loadData.miles || null,
      rate_usd: loadData.rate_usd || null,
      deadhead_mi: loadData.deadhead_mi || 35,
      est_fuel_usd: loadData.est_fuel_usd || null,
      confidence: loadData.confidence ?? 0.9,
      confidence_scores: loadData.confidence_scores,
      source_spans: loadData.source_spans,
      needs_review: loadData.needs_review ?? false,
      draft_reply_en: loadData.draft_reply_en || null,
      source_text: loadData.source_text || null,
      source_type: loadData.source_type || 'paste',
      commodity: loadData.commodity || 'General Freight',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };

    state.loads.unshift(newLoad);

    state.events.push({
      id: `event-${Date.now()}`,
      load_id: newLoad.id,
      kind: 'status',
      text: `Yangi yuk kiritildi: ${newLoad.origin_city}, ${newLoad.origin_state} → ${newLoad.destination_city}, ${newLoad.destination_state} ($${newLoad.rate_usd})`,
      actor: newLoad.dispatcher_name,
      created_at: new Date().toISOString(),
    });

    saveLocalState(state);
    notify();
    return newLoad;
  },

  async updateLoadStatus(loadId: string, status: LoadStatus, note?: string): Promise<void> {
    const state = loadLocalState();
    const load = state.loads.find((l) => l.id === loadId);
    if (!load) return;

    load.status = status;
    load.updated_at = new Date().toISOString();

    state.events.push({
      id: `event-${Date.now()}`,
      load_id: loadId,
      kind: 'status',
      text: note || `Yuk holati o'zgardi: ${status.toUpperCase()}`,
      actor: load.dispatcher_name || 'Dispetcher',
      created_at: new Date().toISOString(),
    });

    saveLocalState(state);
    notify();
  },

  async updateDraft(loadId: string, draftText: string): Promise<void> {
    const state = loadLocalState();
    const load = state.loads.find((l) => l.id === loadId);
    if (!load) return;

    load.draft_reply_en = draftText;
    load.updated_at = new Date().toISOString();

    saveLocalState(state);
    notify();
  },

  async approveAndSendDraft(loadId: string, draftText: string): Promise<void> {
    const state = loadLocalState();
    const load = state.loads.find((l) => l.id === loadId);
    if (!load) return;

    load.status = 'negotiating';
    load.draft_reply_en = draftText;
    load.updated_at = new Date().toISOString();

    state.events.push({
      id: `event-${Date.now()}`,
      load_id: loadId,
      kind: 'broker_email',
      text: `Brokerga email jo'natildi:\n"${draftText.slice(0, 100)}..."`,
      actor: load.dispatcher_name || 'Dispetcher',
      created_at: new Date().toISOString(),
    });

    saveLocalState(state);
    notify();
  },

  async recordDriverEvent(
    loadId: string,
    eventText: string,
    driverName: string,
    documentUrl?: string,
  ): Promise<void> {
    const state = loadLocalState();
    const load = state.loads.find((l) => l.id === loadId);
    if (!load) return;

    load.last_driver_event = eventText;
    load.last_driver_event_time = 'Hozir';
    if (documentUrl) {
      if (eventText.includes('BOL')) load.bol_document_url = documentUrl;
      if (eventText.includes('POD')) load.pod_document_url = documentUrl;
    }

    if (eventText.toLowerCase().includes('yuklab oldim') || eventText.toLowerCase().includes('загрузился')) {
      load.status = 'in_transit';
    } else if (eventText.toLowerCase().includes('tushirildi') || eventText.toLowerCase().includes('выгрузился')) {
      load.status = 'delivered';
    } else if (eventText.toLowerCase().includes('muammo') || eventText.toLowerCase().includes('проблема')) {
      load.status = 'problem';
    }

    // Auto-generate broker update email
    load.broker_check_call_draft = `Update for load ${load.origin_city}, ${load.origin_state} to ${load.destination_city}, ${load.destination_state}:\nDriver has reported: ${eventText}. All tracking verified on schedule.\n\nMC# ${state.carriers[0]?.mc_number}`;

    state.events.push({
      id: `event-${Date.now()}`,
      load_id: loadId,
      kind: 'driver',
      text: `Haydovchi (${driverName}): ${eventText}`,
      actor: driverName,
      created_at: new Date().toISOString(),
    });

    saveLocalState(state);
    notify();
  },

  async assignDriver(loadId: string, driverId: string): Promise<void> {
    const state = loadLocalState();
    const load = state.loads.find((l) => l.id === loadId);
    const driver = state.drivers.find((d) => d.id === driverId);
    if (!load || !driver) return;

    load.carrier_client_id = driver.carrier_client_id;
    load.status = 'assigned';
    load.updated_at = new Date().toISOString();

    state.events.push({
      id: `event-${Date.now()}`,
      load_id: loadId,
      kind: 'status',
      text: `Haydovchi biriktirildi: ${driver.name} (${driver.assigned_unit || 'Unit'})`,
      actor: load.dispatcher_name || 'Dispetcher',
      created_at: new Date().toISOString(),
    });

    saveLocalState(state);
    notify();
  },
};
