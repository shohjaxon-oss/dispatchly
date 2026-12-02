-- YOLBARS database initialisation
-- Creates application DB roles with least-privilege access.
-- Run once by postgres superuser (handled by docker-entrypoint-initdb.d).

-- Roles (idempotent)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'yolbars_owner') THEN
        CREATE ROLE yolbars_owner LOGIN PASSWORD 'owner_password_change_in_prod';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'yolbars_app') THEN
        CREATE ROLE yolbars_app LOGIN PASSWORD 'yolbars_pass';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'yolbars_readonly') THEN
        CREATE ROLE yolbars_readonly LOGIN PASSWORD 'readonly_password_change_in_prod';
    END IF;
END
$$;

-- Grant schema ownership to yolbars_owner
GRANT ALL PRIVILEGES ON DATABASE yolbars TO yolbars_owner;
GRANT ALL PRIVILEGES ON SCHEMA public TO yolbars_owner;

-- App role: DML only (no DDL)
GRANT CONNECT ON DATABASE yolbars TO yolbars_app;
GRANT USAGE ON SCHEMA public TO yolbars_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO yolbars_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE ON SEQUENCES TO yolbars_app;
ALTER DEFAULT PRIVILEGES FOR ROLE yolbars_owner IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO yolbars_app;
ALTER DEFAULT PRIVILEGES FOR ROLE yolbars_owner IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO yolbars_app;

-- Readonly role: SELECT only
GRANT CONNECT ON DATABASE yolbars TO yolbars_readonly;
GRANT USAGE ON SCHEMA public TO yolbars_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO yolbars_readonly;

-- Enable pgcrypto for gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS pgcrypto;
