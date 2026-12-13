-- Run once as the project owner after Alembic 001 on a fresh hosted database.
BEGIN;
ALTER TABLE public.alembic_version ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.alembic_version FROM PUBLIC, anon, authenticated;
CREATE ROLE fg_runtime NOLOGIN NOINHERIT;
REVOKE ALL ON SCHEMA fraudguard FROM PUBLIC, anon, authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA fraudguard FROM PUBLIC, anon, authenticated;
GRANT USAGE ON SCHEMA fraudguard TO fg_runtime;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA fraudguard TO fg_runtime;
GRANT DELETE ON fraudguard.guest_sessions TO fg_runtime;
COMMIT;
