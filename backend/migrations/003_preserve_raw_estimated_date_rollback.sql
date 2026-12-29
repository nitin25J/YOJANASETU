-- ============================================================================
-- YOJANASETU — Rollback for Migration 003 (DESTRUCTIVE)
-- Drops estimated_effective_from_raw and date_parse_warning from
-- public.rule_date_estimates. Any preserved raw malformed strings will be lost.
-- ============================================================================

BEGIN;

ALTER TABLE public.rule_date_estimates
    DROP COLUMN IF EXISTS date_parse_warning,
    DROP COLUMN IF EXISTS estimated_effective_from_raw;

COMMIT;
