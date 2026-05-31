CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ─── videos ───────────────────────────────────────────────────────────────────
-- Primary key: video_id (bukan id) karena seluruh kode aplikasi memakai nama ini.
CREATE TABLE IF NOT EXISTS videos (
    video_id          UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    original_filename VARCHAR      NOT NULL,
    stored_filename   VARCHAR      NOT NULL,
    content_type      VARCHAR,
    file_path         TEXT         NOT NULL,
    size_bytes        BIGINT,
    sha256            VARCHAR      NOT NULL UNIQUE,
    cid               VARCHAR      UNIQUE,
    ipfs_gateway_url  TEXT,

    -- Status operasional pipeline (dibutuhkan oleh kode deteksi & review)
    status            VARCHAR      NOT NULL DEFAULT 'uploaded',
    detection_status  VARCHAR      NOT NULL DEFAULT 'not_started',
    detection_label   VARCHAR,
    detection_score   NUMERIC(5,4),
    detection_message TEXT,
    review_status     VARCHAR      NOT NULL DEFAULT 'pending',
    review_decision   VARCHAR,
    reviewer_notes    TEXT,
    blockchain_status VARCHAR      NOT NULL DEFAULT 'not_submitted',

    created_at        TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_videos_cid    ON videos (cid);
CREATE INDEX IF NOT EXISTS idx_videos_sha256 ON videos (sha256);

-- ─── detection_results ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS detection_results (
    id          UUID      PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id    UUID      NOT NULL REFERENCES videos (video_id) ON DELETE CASCADE,
    label       VARCHAR   NOT NULL,
    confidence  FLOAT     NOT NULL,
    method      VARCHAR   NOT NULL DEFAULT 'dummy_detector_v1',
    explanation TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_detection_results_video_id ON detection_results (video_id);

-- ─── reviews ─────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS reviews (
    id                UUID      PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id          UUID      NOT NULL REFERENCES videos (video_id) ON DELETE CASCADE,
    reviewer_decision VARCHAR   NOT NULL,
    reviewer_note     TEXT,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_reviews_video_id ON reviews (video_id);

-- ─── blockchain_records ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS blockchain_records (
    id                       UUID      PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id                 UUID      NOT NULL REFERENCES videos (video_id) ON DELETE CASCADE,
    metadata_json            JSONB     NOT NULL,
    transaction_signature    VARCHAR   UNIQUE,
    transaction_fee_lamports BIGINT,
    explorer_url             TEXT,
    status                   VARCHAR   NOT NULL DEFAULT 'pending',
    error_message            TEXT,
    submitted_at             TIMESTAMP,
    created_at               TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_blockchain_records_video_id ON blockchain_records (video_id);
