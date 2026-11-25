-- supabase/migrations/20231125_171500_add_jobs_table.sql
-- ----------------------------------------------------
-- Migration: add `jobs` table
-- Stores job descriptions that users paste from Upwork or enter manually.
-- ----------------------------------------------------

create table if not exists public.jobs (
    id uuid primary key default uuid_generate_v4(),
    title text not null,
    description text not null,
    required_skills text[] default '{}',
    budget_or_rate text,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

-- Optional: create an index on title for faster look‑ups
create index if not exists jobs_title_idx on public.jobs (title);