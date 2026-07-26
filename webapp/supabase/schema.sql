-- CEAL profiles table + Row Level Security.
-- Run this in the Supabase dashboard: SQL Editor -> New query -> Run.
--
-- The account is for the student. The parent PIN is a hashed secret attribute
-- on the profile (never stored in plaintext), verified in the browser in Phase 1.

create table if not exists public.profiles (
  id           uuid primary key references auth.users (id) on delete cascade,
  display_name text        not null,
  grade        int         not null check (grade between 5 and 9),
  parent_email text        not null,
  pin_hash     text        not null,
  pin_salt     text        not null,
  created_at   timestamptz not null default now()
);

alter table public.profiles enable row level security;

-- A user can read only their own profile.
drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own"
  on public.profiles for select
  using (auth.uid() = id);

-- A user can create their own profile row (during sign-up).
drop policy if exists "profiles_insert_own" on public.profiles;
create policy "profiles_insert_own"
  on public.profiles for insert
  with check (auth.uid() = id);

-- A user can update their own profile (e.g. change PIN or grade later).
drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own"
  on public.profiles for update
  using (auth.uid() = id)
  with check (auth.uid() = id);

-- NOTE for local dev: the sign-up flow inserts the profile row immediately after
-- creating the auth user, which requires an active session. Disable email
-- confirmation so sign-up returns a session right away:
--   Dashboard -> Authentication -> Providers -> Email -> turn OFF "Confirm email".

-- ---------------------------------------------------------------------------
-- Chat history: one row per conversation, thread stored as jsonb (ThreadMessage[]).
-- Saved once per completed turn from the browser. Same per-owner RLS pattern.
-- ---------------------------------------------------------------------------

create table if not exists public.conversations (
  id         uuid        primary key default gen_random_uuid(),
  user_id    uuid        not null references auth.users (id) on delete cascade,
  title      text        not null default 'New chat',
  kind       text        not null default 'chat',        -- 'chat' | 'coach'
  messages   jsonb       not null default '[]'::jsonb,    -- ThreadMessage[]
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists conversations_user_updated_idx
  on public.conversations (user_id, updated_at desc);

alter table public.conversations enable row level security;

drop policy if exists "conversations_select_own" on public.conversations;
create policy "conversations_select_own"
  on public.conversations for select
  using (auth.uid() = user_id);

drop policy if exists "conversations_insert_own" on public.conversations;
create policy "conversations_insert_own"
  on public.conversations for insert
  with check (auth.uid() = user_id);

drop policy if exists "conversations_update_own" on public.conversations;
create policy "conversations_update_own"
  on public.conversations for update
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

drop policy if exists "conversations_delete_own" on public.conversations;
create policy "conversations_delete_own"
  on public.conversations for delete
  using (auth.uid() = user_id);
