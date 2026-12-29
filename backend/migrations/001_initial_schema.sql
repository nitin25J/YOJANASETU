-- ============================================================================
-- YOJANASETU — Migration 001: Initial MVP Schema (7-Table Architecture)
-- Source Dataset: V4.1 (YOJANASETU_BACKEND_REMEDIATED_V4_1)
-- Target: Supabase PostgreSQL (compatible with PostgreSQL 15+)
--
-- IMPORTANT:
--   - Do NOT apply without explicit project owner approval.
--   - Preserves all 28 original CSV columns on public.schemes with all 7
--     structured *_json columns stored as JSONB.
--   - Isolates synthetic fixtures in the separate test_fixtures schema.
--   - Eligibility safety is enforced by BOTH these constraints AND FastAPI's
--     deterministic 9-step runtime gate (primary authoritative gate).
-- ============================================================================

BEGIN;

-- Isolated schema for synthetic QA / rule-engine fixtures (no FKs to public)
CREATE SCHEMA IF NOT EXISTS test_fixtures;

-- Utility trigger function for updated_at maintenance
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;

-- ----------------------------------------------------------------------------
-- 1. public.import_batches
-- Tracks dataset version, archive SHA-256, status, and verified row counts.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.import_batches (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_version         TEXT NOT NULL,
    source_archive_name     TEXT NOT NULL,
    source_archive_sha256   TEXT NOT NULL,
    status                  TEXT NOT NULL CHECK (status IN ('STARTED', 'COMPLETED', 'FAILED', 'ROLLED_BACK')),
    record_counts           JSONB NOT NULL DEFAULT '{}'::jsonb,
    error_message           TEXT,
    imported_at             TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- 2. public.schemes (Primary Catalogue Table — all 28 original CSV columns)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.schemes (
    id                                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    import_batch_id                     UUID NOT NULL REFERENCES public.import_batches(id),

    -- Original 28 CSV columns (exact names preserved verbatim)
    scheme_id                           TEXT NOT NULL,
    scheme_name                         TEXT NOT NULL,
    government_level                    TEXT NOT NULL CHECK (government_level IN ('CENTRAL', 'STATE')),
    owner_state_code                    TEXT,
    applicable_states_json              JSONB,
    scheme_category                     TEXT NOT NULL,
    implementing_ministry_department    TEXT NOT NULL,
    description                         TEXT NOT NULL,
    beneficiary_groups_json             JSONB NOT NULL,
    scheme_status                       TEXT NOT NULL DEFAULT 'UNKNOWN'
                                            CHECK (scheme_status IN ('ACTIVE', 'INACTIVE', 'DISCONTINUED', 'TEMPORARILY_SUSPENDED', 'UNKNOWN')),
    rule_version                        TEXT NOT NULL,
    effective_from                      DATE,
    effective_to                        DATE,
    eligibility_rules_json              JSONB NOT NULL,
    benefits_json                       JSONB,
    required_documents_json             JSONB,
    document_dependencies_json          JSONB,
    application_steps_json              JSONB NOT NULL,
    official_information_url            TEXT,
    official_guidelines_url             TEXT,
    official_application_url            TEXT,
    last_verified_at                    DATE,
    data_completeness_status            TEXT NOT NULL
                                            CHECK (data_completeness_status IN ('CATALOGUE_ONLY', 'PARTIALLY_VERIFIED', 'NEEDS_REVIEW')),
    verification_status                 TEXT NOT NULL
                                            CHECK (verification_status IN ('VERIFIED', 'PARTIALLY_VERIFIED', 'SOURCE_UNAVAILABLE', 'NEEDS_REVIEW', 'CONFLICT_FOUND')),
    verification_source                 TEXT,
    verification_source_url             TEXT,
    verification_checked_at             DATE,
    verification_notes                  TEXT,

    -- MVP operational & fail-closed safety columns
    source_csv_file                     TEXT NOT NULL
                                            CHECK (source_csv_file IN ('central_schemes.csv', 'maharashtra_schemes.csv', 'madhya_pradesh_schemes.csv')),
    is_current_version                  BOOLEAN NOT NULL DEFAULT true,
    overall_eligibility_decision_allowed BOOLEAN NOT NULL DEFAULT false,
    created_at                          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                          TIMESTAMPTZ NOT NULL DEFAULT now(),

    -- Uniqueness & structural integrity constraints
    CONSTRAINT uq_schemes_id_version UNIQUE (scheme_id, rule_version),
    CONSTRAINT chk_schemes_owner_state CHECK (
        (government_level = 'CENTRAL' AND owner_state_code IS NULL)
        OR (government_level = 'STATE' AND owner_state_code IS NOT NULL)
    ),
    CONSTRAINT chk_schemes_date_window CHECK (
        effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from
    ),
    -- Fail-closed gate: an unverified or conflicting scheme can never allow overall eligibility decisions
    CONSTRAINT chk_schemes_decision_gate CHECK (
        overall_eligibility_decision_allowed = false OR verification_status = 'VERIFIED'
    ),
    -- Preserve JSON null (SQL NULL) vs JSON array semantics cleanly
    CONSTRAINT chk_schemes_applicable_states_type CHECK (
        applicable_states_json IS NULL OR jsonb_typeof(applicable_states_json) = 'array'
    ),
    CONSTRAINT chk_schemes_beneficiary_groups_type CHECK (
        jsonb_typeof(beneficiary_groups_json) = 'array'
    ),
    CONSTRAINT chk_schemes_eligibility_rules_type CHECK (
        jsonb_typeof(eligibility_rules_json) = 'array'
    ),
    CONSTRAINT chk_schemes_benefits_type CHECK (
        benefits_json IS NULL OR jsonb_typeof(benefits_json) = 'array'
    ),
    CONSTRAINT chk_schemes_required_documents_type CHECK (
        required_documents_json IS NULL OR jsonb_typeof(required_documents_json) = 'array'
    ),
    CONSTRAINT chk_schemes_document_dependencies_type CHECK (
        document_dependencies_json IS NULL OR jsonb_typeof(document_dependencies_json) = 'array'
    ),
    CONSTRAINT chk_schemes_application_steps_type CHECK (
        jsonb_typeof(application_steps_json) = 'array'
    )
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_schemes_current_version
    ON public.schemes (scheme_id)
    WHERE is_current_version = true;

CREATE INDEX IF NOT EXISTS idx_schemes_jurisdiction
    ON public.schemes (government_level, owner_state_code);
CREATE INDEX IF NOT EXISTS idx_schemes_category
    ON public.schemes (scheme_category);
CREATE INDEX IF NOT EXISTS idx_schemes_verification_status
    ON public.schemes (verification_status);
CREATE INDEX IF NOT EXISTS idx_schemes_scheme_status
    ON public.schemes (scheme_status);
CREATE INDEX IF NOT EXISTS idx_schemes_applicable_states_gin
    ON public.schemes USING GIN (applicable_states_json);
CREATE INDEX IF NOT EXISTS idx_schemes_beneficiary_groups_gin
    ON public.schemes USING GIN (beneficiary_groups_json);
CREATE INDEX IF NOT EXISTS idx_schemes_eligibility_rules_gin
    ON public.schemes USING GIN (eligibility_rules_json jsonb_path_ops);

DROP TRIGGER IF EXISTS trg_schemes_updated_at ON public.schemes;
CREATE TRIGGER trg_schemes_updated_at
    BEFORE UPDATE ON public.schemes
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- ----------------------------------------------------------------------------
-- 3. public.scheme_evidence
-- 0..1 record per scheme version (34 records in V4.1 from scheme_evidence.json)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.scheme_evidence (
    id                                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scheme_record_id                     UUID NOT NULL UNIQUE REFERENCES public.schemes(id) ON DELETE CASCADE,
    scheme_verification_status           TEXT NOT NULL
                                             CHECK (scheme_verification_status IN ('VERIFIED', 'PARTIALLY_VERIFIED', 'SOURCE_UNAVAILABLE', 'NEEDS_REVIEW', 'CONFLICT_FOUND')),
    checked_at                           DATE,
    sources                              JSONB NOT NULL DEFAULT '[]'::jsonb
                                             CHECK (jsonb_typeof(sources) = 'array'),
    verified_components                  JSONB NOT NULL DEFAULT '[]'::jsonb
                                             CHECK (jsonb_typeof(verified_components) = 'array'),
    unresolved_components                JSONB NOT NULL DEFAULT '[]'::jsonb
                                             CHECK (jsonb_typeof(unresolved_components) = 'array'),
    date_evidence                        JSONB
                                             CHECK (date_evidence IS NULL OR jsonb_typeof(date_evidence) IN ('array', 'object')),
    review_notes                         TEXT,
    overall_eligibility_decision_allowed BOOLEAN NOT NULL DEFAULT false,
    overall_eligibility_block_reason     TEXT,
    rule_component_evaluation_allowed    BOOLEAN NOT NULL DEFAULT false,
    rule_component_evaluation_note       TEXT,

    CONSTRAINT chk_scheme_evidence_decision_gate CHECK (
        overall_eligibility_decision_allowed = false OR scheme_verification_status = 'VERIFIED'
    ),
    CONSTRAINT chk_scheme_evidence_component_gate CHECK (
        rule_component_evaluation_allowed = false OR scheme_verification_status IN ('VERIFIED', 'PARTIALLY_VERIFIED')
    )
);

-- ----------------------------------------------------------------------------
-- 4. public.scheme_date_evidence
-- Many-to-one official dated events (62 records across 51 schemes in V4.1)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.scheme_date_evidence (
    id                               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scheme_record_id                 UUID NOT NULL REFERENCES public.schemes(id) ON DELETE CASCADE,
    rule_id                          TEXT,
    date_type                        TEXT NOT NULL,
    date_value                       TEXT NOT NULL,
    date_precision                   TEXT NOT NULL
                                         CHECK (date_precision IN ('DAY', 'MONTH', 'YEAR', 'FINANCIAL_YEAR', 'AGRICULTURAL_SEASON')),
    rule_version_effective_from      DATE,
    rule_version_effective_to        DATE,
    can_populate_csv_effective_from  BOOLEAN NOT NULL DEFAULT false,
    estimated_rule_start_date        DATE,
    estimate_precision               TEXT,
    estimate_confidence              TEXT
                                         CHECK (estimate_confidence IS NULL OR estimate_confidence IN ('VERY_LOW', 'LOW', 'MEDIUM', 'HIGH')),
    estimate_usable_for_eligibility  BOOLEAN NOT NULL DEFAULT false
                                         CHECK (estimate_usable_for_eligibility = false),
    source_url                       TEXT,
    source_title                     TEXT,
    source_section                   TEXT,
    source_statement                 TEXT,
    date_note                        TEXT,
    accessed_at                      DATE,
    record_fingerprint               TEXT NOT NULL UNIQUE,

    CONSTRAINT chk_scheme_date_evidence_window CHECK (
        rule_version_effective_to IS NULL OR rule_version_effective_from IS NULL OR rule_version_effective_to >= rule_version_effective_from
    )
);

CREATE INDEX IF NOT EXISTS idx_scheme_date_evidence_scheme
    ON public.scheme_date_evidence (scheme_record_id);

-- ----------------------------------------------------------------------------
-- 5. public.rule_date_estimates
-- 1:1 upstream classification per rule (330 records from rule_date_estimates.json)
-- Kept separate to preserve upstream is_verified & source_url without mutating
-- public.schemes.eligibility_rules_json.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.rule_date_estimates (
    id                        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scheme_record_id          UUID NOT NULL REFERENCES public.schemes(id) ON DELETE CASCADE,
    rule_id                   TEXT NOT NULL,
    date_class                TEXT NOT NULL
                                  CHECK (date_class IN ('EXACT_RULE_VERSION_DATE', 'ESTIMATED_START_DATE', 'PERIOD_ONLY', 'NO_DATE_ESTIMATE')),
    effective_from            DATE,
    estimated_effective_from  DATE,
    effective_from_period     TEXT,
    precision                 TEXT,
    basis                     TEXT,
    confidence                TEXT
                                  CHECK (confidence IS NULL OR confidence IN ('VERY_LOW', 'LOW', 'MEDIUM', 'HIGH')),
    source_url                TEXT,
    is_verified               BOOLEAN NOT NULL DEFAULT false,
    usable_for_evaluation     BOOLEAN NOT NULL DEFAULT false,
    notes                     TEXT,

    CONSTRAINT uq_rule_date_estimates_scheme_rule UNIQUE (scheme_record_id, rule_id),
    -- Fail-closed Phase 3 safeguard: estimated/unverified/current V4.1 dates cannot unlock evaluation
    CONSTRAINT chk_rde_usable_blocked CHECK (usable_for_evaluation = false),
    CONSTRAINT chk_rde_verified_only_exact CHECK (
        date_class = 'EXACT_RULE_VERSION_DATE' OR is_verified = false
    ),
    CONSTRAINT chk_rde_no_exact_and_est CHECK (
        NOT (effective_from IS NOT NULL AND estimated_effective_from IS NOT NULL)
    ),
    CONSTRAINT chk_rde_no_period_and_est CHECK (
        NOT (effective_from_period IS NOT NULL AND estimated_effective_from IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_rule_date_estimates_rule_id
    ON public.rule_date_estimates (rule_id);
CREATE INDEX IF NOT EXISTS idx_rule_date_estimates_date_class
    ON public.rule_date_estimates (date_class);

-- ----------------------------------------------------------------------------
-- 6. test_fixtures.synthetic_personas (Isolated — NO FK to public.schemes)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS test_fixtures.synthetic_personas (
    id                                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id                           TEXT NOT NULL UNIQUE,
    is_synthetic                         BOOLEAN NOT NULL DEFAULT true CHECK (is_synthetic = true),
    scenario_type                        TEXT NOT NULL,
    target_scheme_id                     TEXT,
    expected_eligibility_outcome         TEXT NOT NULL,
    expected_profile_validation_outcome  TEXT NOT NULL,
    profile_payload                      JSONB NOT NULL CHECK (jsonb_typeof(profile_payload) = 'object'),
    expectations_payload                 JSONB NOT NULL CHECK (jsonb_typeof(expectations_payload) = 'object'),
    imported_at                          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- 7. test_fixtures.synthetic_rule_engine_tests (Isolated — TEST_ONLY)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS test_fixtures.synthetic_rule_engine_tests (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_case_id            TEXT NOT NULL UNIQUE,
    test_scheme_id          TEXT NOT NULL,
    is_synthetic            BOOLEAN NOT NULL DEFAULT true CHECK (is_synthetic = true),
    verification_status     TEXT NOT NULL DEFAULT 'TEST_ONLY' CHECK (verification_status = 'TEST_ONLY'),
    rule_logic_description  TEXT NOT NULL,
    rules_payload           JSONB NOT NULL CHECK (jsonb_typeof(rules_payload) = 'array'),
    profile_payload         JSONB NOT NULL CHECK (jsonb_typeof(profile_payload) = 'object'),
    expected_outcome        TEXT NOT NULL CHECK (expected_outcome IN ('MET', 'UNMET', 'UNKNOWN')),
    purpose                 TEXT NOT NULL,
    imported_at             TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- Optional read-only inspection view (defense-in-depth audit aid ONLY).
-- Primary rule-level verification & date-applicability enforcement lives in FastAPI.
-- Uses security_invoker = true (supported on PostgreSQL 15+; verified PG 17.12).
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW public.v_scheme_audit_summary
WITH (security_invoker = true) AS
SELECT
    s.id AS scheme_record_id,
    s.scheme_id,
    s.rule_version,
    s.scheme_name,
    s.government_level,
    s.owner_state_code,
    s.scheme_status,
    s.verification_status,
    s.data_completeness_status,
    s.is_current_version,
    s.overall_eligibility_decision_allowed,
    jsonb_array_length(s.eligibility_rules_json) AS rule_count,
    (se.id IS NOT NULL) AS has_evidence_record,
    COALESCE(se.overall_eligibility_decision_allowed, false) AS evidence_allows_overall_decision,
    COALESCE(rde.exact_count, 0) AS rules_with_exact_date,
    COALESCE(rde.estimated_count, 0) AS rules_with_estimated_date,
    COALESCE(rde.period_only_count, 0) AS rules_with_period_only_date,
    COALESCE(rde.usable_count, 0) AS rules_date_usable_for_evaluation
FROM public.schemes s
LEFT JOIN public.scheme_evidence se
    ON se.scheme_record_id = s.id
LEFT JOIN (
    SELECT
        scheme_record_id,
        COUNT(*) FILTER (WHERE date_class = 'EXACT_RULE_VERSION_DATE') AS exact_count,
        COUNT(*) FILTER (WHERE date_class = 'ESTIMATED_START_DATE') AS estimated_count,
        COUNT(*) FILTER (WHERE date_class = 'PERIOD_ONLY') AS period_only_count,
        COUNT(*) FILTER (WHERE usable_for_evaluation = true) AS usable_count
    FROM public.rule_date_estimates
    GROUP BY scheme_record_id
) rde
    ON rde.scheme_record_id = s.id;

-- ----------------------------------------------------------------------------
-- Security hardening: block unrestricted direct frontend/Data-API access.
-- FastAPI connects using the privileged backend DB role via DATABASE_URL.
-- ----------------------------------------------------------------------------
ALTER TABLE public.import_batches       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.schemes              ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheme_evidence      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheme_date_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.rule_date_estimates  ENABLE ROW LEVEL SECURITY;
ALTER TABLE test_fixtures.synthetic_personas          ENABLE ROW LEVEL SECURITY;
ALTER TABLE test_fixtures.synthetic_rule_engine_tests ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    REVOKE ALL ON SCHEMA test_fixtures FROM PUBLIC;
    REVOKE ALL ON ALL TABLES IN SCHEMA test_fixtures FROM PUBLIC;
    REVOKE ALL ON public.import_batches, public.schemes, public.scheme_evidence,
                  public.scheme_date_evidence, public.rule_date_estimates,
                  public.v_scheme_audit_summary FROM PUBLIC;
    REVOKE EXECUTE ON FUNCTION public.set_updated_at() FROM PUBLIC;

    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON SCHEMA test_fixtures FROM anon;
        REVOKE ALL ON ALL TABLES IN SCHEMA test_fixtures FROM anon;
        REVOKE ALL ON public.import_batches, public.schemes, public.scheme_evidence,
                      public.scheme_date_evidence, public.rule_date_estimates,
                      public.v_scheme_audit_summary FROM anon;
        REVOKE EXECUTE ON FUNCTION public.set_updated_at() FROM anon;
    END IF;

    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON SCHEMA test_fixtures FROM authenticated;
        REVOKE ALL ON ALL TABLES IN SCHEMA test_fixtures FROM authenticated;
        REVOKE ALL ON public.import_batches, public.schemes, public.scheme_evidence,
                      public.scheme_date_evidence, public.rule_date_estimates,
                      public.v_scheme_audit_summary FROM authenticated;
        REVOKE EXECUTE ON FUNCTION public.set_updated_at() FROM authenticated;
    END IF;
END;
$$;

COMMIT;
