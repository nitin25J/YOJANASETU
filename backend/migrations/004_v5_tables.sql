-- ============================================================================
-- YOJANASETU — Migration 004: V5 Primary Scheme Tables (Additive, Non-Destructive)
-- Source Workbooks:
--   - data/source_v5/scheme_master_benefits.xlsx
--   - data/source_v5/scheme_eligibility.xlsx
--   - data/source_v5/scheme_documents.xlsx
--
-- IMPORTANT:
--   - Does NOT modify, drop, or truncate any existing V4.1 table or record.
--   - Do NOT apply without explicit project owner approval.
--   - Uses canonical master scheme_id as the shared relationship key.
--   - `master_scheme_id` is nullable on eligibility/documents so unmatched
--     source rows are preserved transparently instead of silently dropped.
--   - Keeps eligibility_evaluation_allowed = false (fail-closed) until
--     source contamination / rule-level verification is resolved.
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. public.scheme_master_v5
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.scheme_master_v5 (
    scheme_id                      TEXT PRIMARY KEY,
    scheme_name                    TEXT NOT NULL,
    level                          TEXT NOT NULL CHECK (level IN ('CENTRAL', 'STATE')),
    applicable_states              JSONB NOT NULL CHECK (jsonb_typeof(applicable_states) = 'array'),
    category                       TEXT NOT NULL,
    description                    TEXT NOT NULL,
    application_steps              JSONB NOT NULL CHECK (jsonb_typeof(application_steps) = 'array'),
    official_sources               JSONB NOT NULL CHECK (jsonb_typeof(official_sources) = 'object'),
    verified                       BOOLEAN NOT NULL,
    scheme_status                  TEXT NOT NULL CHECK (scheme_status IN ('ACTIVE', 'INACTIVE', 'DISCONTINUED', 'TEMPORARILY_SUSPENDED', 'UNKNOWN')),
    scheme_status_raw              TEXT NOT NULL,
    last_verified_date             DATE,
    benefits                       JSONB NOT NULL CHECK (jsonb_typeof(benefits) = 'array'),

    -- Fail-closed safety flag (V5 master `verified` is NOT rule-level proof)
    eligibility_evaluation_allowed BOOLEAN NOT NULL DEFAULT false
                                       CHECK (eligibility_evaluation_allowed = false),

    -- Provenance
    source_file                    TEXT NOT NULL,
    source_sheet                   TEXT NOT NULL,
    source_sha256                  TEXT NOT NULL,
    created_at                     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scheme_master_v5_level
    ON public.scheme_master_v5 (level);
CREATE INDEX IF NOT EXISTS idx_scheme_master_v5_category
    ON public.scheme_master_v5 (category);
CREATE INDEX IF NOT EXISTS idx_scheme_master_v5_applicable_states
    ON public.scheme_master_v5 USING GIN (applicable_states);

DROP TRIGGER IF EXISTS trg_scheme_master_v5_updated_at ON public.scheme_master_v5;
CREATE TRIGGER trg_scheme_master_v5_updated_at
    BEFORE UPDATE ON public.scheme_master_v5
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- ----------------------------------------------------------------------------
-- 2. public.scheme_eligibility_v5
-- Preserves all original source columns in `raw_fields` + normalized criteria JSON.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.scheme_eligibility_v5 (
    id                              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_row_number               INTEGER NOT NULL UNIQUE,
    source_scheme_id                TEXT NOT NULL,
    master_scheme_id                TEXT REFERENCES public.scheme_master_v5(scheme_id) ON DELETE SET NULL,
    match_status                    TEXT NOT NULL
                                        CHECK (match_status IN ('MATCHED_EXACT', 'MATCHED_CROSSWALK', 'UNMATCHED_SOURCE_ONLY', 'DUPLICATE_VARIANT')),
    match_method                    TEXT NOT NULL,
    state                           TEXT,
    yojana_name                     TEXT NOT NULL,
    raw_fields                      JSONB NOT NULL CHECK (jsonb_typeof(raw_fields) = 'object'),
    criteria_json                   JSONB NOT NULL CHECK (jsonb_typeof(criteria_json) = 'array'),
    criteria_count                  INTEGER NOT NULL CHECK (criteria_count >= 0),
    suspected_boilerplate_count     INTEGER NOT NULL DEFAULT 0 CHECK (suspected_boilerplate_count >= 0),
    scheme_url                      TEXT,
    scheme_url_is_generic_fallback  BOOLEAN NOT NULL DEFAULT false,
    verification_status             TEXT NOT NULL DEFAULT 'NEEDS_REVIEW'
                                        CHECK (verification_status IN ('VERIFIED', 'PARTIALLY_VERIFIED', 'NEEDS_REVIEW', 'CONFLICT_FOUND', 'SOURCE_UNAVAILABLE')),
    eligibility_evaluation_allowed  BOOLEAN NOT NULL DEFAULT false
                                        CHECK (eligibility_evaluation_allowed = false),

    -- Provenance
    source_file                     TEXT NOT NULL,
    source_sheet                    TEXT NOT NULL,
    source_sha256                   TEXT NOT NULL,
    created_at                      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scheme_eligibility_v5_master_id
    ON public.scheme_eligibility_v5 (master_scheme_id);
CREATE INDEX IF NOT EXISTS idx_scheme_eligibility_v5_source_id
    ON public.scheme_eligibility_v5 (source_scheme_id);
CREATE INDEX IF NOT EXISTS idx_scheme_eligibility_v5_match_status
    ON public.scheme_eligibility_v5 (match_status);

DROP TRIGGER IF EXISTS trg_scheme_eligibility_v5_updated_at ON public.scheme_eligibility_v5;
CREATE TRIGGER trg_scheme_eligibility_v5_updated_at
    BEFORE UPDATE ON public.scheme_eligibility_v5
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- ----------------------------------------------------------------------------
-- 3. public.scheme_documents_v5
-- Preserves original workbook fields + normalized split checklist items JSON.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.scheme_documents_v5 (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_row_number       INTEGER NOT NULL,
    source_scheme_id        TEXT NOT NULL UNIQUE,
    master_scheme_id        TEXT REFERENCES public.scheme_master_v5(scheme_id) ON DELETE SET NULL,
    match_status            TEXT NOT NULL
                                CHECK (match_status IN ('MATCHED_EXACT', 'MATCHED_CROSSWALK', 'UNMATCHED_SOURCE_ONLY')),
    match_method            TEXT NOT NULL,
    scheme_name             TEXT NOT NULL,
    state                   TEXT,
    document_name           TEXT NOT NULL,
    description             TEXT,
    checklist_items         JSONB NOT NULL CHECK (jsonb_typeof(checklist_items) = 'array'),
    checklist_item_count    INTEGER NOT NULL CHECK (checklist_item_count >= 0),
    requirement_type        TEXT,
    applicable_condition    TEXT,
    issuing_authority       TEXT,
    verification_status     TEXT,
    source_section          TEXT,

    -- Provenance
    source_file             TEXT NOT NULL,
    source_sheet            TEXT NOT NULL,
    source_sha256           TEXT NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scheme_documents_v5_master_id
    ON public.scheme_documents_v5 (master_scheme_id);
CREATE INDEX IF NOT EXISTS idx_scheme_documents_v5_match_status
    ON public.scheme_documents_v5 (match_status);

DROP TRIGGER IF EXISTS trg_scheme_documents_v5_updated_at ON public.scheme_documents_v5;
CREATE TRIGGER trg_scheme_documents_v5_updated_at
    BEFORE UPDATE ON public.scheme_documents_v5
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- ----------------------------------------------------------------------------
-- Security hardening: RLS enabled + REVOKE direct public/anon/authenticated access
-- ----------------------------------------------------------------------------
ALTER TABLE public.scheme_master_v5      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheme_eligibility_v5 ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheme_documents_v5   ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    REVOKE ALL ON public.scheme_master_v5,
                  public.scheme_eligibility_v5,
                  public.scheme_documents_v5 FROM PUBLIC;

    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON public.scheme_master_v5,
                      public.scheme_eligibility_v5,
                      public.scheme_documents_v5 FROM anon;
    END IF;

    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON public.scheme_master_v5,
                      public.scheme_eligibility_v5,
                      public.scheme_documents_v5 FROM authenticated;
    END IF;
END;
$$;

COMMIT;
