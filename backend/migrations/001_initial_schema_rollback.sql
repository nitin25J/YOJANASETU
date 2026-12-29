-- ============================================================================
-- YOJANASETU — Rollback for Migration 001 (DESTRUCTIVE)
-- Drops the 7 MVP tables, audit view, trigger function, and test_fixtures schema.
-- Do NOT execute in production without an approved backup and explicit sign-off.
-- ============================================================================

BEGIN;

DROP VIEW IF EXISTS public.v_scheme_audit_summary;

DROP TABLE IF EXISTS test_fixtures.synthetic_rule_engine_tests;
DROP TABLE IF EXISTS test_fixtures.synthetic_personas;

DROP TABLE IF EXISTS public.rule_date_estimates;
DROP TABLE IF EXISTS public.scheme_date_evidence;
DROP TABLE IF EXISTS public.scheme_evidence;
DROP TABLE IF EXISTS public.schemes;
DROP TABLE IF EXISTS public.import_batches;

DROP FUNCTION IF EXISTS public.set_updated_at();

DROP SCHEMA IF EXISTS test_fixtures;

COMMIT;
