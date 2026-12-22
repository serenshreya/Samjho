-- Samjho PostgreSQL + pgvector initial migration (idempotent job queue & source-grounded chunks)
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS sources (
    id              VARCHAR(36) PRIMARY KEY,
    owner_id        VARCHAR(64) NOT NULL DEFAULT 'public',
    storage_key     TEXT,
    source_type     VARCHAR(32) NOT NULL,
    canonical_url   TEXT NOT NULL,
    external_id     VARCHAR(128),
    title           TEXT NOT NULL,
    author          TEXT,
    duration_seconds INTEGER,
    license         VARCHAR(128) NOT NULL DEFAULT 'unknown',
    attribution     TEXT NOT NULL DEFAULT '',
    fetched_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    content_hash    VARCHAR(64) NOT NULL,
    quality_score   INTEGER NOT NULL DEFAULT 0 CHECK (quality_score BETWEEN 0 AND 100),
    metadata_json   JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_sources_canonical_url ON sources (canonical_url);
CREATE INDEX IF NOT EXISTS idx_sources_content_hash ON sources (content_hash);

CREATE TABLE IF NOT EXISTS source_chunks (
    id              VARCHAR(36) PRIMARY KEY,
    source_id       VARCHAR(36) NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    chunk_index     INTEGER NOT NULL CHECK (chunk_index >= 0),
    text            TEXT NOT NULL,
    start_sec       DOUBLE PRECISION CHECK (start_sec IS NULL OR start_sec >= 0),
    end_sec         DOUBLE PRECISION CHECK (end_sec IS NULL OR end_sec >= 0),
    page_num        INTEGER CHECK (page_num IS NULL OR page_num >= 1),
    license         VARCHAR(128) NOT NULL,
    fetched_at      TIMESTAMPTZ NOT NULL,
    token_count     INTEGER NOT NULL DEFAULT 0,
    embedding       vector(768),
    UNIQUE (source_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_source_chunks_source_id ON source_chunks (source_id);
CREATE INDEX IF NOT EXISTS idx_source_chunks_embedding_hnsw
    ON source_chunks USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS jobs (
    id                  VARCHAR(36) PRIMARY KEY,
    owner_id            VARCHAR(64) NOT NULL DEFAULT 'public',
    idempotency_key     VARCHAR(64) NOT NULL UNIQUE,
    source_id           VARCHAR(36) REFERENCES sources(id) ON DELETE SET NULL,
    canonical_url       TEXT NOT NULL,
    source_type         VARCHAR(32) NOT NULL,
    output_profile      VARCHAR(64) NOT NULL DEFAULT 'standard',
    language            VARCHAR(32) NOT NULL DEFAULT 'hinglish',
    note_style          VARCHAR(32) NOT NULL DEFAULT 'feynman',
    prompt_version      VARCHAR(32) NOT NULL DEFAULT 'v1.0.0',
    status              VARCHAR(32) NOT NULL,
    progress_pct        INTEGER NOT NULL DEFAULT 0 CHECK (progress_pct BETWEEN 0 AND 100),
    stage_message       TEXT NOT NULL DEFAULT '',
    error_code          VARCHAR(64),
    error_message       TEXT,
    error_hint          TEXT,
    retryable           BOOLEAN NOT NULL DEFAULT FALSE,
    attempts            INTEGER NOT NULL DEFAULT 0,
    max_attempts        INTEGER NOT NULL DEFAULT 3,
    next_retry_at       TIMESTAMPTZ,
    lease_owner         VARCHAR(128),
    lease_expires_at    TIMESTAMPTZ,
    heartbeat_at        TIMESTAMPTZ,
    deadline_at         TIMESTAMPTZ,
    dead_lettered       BOOLEAN NOT NULL DEFAULT FALSE,
    dead_letter_reason  TEXT,
    result_json         JSONB,
    cache_hit           BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs (status);
CREATE INDEX IF NOT EXISTS idx_jobs_lease_expires ON jobs (lease_expires_at);

CREATE TABLE IF NOT EXISTS job_events (
    id              BIGSERIAL PRIMARY KEY,
    job_id          VARCHAR(36) NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    seq             INTEGER NOT NULL,
    status          VARCHAR(32) NOT NULL,
    progress_pct    INTEGER NOT NULL,
    message         TEXT NOT NULL,
    error_code      VARCHAR(64),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (job_id, seq)
);

CREATE INDEX IF NOT EXISTS idx_job_events_job_seq ON job_events (job_id, seq);

CREATE TABLE IF NOT EXISTS public_source_cache (
    cache_key       VARCHAR(64) PRIMARY KEY,
    canonical_url   TEXT NOT NULL,
    source_type     VARCHAR(32) NOT NULL,
    output_profile  VARCHAR(64) NOT NULL,
    language        VARCHAR(32) NOT NULL,
    prompt_version  VARCHAR(32) NOT NULL,
    source_id       VARCHAR(36) NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    license         VARCHAR(128) NOT NULL,
    result_json     JSONB NOT NULL,
    fetched_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at      TIMESTAMPTZ NOT NULL
);
