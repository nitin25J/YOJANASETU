-- ============================================================================
-- YOJANASETU — Migration 003: Preserve Raw Malformed Estimated Dates (Option A)
-- Reason:
--   Live dry-run caught CEN-0042-R01 (Paramparagat Krishi Vikas Yojana) with
--   estimated_effective_from = '2015-16-01' (impossible calendar date; month 16).
--   Source scheme_date_evidence.json identifies '2015-16' as a FINANCIAL_YEAR.
--   Zero-fabrication policy: store NULL in estimated_effective_from (DATE),
--   preserve the exact raw string in estimated_effective_from_raw (TEXT), and
--   record the explanation in date_parse_warning (TEXT).
-- ============================================================================

BEGIN;

ALTER TABLE public.rule_date_estimates
    ADD COLUMN IF NOT EXISTS estimated_effective_from_raw TEXT,
    ADD COLUMN IF NOT EXISTS date_parse_warning           TEXT;

COMMIT;
