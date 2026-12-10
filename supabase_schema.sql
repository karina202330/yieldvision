-- ==============================================================================
-- YieldVision - Supabase PostgreSQL Schema, Indexes & RLS Setup
-- Project URL: https://pelorvbgtmjcrtsyjalj.supabase.co
-- Description: Sets up Predictions, Scenarios, and Datasets tables with
--              constraints, indexes, and Row Level Security (RLS).
--
-- IMPORTANT SECURITY NOTE:
--   - Authenticated users can only read/write/delete their own records
--     (where auth.uid() = user_id) plus read-only benchmark records (user_id IS NULL).
--   - Backend-controlled writes for anonymous/unauthenticated requests require
--     SUPABASE_SERVICE_ROLE_KEY in backend/.env (service_role bypasses RLS).
-- ==============================================================================

-- 1. Predictions Table
CREATE TABLE IF NOT EXISTS public.predictions (
    id TEXT PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    prediction_date TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    timestamp TEXT NOT NULL,
    crop TEXT NOT NULL,
    location TEXT NOT NULL,
    district TEXT,
    season TEXT NOT NULL,
    year INTEGER NOT NULL CHECK (year >= 1950 AND year <= 2100),
    predicted_yield DOUBLE PRECISION NOT NULL CHECK (predicted_yield >= 0),
    unit TEXT NOT NULL DEFAULT 'Quintal/Acre',
    confidence DOUBLE PRECISION NOT NULL CHECK (confidence >= 0 AND confidence <= 100),
    model_used TEXT NOT NULL,
    climate_state TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    inputs_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    model_outputs_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    feature_importance_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    insights_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'Active'
);

-- Ensure columns exist if table was created from an earlier version
ALTER TABLE public.predictions
    ADD COLUMN IF NOT EXISTS user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS prediction_date TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL;

-- Indexes for fast filtering, sorting & pagination
CREATE INDEX IF NOT EXISTS idx_predictions_crop_created
    ON public.predictions (crop, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_prediction_date
    ON public.predictions (prediction_date DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_location
    ON public.predictions (location);
CREATE INDEX IF NOT EXISTS idx_predictions_user_id
    ON public.predictions (user_id);

-- 2. Scenarios Table (What-If Simulations)
CREATE TABLE IF NOT EXISTS public.scenarios (
    id TEXT PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    prediction_id TEXT REFERENCES public.predictions(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    crop TEXT NOT NULL,
    predicted_yield DOUBLE PRECISION NOT NULL CHECK (predicted_yield >= 0),
    delta_yield DOUBLE PRECISION NOT NULL,
    delta_percent DOUBLE PRECISION NOT NULL,
    confidence DOUBLE PRECISION NOT NULL CHECK (confidence >= 0 AND confidence <= 100),
    risk_level TEXT NOT NULL,
    parameters_json JSONB NOT NULL DEFAULT '{}'::jsonb
);

ALTER TABLE public.scenarios
    ADD COLUMN IF NOT EXISTS user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_scenarios_prediction_id
    ON public.scenarios (prediction_id);
CREATE INDEX IF NOT EXISTS idx_scenarios_created_at
    ON public.scenarios (created_at DESC);

-- 3. Datasets Table (Agronomic Trials & Climate Metadata)
CREATE TABLE IF NOT EXISTS public.datasets (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    name TEXT NOT NULL,
    source TEXT NOT NULL,
    upload_date TEXT NOT NULL,
    row_count INTEGER NOT NULL CHECK (row_count >= 0),
    column_count INTEGER NOT NULL CHECK (column_count >= 0),
    missing_values INTEGER NOT NULL CHECK (missing_values >= 0),
    status TEXT NOT NULL,
    version TEXT NOT NULL,
    columns_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    preview_json JSONB NOT NULL DEFAULT '[]'::jsonb
);

-- ==============================================================================
-- Enable Row Level Security (RLS)
-- ==============================================================================
ALTER TABLE public.predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scenarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datasets ENABLE ROW LEVEL SECURITY;

-- Drop older permissive policies if present
DROP POLICY IF EXISTS "Allow public read access on predictions" ON public.predictions;
DROP POLICY IF EXISTS "Allow public insert on predictions" ON public.predictions;
DROP POLICY IF EXISTS "Allow public update on predictions" ON public.predictions;
DROP POLICY IF EXISTS "Allow public delete on predictions" ON public.predictions;
DROP POLICY IF EXISTS "Allow public read access on scenarios" ON public.scenarios;
DROP POLICY IF EXISTS "Allow public insert on scenarios" ON public.scenarios;
DROP POLICY IF EXISTS "Allow public delete on scenarios" ON public.scenarios;
DROP POLICY IF EXISTS "Allow public read access on datasets" ON public.datasets;
DROP POLICY IF EXISTS "Allow public insert on datasets" ON public.datasets;

-- Predictions Policies (Authenticated users own their records; benchmark rows user_id IS NULL are readable)
DROP POLICY IF EXISTS "Authenticated read own or benchmark predictions" ON public.predictions;
CREATE POLICY "Authenticated read own or benchmark predictions" ON public.predictions
    FOR SELECT TO authenticated
    USING (auth.uid() = user_id OR user_id IS NULL);

DROP POLICY IF EXISTS "Authenticated insert own predictions" ON public.predictions;
CREATE POLICY "Authenticated insert own predictions" ON public.predictions
    FOR INSERT TO authenticated
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Authenticated update own predictions" ON public.predictions;
CREATE POLICY "Authenticated update own predictions" ON public.predictions
    FOR UPDATE TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Authenticated delete own predictions" ON public.predictions;
CREATE POLICY "Authenticated delete own predictions" ON public.predictions
    FOR DELETE TO authenticated
    USING (auth.uid() = user_id);

-- Scenarios Policies (Authenticated users own their scenarios)
DROP POLICY IF EXISTS "Authenticated read own scenarios" ON public.scenarios;
CREATE POLICY "Authenticated read own scenarios" ON public.scenarios
    FOR SELECT TO authenticated
    USING (auth.uid() = user_id OR user_id IS NULL);

DROP POLICY IF EXISTS "Authenticated insert own scenarios" ON public.scenarios;
CREATE POLICY "Authenticated insert own scenarios" ON public.scenarios
    FOR INSERT TO authenticated
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Authenticated delete own scenarios" ON public.scenarios;
CREATE POLICY "Authenticated delete own scenarios" ON public.scenarios
    FOR DELETE TO authenticated
    USING (auth.uid() = user_id);

-- Datasets Policies (Public read-only reference metadata; writes via backend service_role)
DROP POLICY IF EXISTS "Public read datasets metadata" ON public.datasets;
CREATE POLICY "Public read datasets metadata" ON public.datasets
    FOR SELECT TO anon, authenticated
    USING (true);

-- Explicit API Role Grants (idempotent)
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT SELECT ON public.datasets TO anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.predictions, public.scenarios, public.datasets TO authenticated, service_role;

-- Seed Initial Agronomic Trial Data (Sugarcane Benchmark Trials, user_id = NULL)
INSERT INTO public.predictions (
    id, user_id, timestamp, crop, location, district, season, year,
    predicted_yield, unit, confidence, model_used, climate_state,
    risk_level, inputs_json, model_outputs_json, feature_importance_json,
    insights_json, status
) VALUES (
    'PRED-2025-001',
    NULL,
    '2026-03-24 10:14:00',
    'Sugarcane',
    'Maharashtra',
    'Kolhapur',
    '380 Days Cycle',
    2025,
    485.3,
    'Quintal/Acre',
    96.8,
    'Voting Regressor',
    'Neutral',
    'Stable',
    '{"crop": "Sugarcane", "seed_variety": "Co86032", "soil_type": "Alluvial", "rainfall_mm": 1450, "avg_temperature_celsius": 32.5, "sunlight_hours_per_day": 8.5, "crop_duration_days": 380, "nitrogen_n_kg_per_acre": 180, "phosphorus_p_kg_per_acre": 65, "potassium_k_kg_per_acre": 80, "irrigation_frequency_per_month": 3, "pest_control_applied": 1}'::jsonb,
    '{"Voting Regressor": {"prediction": 484.29, "mae": 2.12, "rmse": 2.79, "r2": 0.9993, "weight": 1.0}}'::jsonb,
    '[{"feature": "Nitrogen (N)", "importance": 0.199, "category": "Nutrient"}, {"feature": "Crop Duration", "importance": 0.185, "category": "Management"}]'::jsonb,
    '{"summary": "Co86032 in Alluvial soil achieves premier yield benchmark.", "positive_factors": ["High CCS% density", "Alluvial root aeration"], "risk_factors": []}'::jsonb,
    'Active'
) ON CONFLICT (id) DO NOTHING;
