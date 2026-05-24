-- Migration: Add medical qualification fields to doctor_profiles
-- Run against Supabase project: ldndwwxvosazvejqiufw

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS ug_degree VARCHAR(20) DEFAULT NULL;
-- Values: BAMS, MBBS, BHMS, BUMS, BSMS, BNYS, BDS, BVSc, Other

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS pg_degree VARCHAR(20) DEFAULT NULL;
-- Values: MD, MS, MDS, MCh, DNB, Diploma, or NULL

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS pg_specialisation VARCHAR(100) DEFAULT NULL;
-- e.g. Kayachikitsa, Panchakarma, Prasuti Tantra

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS university VARCHAR(200) DEFAULT NULL;

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS state_of_registration VARCHAR(100) DEFAULT NULL;

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS registration_number VARCHAR(100) DEFAULT NULL;

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS clinic_name VARCHAR(200) DEFAULT NULL;

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS clinic_address TEXT DEFAULT NULL;

ALTER TABLE doctor_profiles ADD COLUMN IF NOT EXISTS profile_complete BOOLEAN DEFAULT FALSE;
