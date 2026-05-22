-- Resume Builder Migration
-- Creates the resume_builders table and resume-exports storage bucket

-- Create resume_builders table
CREATE TABLE IF NOT EXISTS resume_builders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    resume_json JSONB DEFAULT '{}',
    selected_template_id TEXT DEFAULT 'ats_classic',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for fast user lookup
CREATE INDEX IF NOT EXISTS idx_resume_builders_user_id ON resume_builders(user_id);

-- Auto-update updated_at trigger
CREATE OR REPLACE FUNCTION update_resume_builders_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_resume_builders_updated_at
    BEFORE UPDATE ON resume_builders
    FOR EACH ROW
    EXECUTE FUNCTION update_resume_builders_updated_at();

-- Create storage bucket for PDF exports (Supabase Storage)
-- NOTE: Run this in Supabase Dashboard > Storage > Create Bucket
-- Bucket name: resume-exports
-- Public: false (authenticated access only)

-- RLS policies for resume_builders
ALTER TABLE resume_builders ENABLE ROW LEVEL SECURITY;

-- Users can only access their own resume data
CREATE POLICY "Users can view own resume" ON resume_builders
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own resume" ON resume_builders
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own resume" ON resume_builders
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own resume" ON resume_builders
    FOR DELETE USING (auth.uid() = user_id);
