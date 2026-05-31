CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS videos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    original_filename TEXT NOT NULL,
    content_type TEXT,
    file_size BIGINT,

    sha256_hash TEXT NOT NULL UNIQUE,
    ipfs_cid TEXT NOT NULL UNIQUE,

    detection_label TEXT NOT NULL DEFAULT 'pending',
    detection_score NUMERIC(5,4),
    detection_message TEXT,

    status TEXT NOT NULL DEFAULT 'uploaded',
    -- uploaded
    -- detected
    -- reviewed
    -- submitted_to_solana
    -- verified

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,

    reviewer_name TEXT,
    decision TEXT NOT NULL,
    -- real
    -- fake
    -- uncertain

    note TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS solana_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,

    solana_network TEXT NOT NULL DEFAULT 'devnet',
    transaction_signature TEXT NOT NULL UNIQUE,

    memo_payload JSONB NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS public_verification_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    query_type TEXT NOT NULL,
    -- cid
    -- sha256_hash
    -- transaction_signature

    query_value TEXT NOT NULL,

    result_status TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);