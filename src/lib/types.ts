export type LoadStatus =
  | 'new'
  | 'negotiating'
  | 'assigned'
  | 'in_transit'
  | 'delivered'
  | 'problem';

export type RiskFlag = 'green' | 'yellow' | 'red';

export interface Organization {
  id: string;
  name: string;
  created_at: string;
}

export interface CarrierClient {
  id: string;
  organization_id: string;
  mc_number: string;
  dot_number?: string;
  name: string;
  contact_phone?: string;
  contact_email?: string;
  active_units?: number;
}

export interface Driver {
  id: string;
  organization_id: string;
  carrier_client_id: string | null;
  name: string;
  language: 'uz' | 'ru';
  telegram_id: string | null;
  phone?: string;
  current_location?: string;
  assigned_unit?: string;
  status?: 'available' | 'on_load' | 'off_duty';
}

export interface Broker {
  id: string;
  organization_id: string;
  name: string;
  mc_number: string | null;
  dot_number?: string | null;
  email?: string;
  phone?: string;
  risk_flag: RiskFlag;
  risk_note: string | null;
  safety_rating?: 'Satisfactory' | 'Conditional' | 'Unsatisfactory' | 'None' | 'Unknown';
  bond_amount?: number;
  bond_active?: boolean;
  fraud_warning?: string | null;
}

export interface FieldConfidence {
  origin: number;
  destination: number;
  pickup: number;
  delivery: number;
  equipment: number;
  weight_lb: number;
  rate_usd: number;
  overall: number;
}

export interface SourceSpan {
  field: string;
  start: number;
  end: number;
  snippet: string;
}

export interface Load {
  id: string;
  organization_id: string;
  carrier_client_id: string | null;
  broker_id: string | null;
  dispatcher_name: string;
  status: LoadStatus;
  origin_city: string;
  origin_state: string;
  destination_city: string;
  destination_state: string;
  pickup_window: string;
  delivery_window: string;
  equipment: string;
  weight_lb: number | null;
  miles: number | null;
  rate_usd: number | null;
  deadhead_mi: number | null;
  est_fuel_usd: number | null;
  confidence: number;
  confidence_scores?: FieldConfidence;
  source_spans?: SourceSpan[];
  needs_review: boolean;
  draft_reply_en: string | null;
  broker_check_call_draft?: string | null;
  source_text: string | null;
  source_type?: 'paste' | 'ocr' | 'email' | 'voice';
  commodity?: string;
  bol_document_url?: string | null;
  pod_document_url?: string | null;
  last_driver_event?: string | null;
  last_driver_event_time?: string | null;
  created_at: string;
  updated_at: string;
}

export interface LoadEvent {
  id: string;
  load_id: string;
  kind: 'status' | 'flag' | 'note' | 'driver' | 'broker_email';
  text: string;
  actor?: string;
  created_at: string;
}

export interface LoadWithRefs extends Load {
  broker?: Broker;
  carrier?: CarrierClient;
  driver?: Driver;
  events?: LoadEvent[];
}

export const EQUIPMENT_TYPES = [
  'dry_van',
  'reefer',
  'flatbed',
  'step_deck',
  'power_only',
  'box_truck',
  'cargo_van',
  'other',
] as const;

export type EquipmentType = typeof EQUIPMENT_TYPES[number];

export interface ExtractedLoadResult {
  message_type?: string;
  origin_city: string;
  origin_state: string;
  destination_city: string;
  destination_state: string;
  pickup_window?: string;
  delivery_window?: string;
  equipment: EquipmentType;
  weight_lb: number | null;
  miles: number | null;
  rate_usd: number | null;
  commodity: string;
  broker_name: string;
  broker_mc: string;
  confidence: number;
  confidence_scores: FieldConfidence;
  source_spans: SourceSpan[];
  needs_review: boolean;
  draft_reply_en?: string;
  counter_reply_en?: string;
  accept_reply_en?: string;
}

