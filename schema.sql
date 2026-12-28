create table if not exists inbox (           -- every signal, saved before any processing
  leadgen_id  text primary key,              -- blocks repeat notifications
  source      text not null,                 -- webhook | reconcile
  status      text not null default 'pending',
  attempts    int  not null default 0,
  next_try    timestamptz not null default now(),
  last_error  text,
  raw         jsonb,                         -- full Meta response
  alerted_at  timestamptz,
  received_at timestamptz not null default now()
);
create table if not exists leads (           -- the CRM
  dedupe_key    text primary key,            -- +91 phone and form, else leadgen_id
  leadgen_ids   text[] not null,             -- more than one = repeat enquiry
  name          text,
  phone         text,
  phone_valid   boolean not null,
  answers       jsonb not null,
  form_name     text,
  submitted_at  timestamptz not null,
  submitted_ist text not null,
  stage         text not null default 'New'
);
create table if not exists failures (
  id bigint generated always as identity primary key,
  leadgen_id text, error text, at timestamptz not null default now()
);
-- Supabase exposes public tables over its API unless RLS is on
alter table inbox enable row level security;
alter table leads enable row level security;
alter table failures enable row level security;
