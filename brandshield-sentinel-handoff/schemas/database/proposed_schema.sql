-- ============================================================================
-- BrandShield Sentinel v1.4 — PROPOSED APPLICATION SCHEMA (PostgreSQL 15+)
-- STATUS: PROPOSED DESIGN (NOT YET IMPLEMENTED IN PRODUCTION MIGRATIONS)
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE brand_profiles (
    brand_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_name TEXT NOT NULL UNIQUE,
    aliases_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    official_domains_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE kit_clusters (
    kit_bucket BIGINT PRIMARY KEY,
    simhash_hex VARCHAR(16) NOT NULL,
    is_benign_template BOOLEAN NOT NULL DEFAULT FALSE,
    site_count_30d INTEGER NOT NULL DEFAULT 1,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE url_alerts (
    alert_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    url TEXT NOT NULL,
    apex_domain TEXT NOT NULL,
    is_cloud_host BOOLEAN NOT NULL DEFAULT FALSE,
    p1_url_score DOUBLE PRECISION NOT NULL,
    p2_html_score DOUBLE PRECISION,
    verdict VARCHAR(32) NOT NULL CHECK (verdict IN ('AUTO_BENIGN', 'AUTO_PHISH', 'DEFER_SOC', 'FETCH_FAILED')),
    kit_bucket BIGINT REFERENCES kit_clusters(kit_bucket),
    predicted_brand_id UUID REFERENCES brand_profiles(brand_id),
    brand_confidence DOUBLE PRECISION,
    html_sha256 VARCHAR(64),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_url_alerts_apex ON url_alerts (apex_domain);
CREATE INDEX idx_url_alerts_verdict_time ON url_alerts (verdict, ingested_at DESC);
CREATE INDEX idx_url_alerts_kit ON url_alerts (kit_bucket);

CREATE TABLE takedown_packets (
    packet_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_id UUID NOT NULL REFERENCES url_alerts(alert_id) ON DELETE CASCADE,
    channel_type VARCHAR(32) NOT NULL CHECK (channel_type IN ('VNNIC', 'REGISTRAR', 'HOSTING', 'GOOGLE_WEB_RISK')),
    evidence_json JSONB NOT NULL,
    approval_status VARCHAR(32) NOT NULL DEFAULT 'PENDING_HUMAN_REVIEW'
        CHECK (approval_status IN ('PENDING_HUMAN_REVIEW', 'APPROVED_SENT', 'REJECTED_FP')),
    approved_by TEXT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE soc_decision_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_id UUID NOT NULL REFERENCES url_alerts(alert_id) ON DELETE CASCADE,
    analyst_id TEXT NOT NULL,
    ground_truth_label VARCHAR(16) NOT NULL CHECK (ground_truth_label IN ('phish', 'benign')),
    is_random_audit BOOLEAN NOT NULL DEFAULT FALSE,
    decided_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_soc_logs_decided_at ON soc_decision_logs (decided_at DESC);
