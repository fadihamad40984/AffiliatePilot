-- =====================================================
-- Affiliate Pilot - Production Database Schema
-- =====================================================
-- Version: 2.0
-- Date: 2026-02-06
-- Description: Complete schema for YouTube influencer discovery pipeline
-- =====================================================

-- Drop existing tables if they exist (for clean install)
DROP TABLE IF EXISTS run_scrapes CASCADE;
DROP TABLE IF EXISTS run_channels CASCADE;
DROP TABLE IF EXISTS runs CASCADE;

-- =====================================================
-- TABLE: runs
-- Purpose: Track discovery runs/campaigns
-- =====================================================
CREATE TABLE runs (
    id TEXT PRIMARY KEY,
    niche TEXT NOT NULL,
    max_channels INTEGER DEFAULT 100,
    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    total_channels_found INTEGER DEFAULT 0,
    total_channels_scraped INTEGER DEFAULT 0,
    total_contacts INTEGER DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Indexes for runs table
CREATE INDEX idx_runs_status ON runs(status);
CREATE INDEX idx_runs_created_at ON runs(created_at DESC);
CREATE INDEX idx_runs_niche ON runs(niche);

-- =====================================================
-- TABLE: run_channels
-- Purpose: Store discovered YouTube channels
-- =====================================================
CREATE TABLE run_channels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    channel_id TEXT NOT NULL,
    channel_title TEXT,
    subscriber_count BIGINT DEFAULT 0,
    view_count BIGINT DEFAULT 0,
    video_count INTEGER DEFAULT 0,
    website_url TEXT,
    custom_url TEXT,
    thumbnail_url TEXT,
    channel_description TEXT,
    published_at TIMESTAMP WITH TIME ZONE,
    
    -- New fields for email extraction from YouTube
    youtube_email TEXT,
    youtube_first_name TEXT,
    
    discovered_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Ensure no duplicate channels per run
    UNIQUE(run_id, channel_id)
);

-- Indexes for run_channels table
CREATE INDEX idx_run_channels_run_id ON run_channels(run_id);
CREATE INDEX idx_run_channels_channel_id ON run_channels(channel_id);
CREATE INDEX idx_run_channels_discovered_at ON run_channels(discovered_at DESC);
CREATE INDEX idx_run_channels_subscribers ON run_channels(subscriber_count DESC);
CREATE INDEX idx_run_channels_youtube_email ON run_channels(youtube_email) WHERE youtube_email IS NOT NULL;

-- =====================================================
-- TABLE: run_scrapes
-- Purpose: Store scraped contact information from websites
-- =====================================================
CREATE TABLE run_scrapes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    channel_id TEXT NOT NULL,
    
    -- Website scraping
    website_url TEXT,
    
    -- Contact information
    owner_first_name TEXT,
    owner_last_name TEXT,
    owner_email TEXT,
    owner_phone TEXT,
    business_name TEXT,
    
    -- Scraping metadata
    scraped_text TEXT,
    scrape_status TEXT DEFAULT 'success' CHECK (scrape_status IN ('success', 'failed', 'no_email')),
    scrape_error TEXT,
    scrape_source TEXT DEFAULT 'website_scrape' CHECK (scrape_source IN ('website_scrape', 'youtube_description')),
    
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Allow multiple scrape attempts per channel/run
    UNIQUE(run_id, channel_id)
);

-- Indexes for run_scrapes table
CREATE INDEX idx_run_scrapes_run_id ON run_scrapes(run_id);
CREATE INDEX idx_run_scrapes_channel_id ON run_scrapes(channel_id);
CREATE INDEX idx_run_scrapes_email ON run_scrapes(owner_email) WHERE owner_email IS NOT NULL;
CREATE INDEX idx_run_scrapes_scraped_at ON run_scrapes(scraped_at DESC);
CREATE INDEX idx_run_scrapes_source ON run_scrapes(scrape_source);

-- =====================================================
-- VIEWS (Optional - for easier queries)
-- =====================================================

-- View: All channels with their contact info
CREATE OR REPLACE VIEW v_channels_with_contacts AS
SELECT 
    rc.id,
    rc.run_id,
    rc.channel_id,
    rc.channel_title,
    rc.subscriber_count,
    rc.view_count,
    rc.website_url,
    rc.custom_url,
    rc.youtube_email,
    rc.youtube_first_name,
    rs.owner_email AS scraped_email,
    rs.owner_first_name AS scraped_first_name,
    rs.owner_phone,
    rs.business_name,
    rs.scrape_source,
    COALESCE(rc.youtube_email, rs.owner_email) AS final_email,
    COALESCE(rc.youtube_first_name, rs.owner_first_name) AS final_first_name,
    CASE 
        WHEN rc.youtube_email IS NOT NULL OR rs.owner_email IS NOT NULL THEN TRUE 
        ELSE FALSE 
    END AS has_contact,
    rc.discovered_at,
    rs.scraped_at
FROM run_channels rc
LEFT JOIN run_scrapes rs ON rc.run_id = rs.run_id AND rc.channel_id = rs.channel_id;

-- =====================================================
-- FUNCTIONS (Optional - useful utilities)
-- =====================================================

-- Function: Get run statistics
CREATE OR REPLACE FUNCTION get_run_stats(run_id_param TEXT)
RETURNS TABLE (
    total_channels BIGINT,
    channels_with_email BIGINT,
    youtube_emails BIGINT,
    website_emails BIGINT,
    success_rate NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(DISTINCT rc.channel_id)::BIGINT AS total_channels,
        COUNT(DISTINCT CASE WHEN (rc.youtube_email IS NOT NULL OR rs.owner_email IS NOT NULL) THEN rc.channel_id END)::BIGINT AS channels_with_email,
        COUNT(DISTINCT CASE WHEN rc.youtube_email IS NOT NULL THEN rc.channel_id END)::BIGINT AS youtube_emails,
        COUNT(DISTINCT CASE WHEN rs.owner_email IS NOT NULL AND rc.youtube_email IS NULL THEN rc.channel_id END)::BIGINT AS website_emails,
        ROUND(
            COUNT(DISTINCT CASE WHEN (rc.youtube_email IS NOT NULL OR rs.owner_email IS NOT NULL) THEN rc.channel_id END)::NUMERIC 
            / NULLIF(COUNT(DISTINCT rc.channel_id)::NUMERIC, 0) * 100, 
            2
        ) AS success_rate
    FROM run_channels rc
    LEFT JOIN run_scrapes rs ON rc.run_id = rs.run_id AND rc.channel_id = rs.channel_id
    WHERE rc.run_id = run_id_param;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- ROW LEVEL SECURITY (Optional - if needed)
-- =====================================================
-- Uncomment these if you want to enable RLS for multi-tenant setup

-- ALTER TABLE runs ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE run_channels ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE run_scrapes ENABLE ROW LEVEL SECURITY;

-- Example policy (adjust based on your auth setup):
-- CREATE POLICY "Users can view their own runs" ON runs
--     FOR SELECT USING (auth.uid() = user_id);

-- =====================================================
-- SAMPLE DATA (Optional - for testing)
-- =====================================================
-- Uncomment to insert test data

-- INSERT INTO runs (id, niche, status, total_channels_found, total_contacts)
-- VALUES ('test_run_001', 'business coach', 'completed', 50, 12);

-- =====================================================
-- VERIFICATION QUERIES
-- =====================================================
-- Run these after setup to verify everything is working:

-- Check tables exist
-- SELECT table_name FROM information_schema.tables 
-- WHERE table_schema = 'public' 
-- ORDER BY table_name;

-- Check indexes
-- SELECT indexname, tablename FROM pg_indexes 
-- WHERE schemaname = 'public' 
-- ORDER BY tablename, indexname;

-- =====================================================
-- MAINTENANCE QUERIES
-- =====================================================

-- Delete old test runs (older than 30 days)
-- DELETE FROM runs WHERE status = 'completed' AND completed_at < NOW() - INTERVAL '30 days';

-- Get database size
-- SELECT pg_size_pretty(pg_database_size(current_database()));

-- =====================================================
-- BACKUP RECOMMENDATION
-- =====================================================
-- Set up automatic backups in Supabase:
-- 1. Go to Settings → Database
-- 2. Enable Point-in-Time Recovery (PITR) for production
-- 3. Set retention period to at least 7 days

-- =====================================================
-- END OF SCHEMA
-- =====================================================
