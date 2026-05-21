-- =============================================================================
-- AuditAI · Workers' Comp Audit Management Platform
-- PostgreSQL 16 · Complete Database Schema
-- SmartPay Integration — 5 Ingestion Domains
-- =============================================================================
-- Execution order matters — run this file top-to-bottom in a single transaction.
-- Compatible with PostgreSQL 14+
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- EXTENSIONS
-- ---------------------------------------------------------------------------

CREATE EXTENSION IF NOT EXISTS "pgcrypto";       -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "pg_trgm";        -- trigram indexes for name search
CREATE EXTENSION IF NOT EXISTS "btree_gin";      -- composite GIN indexes

-- ---------------------------------------------------------------------------
-- SCHEMA
-- ---------------------------------------------------------------------------

CREATE SCHEMA IF NOT EXISTS auditai;
SET search_path = auditai, public;

-- ---------------------------------------------------------------------------
-- HELPER: auto-update updated_at on every UPDATE
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION auditai.set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;

-- Convenience macro — call after creating each mutable table
-- Usage: SELECT auditai.attach_updated_at_trigger('table_name');
CREATE OR REPLACE FUNCTION auditai.attach_updated_at_trigger(tbl TEXT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    EXECUTE format(
        'CREATE TRIGGER trg_%I_updated_at
         BEFORE UPDATE ON auditai.%I
         FOR EACH ROW EXECUTE FUNCTION auditai.set_updated_at()',
        tbl, tbl
    );
END;
$$;

-- =============================================================================
-- ██████╗ ███████╗███████╗███████╗██████╗ ███████╗███╗   ██╗ ██████╗███████╗
-- ██╔══██╗██╔════╝██╔════╝██╔════╝██╔══██╗██╔════╝████╗  ██║██╔════╝██╔════╝
-- ██████╔╝█████╗  █████╗  █████╗  ██████╔╝█████╗  ██╔██╗ ██║██║     █████╗
-- ██╔══██╗██╔══╝  ██╔══╝  ██╔══╝  ██╔══██╗██╔══╝  ██║╚██╗██║██║     ██╔══╝
-- ██║  ██║███████╗██║      ███████╗██║  ██║███████╗██║ ╚████║╚██████╗███████╗
-- ╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═══╝ ╚═════╝╚══════╝
-- CORE & REFERENCE TABLES
-- =============================================================================

-- ---------------------------------------------------------------------------
-- TABLE: carriers
-- Insurance carriers (e.g. Markel Specialty)
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.carriers (
    carrier_id      BIGSERIAL       PRIMARY KEY,
    carrier_name    TEXT            NOT NULL,
    carrier_code    TEXT            NOT NULL,   -- short slug for cache keys
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    deleted_at      TIMESTAMPTZ     NULL,       -- soft-delete; NULL = active

    CONSTRAINT uq_carrier_code UNIQUE (carrier_code)
);

SELECT auditai.attach_updated_at_trigger('carriers');

COMMENT ON TABLE  auditai.carriers             IS 'Insurance carriers writing policies in the system';
COMMENT ON COLUMN auditai.carriers.carrier_code IS 'Short slug used in Redis cache key namespacing';
COMMENT ON COLUMN auditai.carriers.deleted_at   IS 'Soft-delete: non-NULL means logically deleted';

-- ---------------------------------------------------------------------------
-- TABLE: agencies
-- Producing agencies (e.g. California Special Services)
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.agencies (
    agency_id       BIGSERIAL       PRIMARY KEY,
    agency_name     TEXT            NOT NULL,
    primary_state   CHAR(2)         NULL,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    deleted_at      TIMESTAMPTZ     NULL
);

SELECT auditai.attach_updated_at_trigger('agencies');

COMMENT ON TABLE auditai.agencies IS 'Producing agencies sourced from Zero Payroll and Missing Payroll sheets';

-- ---------------------------------------------------------------------------
-- TABLE: policyholders
-- Insured entities, deduplicated across policies
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.policyholders (
    policyholder_id BIGSERIAL       PRIMARY KEY,
    legal_name      TEXT            NOT NULL,
    dba_name        TEXT            NULL,       -- "DBA: Maui Express Lube, ..." suffix
    owner_included  BOOLEAN         NULL,       -- owner included/excluded flag
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    deleted_at      TIMESTAMPTZ     NULL
);

SELECT auditai.attach_updated_at_trigger('policyholders');

COMMENT ON TABLE  auditai.policyholders           IS 'Insured entities; one row per unique legal entity across all policies';
COMMENT ON COLUMN auditai.policyholders.dba_name  IS 'Trade/DBA name appended after "DBA:" in SmartPay insured name field';

-- ---------------------------------------------------------------------------
-- TABLE: class_codes
-- Workers comp class code reference (NCCI / state-specific)
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.class_codes (
    class_code_id   BIGSERIAL       PRIMARY KEY,
    code            TEXT            NOT NULL,
    description     TEXT            NULL,
    industry_group  TEXT            NULL,       -- optional grouping for UI filters
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),

    CONSTRAINT uq_class_code UNIQUE (code)
);

SELECT auditai.attach_updated_at_trigger('class_codes');

COMMENT ON TABLE  auditai.class_codes             IS 'WC class code reference; upserted by ingestion pipeline';
COMMENT ON COLUMN auditai.class_codes.code        IS 'e.g. 8810, 5474, 7723 — stored as TEXT to preserve leading zeros';

-- =============================================================================
-- RBAC TABLES  (defined before policies so users FK is available)
-- =============================================================================

-- ---------------------------------------------------------------------------
-- TABLE: users
-- Application users, synced from Keycloak / Entra ID on first login
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.users (
    user_id         UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    keycloak_sub    TEXT            NOT NULL,   -- IdP subject claim
    email           TEXT            NOT NULL,
    full_name       TEXT            NOT NULL,
    carrier_id      BIGINT          NULL        REFERENCES auditai.carriers(carrier_id)
                                                ON DELETE SET NULL,
    role            TEXT            NOT NULL DEFAULT 'Reviewer'
                                    CHECK (role IN ('Admin', 'Auditor', 'Reviewer')),
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),

    CONSTRAINT uq_keycloak_sub UNIQUE (keycloak_sub),
    CONSTRAINT uq_user_email   UNIQUE (email)
);

SELECT auditai.attach_updated_at_trigger('users');

COMMENT ON TABLE  auditai.users            IS 'Application users synced from Keycloak/Entra ID on first login';
COMMENT ON COLUMN auditai.users.carrier_id IS 'NULL = platform Admin with cross-carrier access; non-NULL scopes the user to one carrier';
COMMENT ON COLUMN auditai.users.role       IS 'Admin: full access; Auditor: carrier-scoped read+write; Reviewer: read-only';

-- ---------------------------------------------------------------------------
-- TABLE: role_permissions
-- Declarative action matrix per role, checked by FastAPI middleware
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.role_permissions (
    rp_id       BIGSERIAL   PRIMARY KEY,
    role        TEXT        NOT NULL CHECK (role IN ('Admin', 'Auditor', 'Reviewer')),
    resource    TEXT        NOT NULL,   -- policies | premium_variance | payroll | ingestion | users
    action      TEXT        NOT NULL,   -- read | write | export | ingest | admin
    allowed     BOOLEAN     NOT NULL DEFAULT FALSE,

    CONSTRAINT uq_role_resource_action UNIQUE (role, resource, action)
);

COMMENT ON TABLE auditai.role_permissions IS 'Declarative permission matrix; FastAPI middleware checks this table at request time';

-- Seed baseline permissions
INSERT INTO auditai.role_permissions (role, resource, action, allowed) VALUES
-- Admin: everything allowed
('Admin',    'policies',          'read',   TRUE),
('Admin',    'policies',          'write',  TRUE),
('Admin',    'premium_variance',  'read',   TRUE),
('Admin',    'payroll',           'read',   TRUE),
('Admin',    'ingestion',         'ingest', TRUE),
('Admin',    'ingestion',         'read',   TRUE),
('Admin',    'users',             'admin',  TRUE),
('Admin',    'reports',           'export', TRUE),
-- Auditor: carrier-scoped read + write + ingest, no user admin
('Auditor',  'policies',          'read',   TRUE),
('Auditor',  'policies',          'write',  TRUE),
('Auditor',  'premium_variance',  'read',   TRUE),
('Auditor',  'payroll',           'read',   TRUE),
('Auditor',  'ingestion',         'ingest', TRUE),
('Auditor',  'ingestion',         'read',   TRUE),
('Auditor',  'reports',           'export', TRUE),
('Auditor',  'users',             'admin',  FALSE),
-- Reviewer: read-only, no ingest or export
('Reviewer', 'policies',          'read',   TRUE),
('Reviewer', 'premium_variance',  'read',   TRUE),
('Reviewer', 'payroll',           'read',   TRUE),
('Reviewer', 'ingestion',         'read',   TRUE),
('Reviewer', 'ingestion',         'ingest', FALSE),
('Reviewer', 'reports',           'export', FALSE),
('Reviewer', 'users',             'admin',  FALSE);

-- =============================================================================
-- CENTRAL ANCHOR TABLE
-- =============================================================================

-- ---------------------------------------------------------------------------
-- TABLE: policies
-- One row per policy; all five fact tables FK into this table.
-- Natural key: policy_number (e.g. MWC0217266-03)
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.policies (
    policy_id           BIGSERIAL       PRIMARY KEY,
    policy_number       TEXT            NOT NULL,
    carrier_id          BIGINT          NOT NULL    REFERENCES auditai.carriers(carrier_id),
    policyholder_id     BIGINT          NOT NULL    REFERENCES auditai.policyholders(policyholder_id),
    agency_id           BIGINT          NULL        REFERENCES auditai.agencies(agency_id),

    -- Dates
    effective_date      DATE            NOT NULL,
    expiration_date     DATE            NOT NULL,
    cancellation_date   DATE            NULL,

    -- Policy attributes
    policy_status       TEXT            NOT NULL
                        CHECK (policy_status IN (
                            'Active', 'Inactive', 'Cancelled', 'Pending Cancellation'
                        )),
    premium_written     NUMERIC(14,2)   NOT NULL,   -- Policy Premium as Written (full term)
    payment_frequency   TEXT            NULL,        -- Monthly, Semi-monthly, Weekly, etc.
    multi_state         BOOLEAN         NOT NULL DEFAULT FALSE,
    primary_state       CHAR(2)         NULL,        -- NULL when multi_state = TRUE

    -- Computed & refreshed by ingestion worker
    risk_level          TEXT            NULL
                        CHECK (risk_level IN ('Low', 'Medium', 'High')),
    payrolls_expected   INT             NULL,        -- derived from frequency × elapsed months
    sprs_enabled        BOOLEAN         NOT NULL DEFAULT FALSE,

    -- Audit trail
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),
    deleted_at          TIMESTAMPTZ     NULL,
    created_by          UUID            NULL        REFERENCES auditai.users(user_id),
    updated_by          UUID            NULL        REFERENCES auditai.users(user_id),

    CONSTRAINT uq_policy_number UNIQUE (policy_number),
    CONSTRAINT chk_expiry_after_effective CHECK (expiration_date > effective_date),
    CONSTRAINT chk_state_consistency CHECK (
        (multi_state = TRUE  AND primary_state IS NULL) OR
        (multi_state = FALSE AND primary_state IS NOT NULL) OR
        (primary_state IS NULL)   -- allow NULL during ingestion before enrichment
    )
);

SELECT auditai.attach_updated_at_trigger('policies');

COMMENT ON TABLE  auditai.policies                  IS 'Central policy register; anchor for all five SmartPay report domains';
COMMENT ON COLUMN auditai.policies.policy_number    IS 'Natural key e.g. MWC0217266-03; unique across all carriers';
COMMENT ON COLUMN auditai.policies.risk_level       IS 'Computed by ingestion worker: High = >30% variance AND missing payrolls; Medium = either; Low = neither';
COMMENT ON COLUMN auditai.policies.premium_written  IS 'Policy Premium as Written — full annual term value';
COMMENT ON COLUMN auditai.policies.deleted_at       IS 'Soft-delete timestamp; queries use WHERE deleted_at IS NULL';

-- =============================================================================
-- ███████╗ █████╗  ██████╗████████╗    ████████╗ █████╗ ██████╗ ██╗     ███████╗███████╗
-- ██╔════╝██╔══██╗██╔════╝╚══██╔══╝       ██╔══╝██╔══██╗██╔══██╗██║     ██╔════╝██╔════╝
-- █████╗  ███████║██║        ██║          ██║   ███████║██████╔╝██║     █████╗  ███████╗
-- ██╔══╝  ██╔══██║██║        ██║          ██║   ██╔══██║██╔══██╗██║     ██╔══╝  ╚════██║
-- ██║     ██║  ██║╚██████╗   ██║          ██║   ██║  ██║██████╔╝███████╗███████╗███████║
-- ╚═╝     ╚═╝  ╚═╝ ╚═════╝   ╚═╝          ╚═╝   ╚═╝  ╚═╝╚═════╝ ╚══════╝╚══════╝╚══════╝
-- ONE TABLE PER SMARTPAY INGESTION FILE
-- =============================================================================

-- ---------------------------------------------------------------------------
-- TABLE: ingestion_runs
-- One row per file ingestion event.
-- All five fact tables reference this for full traceability.
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.ingestion_runs (
    run_id              BIGSERIAL       PRIMARY KEY,
    file_type           TEXT            NOT NULL
                        CHECK (file_type IN (
                            'premium_var',
                            'payroll_var_policy',
                            'payroll_var_class',
                            'zero_payroll',
                            'missing_payroll'
                        )),
    original_filename   TEXT            NULL,
    run_date            DATE            NOT NULL,   -- report "Run Through" date from header
    status              TEXT            NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'processing', 'complete', 'failed')),
    rows_ingested       INT             NULL,
    rows_failed         INT             NULL,
    error_detail        JSONB           NULL,       -- { "row": 42, "error": "...", ... }[]
    triggered_by        UUID            NULL        REFERENCES auditai.users(user_id),
    run_at              TIMESTAMPTZ     NOT NULL DEFAULT now(),
    completed_at        TIMESTAMPTZ     NULL,

    CONSTRAINT chk_completed_after_start CHECK (
        completed_at IS NULL OR completed_at >= run_at
    )
);

COMMENT ON TABLE  auditai.ingestion_runs               IS 'Audit log for every SmartPay file ingestion event';
COMMENT ON COLUMN auditai.ingestion_runs.file_type     IS 'Identifies which of the five SmartPay report sheets this run processed';
COMMENT ON COLUMN auditai.ingestion_runs.run_date      IS 'The "Run Through" / "as of" date extracted from the report header row';
COMMENT ON COLUMN auditai.ingestion_runs.error_detail  IS 'JSONB array of per-row errors; NULL on clean runs';
COMMENT ON COLUMN auditai.ingestion_runs.triggered_by  IS 'NULL = automated pipeline trigger; UUID = user who manually uploaded';

-- ---------------------------------------------------------------------------
-- TABLE: premium_variance
-- Source: "Premium Var" sheet
-- Grain: one row per policy per ingestion run
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.premium_variance (
    pv_id               BIGSERIAL       PRIMARY KEY,
    policy_id           BIGINT          NOT NULL    REFERENCES auditai.policies(policy_id),
    ingestion_run_id    BIGINT          NOT NULL    REFERENCES auditai.ingestion_runs(run_id),
    as_of_date          DATE            NOT NULL,

    -- SmartPay field: "Actual Premium to Date"
    actual_premium      NUMERIC(14,2)   NOT NULL,
    -- SmartPay field: "Estimated Premium to End Date"
    est_premium_end     NUMERIC(14,2)   NOT NULL,
    -- SmartPay field: "Variance" (actual - est; positive = over)
    variance_amount     NUMERIC(14,2)   NOT NULL    GENERATED ALWAYS AS
                            (actual_premium - est_premium_end) STORED,
    -- SmartPay field: "Actual Premium as % of Estimated Premium to End Date"
    -- Stored as ratio: 1.1709 = 117.09%. NULL when est_premium_end = 0.
    variance_pct        NUMERIC(8,4)    NULL,

    created_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),

    CONSTRAINT uq_pv_policy_run UNIQUE (policy_id, ingestion_run_id)
);

COMMENT ON TABLE  auditai.premium_variance              IS 'Premium variance snapshot per policy per ingestion run. Source: Premium Var sheet.';
COMMENT ON COLUMN auditai.premium_variance.variance_amount IS 'Generated column: actual_premium - est_premium_end';
COMMENT ON COLUMN auditai.premium_variance.variance_pct    IS 'Stored as decimal ratio (1.17 = 117%); NULL when est = 0';

-- ---------------------------------------------------------------------------
-- TABLE: payroll_variance_policy
-- Source: "PR Var" sheet
-- Grain: one row per policy per ingestion run (policy-level payroll summary)
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.payroll_variance_policy (
    pvp_id                  BIGSERIAL       PRIMARY KEY,
    policy_id               BIGINT          NOT NULL    REFERENCES auditai.policies(policy_id),
    ingestion_run_id        BIGINT          NOT NULL    REFERENCES auditai.ingestion_runs(run_id),
    as_of_date              DATE            NOT NULL,

    -- SmartPay field: "Estimated Payroll"
    est_payroll             NUMERIC(16,2)   NOT NULL,

    -- "As Reported" block
    -- SmartPay field: "Actual Payroll As Reported"
    actual_payroll_reported NUMERIC(16,2)   NOT NULL,
    -- SmartPay field: "Actual Reported Over (Under) Estimated"
    reported_over_under     NUMERIC(16,2)   NOT NULL    GENERATED ALWAYS AS
                                (actual_payroll_reported - est_payroll) STORED,
    -- SmartPay field: "Actual Reported % of Estimated"; NULL when est = 0
    reported_pct            NUMERIC(8,4)    NULL,

    -- "As Classified" block
    -- SmartPay field: "Actual Payroll As Classified"
    actual_payroll_classified NUMERIC(16,2) NOT NULL,
    -- SmartPay field: "Actual Classified Over (Under) Estimated"
    classified_over_under   NUMERIC(16,2)   NOT NULL    GENERATED ALWAYS AS
                                (actual_payroll_classified - est_payroll) STORED,
    -- SmartPay field: "Actual Classified % of Estimated"; NULL when est = 0
    classified_pct          NUMERIC(8,4)    NULL,

    created_at              TIMESTAMPTZ     NOT NULL DEFAULT now(),

    CONSTRAINT uq_pvp_policy_run UNIQUE (policy_id, ingestion_run_id)
);

COMMENT ON TABLE auditai.payroll_variance_policy IS 'Policy-level payroll variance summary. Source: PR Var sheet.';

-- ---------------------------------------------------------------------------
-- TABLE: payroll_variance_class
-- Source: "Payroll Var" sheet
-- Grain: one row per policy × state × class_code × ingestion run
-- This is the finest-grain fact table; drives the Class Code Variance tab.
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.payroll_variance_class (
    pvc_id              BIGSERIAL       PRIMARY KEY,
    policy_id           BIGINT          NOT NULL    REFERENCES auditai.policies(policy_id),
    ingestion_run_id    BIGINT          NOT NULL    REFERENCES auditai.ingestion_runs(run_id),
    class_code_id       BIGINT          NOT NULL    REFERENCES auditai.class_codes(class_code_id),
    state_code          CHAR(2)         NOT NULL,   -- state the class code applies in
    as_of_date          DATE            NOT NULL,

    -- SmartPay field: "Estimated Payroll (YTD)" — pro-rated to run date
    est_payroll         NUMERIC(16,2)   NOT NULL DEFAULT 0,

    -- "As Reported" block
    actual_reported     NUMERIC(16,2)   NOT NULL DEFAULT 0,
    reported_over_under NUMERIC(16,2)   NOT NULL    GENERATED ALWAYS AS
                            (actual_reported - est_payroll) STORED,
    -- NULL when est_payroll = 0 (avoids divide-by-zero; maps from "NA" in source)
    reported_pct        NUMERIC(8,4)    NULL,

    -- "As Classified" block
    actual_classified   NUMERIC(16,2)   NOT NULL DEFAULT 0,
    classified_over_under NUMERIC(16,2) NOT NULL    GENERATED ALWAYS AS
                            (actual_classified - est_payroll) STORED,
    classified_pct      NUMERIC(8,4)    NULL,

    created_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),

    CONSTRAINT uq_pvc_policy_state_code_run
        UNIQUE (policy_id, state_code, class_code_id, ingestion_run_id)
);

COMMENT ON TABLE  auditai.payroll_variance_class            IS 'Class-code-level payroll variance. Source: Payroll Var sheet. Finest grain fact table.';
COMMENT ON COLUMN auditai.payroll_variance_class.state_code IS 'Two-char US state abbreviation for the class code exposure';
COMMENT ON COLUMN auditai.payroll_variance_class.reported_pct IS 'NULL when est_payroll = 0 (source shows NA); stored as decimal ratio otherwise';

-- ---------------------------------------------------------------------------
-- TABLE: zero_payroll
-- Source: "Zero PR" sheet
-- Grain: one row per zero-payroll submission event per policy
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.zero_payroll (
    zp_id               BIGSERIAL       PRIMARY KEY,
    policy_id           BIGINT          NOT NULL    REFERENCES auditai.policies(policy_id),
    ingestion_run_id    BIGINT          NOT NULL    REFERENCES auditai.ingestion_runs(run_id),
    agency_id           BIGINT          NULL        REFERENCES auditai.agencies(agency_id),

    report_date         DATE            NOT NULL,   -- the check/pay-period date
    zero_reason         TEXT            NOT NULL,   -- "All exposure exempt", "Other", etc.
    other_reason        TEXT            NULL,        -- free text when zero_reason = 'Other'
    payroll_vendor      TEXT            NULL,        -- "Self-Reporting", ADP, Paychex, etc.
    sprs_enabled        BOOLEAN         NOT NULL DEFAULT FALSE,

    created_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),

    -- Deduplicate: same policy + date combination is one event
    CONSTRAINT uq_zp_policy_date_run UNIQUE (policy_id, report_date, ingestion_run_id)
);

COMMENT ON TABLE  auditai.zero_payroll              IS 'Zero-payroll submission events. Source: Zero PR sheet.';
COMMENT ON COLUMN auditai.zero_payroll.other_reason IS 'Populated only when zero_reason = Other; e.g. "no payroll reported to agent"';

-- ---------------------------------------------------------------------------
-- TABLE: missing_payroll
-- Source: "Missing PR" sheet
-- Grain: one row per late/missing payroll report per policy per ingestion run
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.missing_payroll (
    mp_id               BIGSERIAL       PRIMARY KEY,
    policy_id           BIGINT          NOT NULL    REFERENCES auditai.policies(policy_id),
    ingestion_run_id    BIGINT          NOT NULL    REFERENCES auditai.ingestion_runs(run_id),

    check_date          DATE            NOT NULL,   -- expected payroll report date
    days_since_due      INT             NOT NULL,   -- as of the ingestion run date
    notice_instance     SMALLINT        NOT NULL DEFAULT 0, -- 0 = first, 1 = second, etc.
    payroll_vendor      TEXT            NULL,
    sprs_enabled        BOOLEAN         NOT NULL DEFAULT FALSE,
    payment_cycle       TEXT            NULL,        -- "Semi-monthly", "Monthly", etc.

    -- Set by the ingestion worker if a subsequent run shows payroll was received
    resolved_at         TIMESTAMPTZ     NULL,

    created_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),

    CONSTRAINT uq_mp_policy_checkdate_run UNIQUE (policy_id, check_date, ingestion_run_id),
    CONSTRAINT chk_days_nonneg CHECK (days_since_due >= 0)
);

COMMENT ON TABLE  auditai.missing_payroll             IS 'Late or missing payroll report events. Source: Missing PR sheet.';
COMMENT ON COLUMN auditai.missing_payroll.resolved_at IS 'Set when a subsequent ingestion run shows the payroll was eventually received';

-- =============================================================================
-- SUPPLEMENTARY TABLES
-- =============================================================================

-- ---------------------------------------------------------------------------
-- TABLE: policy_annotations
-- Auditor notes attached to a policy; supports the AI Analysis + review workflow
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.policy_annotations (
    annotation_id   BIGSERIAL       PRIMARY KEY,
    policy_id       BIGINT          NOT NULL    REFERENCES auditai.policies(policy_id),
    created_by      UUID            NOT NULL    REFERENCES auditai.users(user_id),
    body            TEXT            NOT NULL,
    annotation_type TEXT            NOT NULL DEFAULT 'note'
                    CHECK (annotation_type IN ('note', 'flag', 'resolution', 'ai_narrative')),
    is_ai_generated BOOLEAN         NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT now(),
    deleted_at      TIMESTAMPTZ     NULL
);

SELECT auditai.attach_updated_at_trigger('policy_annotations');

COMMENT ON TABLE auditai.policy_annotations IS 'Auditor and AI-generated notes per policy; annotation_type = ai_narrative for AI Analysis tab content';

-- ---------------------------------------------------------------------------
-- TABLE: carrier_settings
-- Per-carrier configurable thresholds (e.g. the 30% variance threshold)
-- ---------------------------------------------------------------------------

CREATE TABLE auditai.carrier_settings (
    setting_id          BIGSERIAL       PRIMARY KEY,
    carrier_id          BIGINT          NOT NULL    REFERENCES auditai.carriers(carrier_id),
    setting_key         TEXT            NOT NULL,   -- e.g. 'variance_threshold_pct'
    setting_value       TEXT            NOT NULL,   -- stored as text; cast in app layer
    description         TEXT            NULL,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),

    CONSTRAINT uq_carrier_setting UNIQUE (carrier_id, setting_key)
);

SELECT auditai.attach_updated_at_trigger('carrier_settings');

-- Seed default threshold
INSERT INTO auditai.carrier_settings (carrier_id, setting_key, setting_value, description)
SELECT
    c.carrier_id,
    'variance_threshold_pct',
    '0.30',
    'Premium variance threshold (as decimal ratio) above which a policy is flagged High risk'
FROM auditai.carriers c
ON CONFLICT DO NOTHING;

COMMENT ON TABLE auditai.carrier_settings IS 'Configurable per-carrier settings; variance_threshold_pct drives risk_level computation';

-- =============================================================================
-- ██╗███╗   ██╗██████╗ ███████╗██╗  ██╗███████╗███████╗
-- ██║████╗  ██║██╔══██╗██╔════╝╚██╗██╔╝██╔════╝██╔════╝
-- ██║██╔██╗ ██║██║  ██║█████╗   ╚███╔╝ █████╗  ███████╗
-- ██║██║╚██╗██║██║  ██║██╔══╝   ██╔██╗ ██╔══╝  ╚════██║
-- ██║██║ ╚████║██████╔╝███████╗██╔╝ ██╗███████╗███████║
-- ╚═╝╚═╝  ╚═══╝╚═════╝ ╚══════╝╚═╝  ╚═╝╚══════╝╚══════╝
-- =============================================================================

-- ── carriers ────────────────────────────────────────────────────────────────
CREATE INDEX idx_carriers_active
    ON auditai.carriers(carrier_id)
    WHERE deleted_at IS NULL;

-- ── policyholders ────────────────────────────────────────────────────────────
-- Trigram index for fuzzy name search (powers the global search bar)
CREATE INDEX idx_policyholders_legal_name_trgm
    ON auditai.policyholders USING GIN (legal_name gin_trgm_ops);

CREATE INDEX idx_policyholders_dba_name_trgm
    ON auditai.policyholders USING GIN (dba_name gin_trgm_ops);

-- ── policies ─────────────────────────────────────────────────────────────────
-- Natural key lookup (also backs search bar — exact match)
CREATE UNIQUE INDEX uidx_policy_number
    ON auditai.policies(policy_number);

-- Dashboard KPI aggregations and All Policies filter panel
CREATE INDEX idx_policies_carrier_status
    ON auditai.policies(carrier_id, policy_status)
    WHERE deleted_at IS NULL;

CREATE INDEX idx_policies_status_risk
    ON auditai.policies(policy_status, risk_level)
    WHERE deleted_at IS NULL;

-- State filter on All Policies page and state chart drill-down
CREATE INDEX idx_policies_primary_state
    ON auditai.policies(primary_state)
    WHERE deleted_at IS NULL AND primary_state IS NOT NULL;

-- Effective date range queries and sorting
CREATE INDEX idx_policies_effective_date
    ON auditai.policies(effective_date DESC)
    WHERE deleted_at IS NULL;

-- Policyholder FK for join queries
CREATE INDEX idx_policies_policyholder
    ON auditai.policies(policyholder_id);

-- ── ingestion_runs ────────────────────────────────────────────────────────────
-- "Latest complete run per file type" — used by every API endpoint
CREATE INDEX idx_ingestion_runs_type_date
    ON auditai.ingestion_runs(file_type, run_at DESC)
    WHERE status = 'complete';

CREATE INDEX idx_ingestion_runs_status
    ON auditai.ingestion_runs(status, run_at DESC);

-- ── premium_variance ──────────────────────────────────────────────────────────
-- Primary access pattern: policy detail page — get latest run data
CREATE INDEX idx_pv_policy_run
    ON auditai.premium_variance(policy_id, ingestion_run_id DESC);

-- Dashboard variance aggregations across all policies for a carrier
CREATE INDEX idx_pv_run
    ON auditai.premium_variance(ingestion_run_id);

-- ── payroll_variance_policy ───────────────────────────────────────────────────
CREATE INDEX idx_pvp_policy_run
    ON auditai.payroll_variance_policy(policy_id, ingestion_run_id DESC);

CREATE INDEX idx_pvp_run
    ON auditai.payroll_variance_policy(ingestion_run_id);

-- ── payroll_variance_class ────────────────────────────────────────────────────
-- Class Code Variance tab: policy + run → all class rows
CREATE INDEX idx_pvc_policy_run
    ON auditai.payroll_variance_class(policy_id, ingestion_run_id DESC);

-- State-level drill-down
CREATE INDEX idx_pvc_policy_state
    ON auditai.payroll_variance_class(policy_id, state_code);

-- Class code reference lookups
CREATE INDEX idx_pvc_class_code
    ON auditai.payroll_variance_class(class_code_id);

-- ── zero_payroll ──────────────────────────────────────────────────────────────
-- Payroll Reports tab — list all zero submissions for a policy by date
CREATE INDEX idx_zp_policy_date
    ON auditai.zero_payroll(policy_id, report_date DESC);

-- Count zero submissions per latest run (for dashboard risk calculation)
CREATE INDEX idx_zp_run
    ON auditai.zero_payroll(ingestion_run_id);

-- ── missing_payroll ───────────────────────────────────────────────────────────
-- Outstanding (unresolved) missing reports — partial index keeps it lean
CREATE INDEX idx_mp_policy_open
    ON auditai.missing_payroll(policy_id, check_date DESC)
    WHERE resolved_at IS NULL;

-- All missing reports for a policy including resolved (for history view)
CREATE INDEX idx_mp_policy_all
    ON auditai.missing_payroll(policy_id, check_date DESC);

-- Count open missing payrolls per run for risk level computation
CREATE INDEX idx_mp_run_open
    ON auditai.missing_payroll(ingestion_run_id)
    WHERE resolved_at IS NULL;

-- ── policy_annotations ────────────────────────────────────────────────────────
CREATE INDEX idx_annotations_policy
    ON auditai.policy_annotations(policy_id, created_at DESC)
    WHERE deleted_at IS NULL;

-- =============================================================================
-- ██████╗ ██╗      ███████╗
-- ██╔══██╗██║      ██╔════╝
-- ██████╔╝██║      ███████╗
-- ██╔══██╗██║      ╚════██║
-- ██║  ██║███████╗ ███████║
-- ╚═╝  ╚═╝╚══════╝ ╚══════╝
-- ROW LEVEL SECURITY
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Enable RLS on the policies table (anchor; cascades logically to fact tables
-- through policy_id JOINs enforced at the application layer)
-- ---------------------------------------------------------------------------

ALTER TABLE auditai.policies ENABLE ROW LEVEL SECURITY;

-- A session variable is set by FastAPI on every connection before any query:
--   SET LOCAL app.current_user_sub = '<keycloak_sub from JWT>';
--
-- Non-Admin users only see policies belonging to their carrier.
-- Admin users (carrier_id IS NULL on their users row) see all policies.

CREATE POLICY pol_carrier_isolation ON auditai.policies
    AS PERMISSIVE
    FOR ALL
    TO PUBLIC
    USING (
        -- Platform admins (carrier_id IS NULL) bypass the filter
        (
            SELECT role FROM auditai.users
            WHERE keycloak_sub = current_setting('app.current_user_sub', TRUE)
        ) = 'Admin'
        OR
        -- All other users see only their carrier's policies
        carrier_id = (
            SELECT carrier_id FROM auditai.users
            WHERE keycloak_sub = current_setting('app.current_user_sub', TRUE)
        )
    );

-- Soft-delete guard — never surface deleted policies regardless of role
CREATE POLICY pol_soft_delete_guard ON auditai.policies
    AS RESTRICTIVE
    FOR ALL
    TO PUBLIC
    USING (deleted_at IS NULL);

-- ---------------------------------------------------------------------------
-- Apply the same carrier isolation to users table
-- (users should not be able to enumerate other carriers' users)
-- ---------------------------------------------------------------------------

ALTER TABLE auditai.users ENABLE ROW LEVEL SECURITY;

CREATE POLICY pol_users_carrier_isolation ON auditai.users
    AS PERMISSIVE
    FOR ALL
    TO PUBLIC
    USING (
        (
            SELECT role FROM auditai.users u2
            WHERE u2.keycloak_sub = current_setting('app.current_user_sub', TRUE)
        ) = 'Admin'
        OR
        carrier_id = (
            SELECT carrier_id FROM auditai.users u2
            WHERE u2.keycloak_sub = current_setting('app.current_user_sub', TRUE)
        )
        OR
        -- Users can always see their own row
        keycloak_sub = current_setting('app.current_user_sub', TRUE)
    );

-- =============================================================================
-- ██╗   ██╗██╗███████╗██╗    ██╗███████╗
-- ██║   ██║██║██╔════╝██║    ██║██╔════╝
-- ██║   ██║██║█████╗  ██║ █╗ ██║███████╗
-- ╚██╗ ██╔╝██║██╔══╝  ██║███╗██║╚════██║
--  ╚████╔╝ ██║███████╗╚███╔███╔╝███████║
--   ╚═══╝  ╚═╝╚══════╝ ╚══╝╚══╝ ╚══════╝
-- CONVENIENCE VIEWS (always filter soft-deleted rows)
-- =============================================================================

-- Active policies with policyholder name and carrier name denormalized
-- (used by the All Policies page and dashboard aggregations)
CREATE OR REPLACE VIEW auditai.v_policies AS
SELECT
    p.policy_id,
    p.policy_number,
    p.policy_status,
    p.risk_level,
    p.effective_date,
    p.expiration_date,
    p.cancellation_date,
    p.premium_written,
    p.payment_frequency,
    p.multi_state,
    p.primary_state,
    p.payrolls_expected,
    p.sprs_enabled,
    p.created_at,
    p.updated_at,
    -- Policyholder
    ph.legal_name       AS policyholder_name,
    ph.dba_name         AS policyholder_dba,
    ph.owner_included,
    -- Carrier
    c.carrier_name,
    c.carrier_code,
    c.carrier_id,
    -- Agency
    a.agency_name
FROM auditai.policies p
JOIN auditai.policyholders ph USING (policyholder_id)
JOIN auditai.carriers       c  USING (carrier_id)
LEFT JOIN auditai.agencies  a  USING (agency_id)
WHERE p.deleted_at IS NULL;

COMMENT ON VIEW auditai.v_policies IS 'Active policies with denormalized names; RLS on base table applies automatically';

-- Latest premium variance per policy (most recent complete ingestion run)
CREATE OR REPLACE VIEW auditai.v_premium_variance_latest AS
SELECT DISTINCT ON (pv.policy_id)
    pv.*
FROM auditai.premium_variance pv
JOIN auditai.ingestion_runs ir ON ir.run_id = pv.ingestion_run_id
WHERE ir.status = 'complete'
ORDER BY pv.policy_id, ir.run_at DESC;

COMMENT ON VIEW auditai.v_premium_variance_latest IS 'Most recent complete ingestion snapshot per policy for the Premium Variance tab';

-- Latest payroll variance (policy level) per policy
CREATE OR REPLACE VIEW auditai.v_payroll_variance_policy_latest AS
SELECT DISTINCT ON (pvp.policy_id)
    pvp.*
FROM auditai.payroll_variance_policy pvp
JOIN auditai.ingestion_runs ir ON ir.run_id = pvp.ingestion_run_id
WHERE ir.status = 'complete'
ORDER BY pvp.policy_id, ir.run_at DESC;

-- Dashboard summary view — joins all latest snapshots onto policies
-- Used by the FastAPI /dashboard endpoint to hydrate all four KPI cards
CREATE OR REPLACE VIEW auditai.v_dashboard_summary AS
SELECT
    p.carrier_id,
    COUNT(*)                                            AS total_policies,
    COUNT(*) FILTER (WHERE p.policy_status = 'Active') AS active_count,
    COUNT(*) FILTER (WHERE p.risk_level    = 'High')   AS high_risk_count,
    COUNT(*) FILTER (WHERE p.risk_level    = 'Medium') AS medium_risk_count,
    COUNT(*) FILTER (WHERE p.risk_level    = 'Low')    AS low_risk_count,
    SUM(p.premium_written)                              AS total_premium_written,
    SUM(pv.actual_premium)                              AS total_actual_premium,
    SUM(pv.est_premium_end)                             AS total_est_premium_end,
    SUM(pv.variance_amount)                             AS total_variance_amount
FROM auditai.v_policies p
LEFT JOIN auditai.v_premium_variance_latest pv USING (policy_id)
GROUP BY p.carrier_id;

COMMENT ON VIEW auditai.v_dashboard_summary IS 'Dashboard KPI aggregations per carrier; cached in Redis at dashboard:carrier:{id}:kpis';

-- =============================================================================
-- ███████╗██╗   ██╗███╗   ██╗ ██████╗████████╗██╗ ██████╗ ███╗   ██╗███████╗
-- ██╔════╝██║   ██║████╗  ██║██╔════╝╚══██╔══╝██║██╔═══██╗████╗  ██║██╔════╝
-- █████╗  ██║   ██║██╔██╗ ██║██║        ██║   ██║██║   ██║██╔██╗ ██║███████╗
-- ██╔══╝  ██║   ██║██║╚██╗██║██║        ██║   ██║██║   ██║██║╚██╗██║╚════██║
-- ██║     ╚██████╔╝██║ ╚████║╚██████╗   ██║   ██║╚██████╔╝██║ ╚████║███████║
-- ╚═╝      ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝   ╚═╝   ╚═╝ ╚═════╝ ╚═╝  ╚═══╝╚══════╝
-- UTILITY FUNCTIONS USED BY THE INGESTION PIPELINE
-- =============================================================================

-- ---------------------------------------------------------------------------
-- FUNCTION: excel_serial_to_date
-- Converts Excel date serial numbers (e.g. 45901) to PostgreSQL DATE.
-- Excel epoch: December 30, 1899 (accounting for the 1900 leap year bug).
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION auditai.excel_serial_to_date(serial NUMERIC)
RETURNS DATE LANGUAGE sql IMMUTABLE STRICT AS $$
    SELECT (DATE '1899-12-30' + serial::INTEGER)::DATE;
$$;

COMMENT ON FUNCTION auditai.excel_serial_to_date IS
    'Converts Excel date serial numbers to DATE. The source SmartPay sheets store dates as serials (e.g. 45901 = 2025-09-01).';

-- ---------------------------------------------------------------------------
-- FUNCTION: safe_numeric_pct
-- Converts a "pct" column from SmartPay text (e.g. "147.46 %", "NA", "0 %")
-- to a NUMERIC ratio (e.g. 1.4746) or NULL.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION auditai.safe_numeric_pct(raw TEXT)
RETURNS NUMERIC LANGUAGE plpgsql IMMUTABLE AS $$
DECLARE
    cleaned TEXT;
    val     NUMERIC;
BEGIN
    IF raw IS NULL OR upper(trim(raw)) IN ('NA', 'N/A', '') THEN
        RETURN NULL;
    END IF;
    -- Strip percent sign and whitespace
    cleaned := regexp_replace(trim(raw), '\s*%\s*$', '');
    BEGIN
        val := cleaned::NUMERIC;
    EXCEPTION WHEN others THEN
        RETURN NULL;
    END;
    -- Convert percentage (e.g. 147.46) to ratio (1.4746)
    RETURN val / 100.0;
END;
$$;

COMMENT ON FUNCTION auditai.safe_numeric_pct IS
    'Safely parses SmartPay percentage strings ("147.46 %", "NA", "0 %") into decimal ratios. Returns NULL for NA values.';

-- ---------------------------------------------------------------------------
-- FUNCTION: compute_risk_level
-- Recalculates and stores risk_level on policies after each ingestion run.
-- Call: SELECT auditai.compute_risk_level(carrier_id, ingestion_run_id)
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION auditai.compute_risk_level(
    p_carrier_id        BIGINT,
    p_ingestion_run_id  BIGINT
)
RETURNS INT   -- returns the number of policies updated
LANGUAGE plpgsql AS $$
DECLARE
    threshold NUMERIC;
    updated   INT;
BEGIN
    -- Fetch this carrier's configured threshold (default 30%)
    SELECT setting_value::NUMERIC INTO threshold
    FROM auditai.carrier_settings
    WHERE carrier_id = p_carrier_id
      AND setting_key = 'variance_threshold_pct';

    threshold := COALESCE(threshold, 0.30);

    WITH latest_pv AS (
        SELECT policy_id, ABS(variance_pct - 1) AS abs_var_pct
        FROM auditai.v_premium_variance_latest
    ),
    open_missing AS (
        SELECT policy_id, COUNT(*) AS missing_count
        FROM auditai.missing_payroll
        WHERE ingestion_run_id = p_ingestion_run_id
          AND resolved_at IS NULL
        GROUP BY policy_id
    ),
    risk_calc AS (
        SELECT
            p.policy_id,
            CASE
                WHEN pv.abs_var_pct > threshold AND COALESCE(om.missing_count, 0) > 0
                    THEN 'High'
                WHEN pv.abs_var_pct > threshold OR COALESCE(om.missing_count, 0) > 0
                    THEN 'Medium'
                ELSE 'Low'
            END AS new_risk_level
        FROM auditai.policies p
        LEFT JOIN latest_pv   pv ON pv.policy_id = p.policy_id
        LEFT JOIN open_missing om ON om.policy_id = p.policy_id
        WHERE p.carrier_id = p_carrier_id
          AND p.deleted_at IS NULL
    )
    UPDATE auditai.policies p
    SET    risk_level = rc.new_risk_level
    FROM   risk_calc rc
    WHERE  p.policy_id = rc.policy_id
      AND  p.risk_level IS DISTINCT FROM rc.new_risk_level;

    GET DIAGNOSTICS updated = ROW_COUNT;
    RETURN updated;
END;
$$;

COMMENT ON FUNCTION auditai.compute_risk_level IS
    'Recomputes risk_level for all policies of a carrier after an ingestion run. High = abs variance > threshold AND missing payrolls; Medium = either; Low = neither.';

-- =============================================================================
-- COMMIT
-- =============================================================================

COMMIT;

-- =============================================================================
-- POST-COMMIT: verify object counts (run manually to confirm clean install)
-- =============================================================================
-- SELECT schemaname, tablename  FROM pg_tables  WHERE schemaname = 'auditai' ORDER BY 1,2;
-- SELECT schemaname, viewname   FROM pg_views   WHERE schemaname = 'auditai' ORDER BY 1,2;
-- SELECT schemaname, indexname  FROM pg_indexes WHERE schemaname = 'auditai' ORDER BY 1,2;
-- SELECT routine_name           FROM information_schema.routines
--   WHERE routine_schema = 'auditai' ORDER BY 1;
