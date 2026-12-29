-- ============================================================================
-- YOJANASETU — Rollback for Migration 002
-- Restores original rule_date_estimates_confidence_check constraint.
-- Will fail if any row currently stores confidence = 'NONE'.
-- ============================================================================

BEGIN;

ALTER TABLE public.rule_date_estimates
    DROP CONSTRAINT IF EXISTS rule_date_estimates_confidence_check;

ALTER TABLE public.rule_date_estimates
    ADD CONSTRAINT rule_date_estimates_confidence_check
    CHECK (
        confidence IS NULL
        OR confidence IN ('VERY_LOW', 'LOW', 'MEDIUM', 'HIGH')
    );

COMMIT;
