/**
 * Domain types matching backend OpenAPI schemas exactly.
 */

export type LoadStatus =
  | 'new'
  | 'negotiating'
  | 'booked'
  | 'picked_up'
  | 'in_transit'
  | 'delivered'
  | 'invoiced'
  | 'paid'
  | 'problem'
  | 'cancelled';

export interface UserOut {
  id: string;
  email: string;
  full_name: string;
  role: string;
  organization_id: string;
  organization_name: string;
  mfa_enabled: boolean;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface Carrier {
  id: string;
  organization_id: string;
  legal_name: string;
  mc_number: string | null;
  dot_number: string | null;
  contact_email: string | null;
  contact_phone: string | null;
  payment_terms: string;
  factoring_company: string | null;
  status: string;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface Driver {
  id: string;
  organization_id: string;
  carrier_id: string;
  full_name: string;
  phone: string | null;
  language: string;
  license_number: string | null;
  license_expires_at: string | null;
  telegram_chat_id: string | null;
  telegram_link_state: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface EquipmentUnit {
  id: string;
  organization_id: string;
  carrier_id: string;
  unit_type: 'tractor' | 'trailer';
  unit_number: string;
  equipment_type: string;
  max_weight_lbs: number | null;
  length_ft: number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BrokerContact {
  id: string;
  organization_id: string;
  broker_id: string;
  full_name: string;
  email: string | null;
  phone: string | null;
  role: string;
  created_at: string;
}

export interface Broker {
  id: string;
  organization_id: string;
  name: string;
  mc_number: string | null;
  dot_number: string | null;
  primary_email: string | null;
  primary_phone: string | null;
  credit_score: number | null;
  verification_status: string;
  dnu_reason: string | null;
  notes: string | null;
  contacts: BrokerContact[];
  version: number;
  created_at: string;
  updated_at: string;
}

export interface LoadStop {
  id: string;
  organization_id: string;
  load_id: string;
  stop_sequence: number;
  stop_type: 'pickup' | 'delivery';
  address_raw: string;
  city: string;
  state: string;
  postal_code: string | null;
  country: string;
  window_start: string;
  window_end: string;
  appointment_ref: string | null;
  created_at: string;
}

export interface LoadRateItem {
  id: string;
  organization_id: string;
  load_id: string;
  item_type: 'linehaul' | 'fuel_surcharge' | 'detention' | 'lumper' | 'tonu' | 'other';
  amount: number;
  currency: string;
  notes: string | null;
  created_at: string;
}

export interface LoadAssignment {
  id: string;
  load_id: string;
  driver_id: string;
  tractor_id: string | null;
  trailer_id: string | null;
  assigned_at: string;
  is_active: boolean;
}

export interface LoadEvent {
  id: string;
  load_id: string;
  event_type: string;
  actor_id: string | null;
  actor_email: string | null;
  text: string;
  payload: Record<string, unknown>;
  occurred_at: string;
}

export interface Load {
  id: string;
  organization_id: string;
  carrier_id: string | null;
  broker_id: string | null;
  status: LoadStatus;
  previous_status: string | null;
  reference_numbers: string[];
  equipment_type: string;
  weight_lbs: number | null;
  piece_count: number | null;
  commodity: string | null;
  temperature_f: number | null;
  target_rate: number | null;
  target_rpm: number | null;
  currency: string;
  notes: string | null;
  created_at: string;
  updated_at: string;
  version: number;

  stops: LoadStop[];
  rate_items: LoadRateItem[];
  assignments: LoadAssignment[];
  events: LoadEvent[];
}

export interface DashboardSummary {
  total_loads: number;
  loads_by_status: Record<string, number>;
  unassigned_booked_loads: number;
  total_carriers: number;
  active_drivers: number;
  active_equipment: number;
}

export interface ProblemDetail {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance?: string;
  extensions?: Record<string, unknown>;
}
