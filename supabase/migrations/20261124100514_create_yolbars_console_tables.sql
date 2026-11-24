/*
# Yo'lbars v2 — dispatch console tables

1. New Tables
- `organization` — BPO company (tenant). Columns: id, name, created_at.
- `carrier_client` — US carrier (MC) served by the BPO. Columns: id, organization_id, mc_number, name, created_at.
- `driver` — driver linked via Telegram. Columns: id, organization_id, carrier_client_id, name, language (uz|ru), telegram_id, created_at.
- `broker` — US broker. Columns: id, organization_id, name, mc_number, risk_flag (green|yellow|red), risk_note, created_at.
- `load` — a freight load. Columns: id, organization_id, carrier_client_id, broker_id, dispatcher_name, status (new|negotiating|assigned|in_transit|delivered|problem), origin_city, origin_state, destination_city, destination_state, pickup_window, delivery_window, equipment, weight_lb, miles, rate_usd, deadhead_mi, est_fuel_usd, confidence (numeric), needs_review, draft_reply_en, source_text, created_at, updated_at.
- `load_event` — status timeline / audit trail. Columns: id, load_id, kind (status|flag|note), text, created_at.

2. Security
- RLS enabled on all tables. Single-tenant MVP (no sign-in yet): policies scoped TO anon, authenticated with USING (true) — intentionally shared, demo workspace.
- Grants: SELECT/INSERT/UPDATE/DELETE on all tables to anon + authenticated; service_role also granted (future edge functions / bot).

3. Notes
- No destructive operations. Idempotent CREATE TABLE IF NOT EXISTS.
- Seed data comes in a separate migration so the schema migration stays rebuild-safe.
*/

CREATE TABLE IF NOT EXISTS organization (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS carrier_client (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES organization(id) ON DELETE CASCADE,
  mc_number text NOT NULL,
  name text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS driver (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES organization(id) ON DELETE CASCADE,
  carrier_client_id uuid REFERENCES carrier_client(id) ON DELETE SET NULL,
  name text NOT NULL,
  language text NOT NULL DEFAULT 'ru',
  telegram_id text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS broker (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES organization(id) ON DELETE CASCADE,
  name text NOT NULL,
  mc_number text,
  risk_flag text NOT NULL DEFAULT 'green',
  risk_note text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS load (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES organization(id) ON DELETE CASCADE,
  carrier_client_id uuid REFERENCES carrier_client(id) ON DELETE SET NULL,
  broker_id uuid REFERENCES broker(id) ON DELETE SET NULL,
  dispatcher_name text NOT NULL DEFAULT '',
  status text NOT NULL DEFAULT 'new',
  origin_city text NOT NULL DEFAULT '',
  origin_state text NOT NULL DEFAULT '',
  destination_city text NOT NULL DEFAULT '',
  destination_state text NOT NULL DEFAULT '',
  pickup_window text NOT NULL DEFAULT '',
  delivery_window text NOT NULL DEFAULT '',
  equipment text NOT NULL DEFAULT 'dry_van',
  weight_lb integer,
  miles integer,
  rate_usd numeric,
  deadhead_mi integer,
  est_fuel_usd numeric,
  confidence numeric NOT NULL DEFAULT 0,
  needs_review boolean NOT NULL DEFAULT false,
  draft_reply_en text,
  source_text text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS load_event (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  load_id uuid NOT NULL REFERENCES load(id) ON DELETE CASCADE,
  kind text NOT NULL DEFAULT 'note',
  text text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE organization ENABLE ROW LEVEL SECURITY;
ALTER TABLE carrier_client ENABLE ROW LEVEL SECURITY;
ALTER TABLE driver ENABLE ROW LEVEL SECURITY;
ALTER TABLE broker ENABLE ROW LEVEL SECURITY;
ALTER TABLE load ENABLE ROW LEVEL SECURITY;
ALTER TABLE load_event ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON organization TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON carrier_client TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON driver TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON broker TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON load TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON load_event TO anon, authenticated, service_role;

DROP POLICY IF EXISTS "public_select_organization" ON organization;
CREATE POLICY "public_select_organization" ON organization FOR SELECT TO anon, authenticated USING (true);
DROP POLICY IF EXISTS "public_insert_organization" ON organization;
CREATE POLICY "public_insert_organization" ON organization FOR INSERT TO anon, authenticated WITH CHECK (true);
DROP POLICY IF EXISTS "public_update_organization" ON organization;
CREATE POLICY "public_update_organization" ON organization FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS "public_delete_organization" ON organization;
CREATE POLICY "public_delete_organization" ON organization FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "public_select_carrier_client" ON carrier_client;
CREATE POLICY "public_select_carrier_client" ON carrier_client FOR SELECT TO anon, authenticated USING (true);
DROP POLICY IF EXISTS "public_insert_carrier_client" ON carrier_client;
CREATE POLICY "public_insert_carrier_client" ON carrier_client FOR INSERT TO anon, authenticated WITH CHECK (true);
DROP POLICY IF EXISTS "public_update_carrier_client" ON carrier_client;
CREATE POLICY "public_update_carrier_client" ON carrier_client FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS "public_delete_carrier_client" ON carrier_client;
CREATE POLICY "public_delete_carrier_client" ON carrier_client FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "public_select_driver" ON driver;
CREATE POLICY "public_select_driver" ON driver FOR SELECT TO anon, authenticated USING (true);
DROP POLICY IF EXISTS "public_insert_driver" ON driver;
CREATE POLICY "public_insert_driver" ON driver FOR INSERT TO anon, authenticated WITH CHECK (true);
DROP POLICY IF EXISTS "public_update_driver" ON driver;
CREATE POLICY "public_update_driver" ON driver FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS "public_delete_driver" ON driver;
CREATE POLICY "public_delete_driver" ON driver FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "public_select_broker" ON broker;
CREATE POLICY "public_select_broker" ON broker FOR SELECT TO anon, authenticated USING (true);
DROP POLICY IF EXISTS "public_insert_broker" ON broker;
CREATE POLICY "public_insert_broker" ON broker FOR INSERT TO anon, authenticated WITH CHECK (true);
DROP POLICY IF EXISTS "public_update_broker" ON broker;
CREATE POLICY "public_update_broker" ON broker FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS "public_delete_broker" ON broker;
CREATE POLICY "public_delete_broker" ON broker FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "public_select_load" ON load;
CREATE POLICY "public_select_load" ON load FOR SELECT TO anon, authenticated USING (true);
DROP POLICY IF EXISTS "public_insert_load" ON load;
CREATE POLICY "public_insert_load" ON load FOR INSERT TO anon, authenticated WITH CHECK (true);
DROP POLICY IF EXISTS "public_update_load" ON load;
CREATE POLICY "public_update_load" ON load FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS "public_delete_load" ON load;
CREATE POLICY "public_delete_load" ON load FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "public_select_load_event" ON load_event;
CREATE POLICY "public_select_load_event" ON load_event FOR SELECT TO anon, authenticated USING (true);
DROP POLICY IF EXISTS "public_insert_load_event" ON load_event;
CREATE POLICY "public_insert_load_event" ON load_event FOR INSERT TO anon, authenticated WITH CHECK (true);
DROP POLICY IF EXISTS "public_update_load_event" ON load_event;
CREATE POLICY "public_update_load_event" ON load_event FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS "public_delete_load_event" ON load_event;
CREATE POLICY "public_delete_load_event" ON load_event FOR DELETE TO anon, authenticated USING (true);