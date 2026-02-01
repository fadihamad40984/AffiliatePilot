-- ===============================================
-- FRESH INSTALL - Phase 1 Discovery Tables
-- ===============================================
-- Instructions:
-- 1. Go to Supabase Dashboard → SQL Editor
-- 2. Delete old tables first (if they exist):
--    DROP TABLE IF EXISTS run_scrapes CASCADE;
--    DROP TABLE IF EXISTS run_channels CASCADE;
--    DROP TABLE IF EXISTS runs CASCADE;
-- 3. Then run this entire script
-- ===============================================

-- Table 1: runs
-- Tracks each discovery run (search query execution)
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    niche TEXT NOT NULL,
    max_channels INTEGER DEFAULT 50,
    status TEXT DEFAULT 'pending',
    total_channels_found INTEGER DEFAULT 0,
    total_channels_scraped INTEGER DEFAULT 0,
    total_contacts INTEGER DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_runs_status ON runs (status);
CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs (created_at);

-- Table 2: run_channels
-- Stores discovered YouTube channels for each run
CREATE TABLE IF NOT EXISTS run_channels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    channel_id TEXT NOT NULL,
    channel_title TEXT,
    subscriber_count BIGINT,
    view_count BIGINT,
    video_count INTEGER,
    website_url TEXT,
    custom_url TEXT,
    thumbnail_url TEXT,
    channel_description TEXT,
    published_at TIMESTAMP,
    discovered_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(run_id, channel_id)
);

CREATE INDEX IF NOT EXISTS idx_run_channels_run_id ON run_channels (run_id);
CREATE INDEX IF NOT EXISTS idx_run_channels_channel_id ON run_channels (channel_id);

-- Table 3: run_scrapes
-- Stores contact extraction results (emails, phones, etc.)
CREATE TABLE IF NOT EXISTS run_scrapes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    channel_id TEXT NOT NULL,
    website_url TEXT,
    owner_first_name TEXT,
    owner_last_name TEXT,
    owner_email TEXT,
    owner_phone TEXT,
    scraped_text TEXT,
    scrape_status TEXT DEFAULT 'success',
    scrape_error TEXT,
    scraped_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_run_scrapes_run_id ON run_scrapes (run_id);
CREATE INDEX IF NOT EXISTS idx_run_scrapes_channel_id ON run_scrapes (channel_id);
CREATE INDEX IF NOT EXISTS idx_run_scrapes_email ON run_scrapes (owner_email);

-- ===============================================
-- Verification Queries (run these after to check):
-- ===============================================
-- SELECT COUNT(*) FROM runs;
-- SELECT COUNT(*) FROM run_channels;
-- SELECT COUNT(*) FROM run_scrapes;
