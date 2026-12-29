-- ============================================================================
-- YOJANASETU — Rollback for Migration 004: Drop ONLY the three V5 tables.
-- Leaves all V4.1 tables and data completely untouched.
-- Do NOT execute without explicit project owner approval.
-- ============================================================================

BEGIN;

DROP TABLE IF EXISTS public.scheme_documents_v5;
DROP TABLE IF EXISTS public.scheme_eligibility_v5;
DROP TABLE IF EXISTS public.scheme_master_v5;

COMMIT;
