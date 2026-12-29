-- ============================================================================
-- YOJANASETU — Migration 002: Allow 'NONE' in rule_date_estimates.confidence
-- Reason:
--   Live dry-run against V4.1 caught that rule_date_estimates.json stores
--   confidence = 'NONE' (string) for all 207 NO_DATE_ESTIMATE rules rather than
--   JSON null. Preserve the original dataset value verbatim instead of altering it.
--
-- IMPORTANT:
--   - Do NOT execute without explicit project owner approval.
-- ============================================================================

BEGIN;

ALTER TABLE public.rule_date_estimates
    DROP CONSTRAINT IF EXISTS rule_date_estimates_confidence_check;

ALTER TABLE public.rule_date_estimates
    ADD CONSTRAINT rule_date_estimates_confidence_check
    CHECK (
        confidence IS NULL
        OR confidence IN ('NONE', 'VERY_LOW', 'LOW', 'MEDIUM', 'HIGH')
    );

COMMIT;
