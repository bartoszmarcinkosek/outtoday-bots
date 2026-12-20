-- 20.12.2026: połączenie z TikTokiem (Content Posting API). Tokeny tylko dla funkcji serwera (klucz tajny), bez dostępu publicznego.
create table if not exists tiktok_auth (
  env text not null,                       -- 'sandbox' albo 'production'
  open_id text not null,
  display_name text,
  avatar_url text,
  scope text,
  access_token text not null,
  refresh_token text not null,
  access_expires_at timestamptz not null,
  refresh_expires_at timestamptz,
  updated_at timestamptz not null default now(),
  primary key (env, open_id)
);
alter table tiktok_auth enable row level security;
revoke all on tiktok_auth from anon, authenticated;

create table if not exists tiktok_uploads (
  id bigint generated always as identity primary key,
  env text not null,
  open_id text,
  file_url text,
  publish_id text,
  status text,
  created_at timestamptz not null default now()
);
alter table tiktok_uploads enable row level security;
revoke all on tiktok_uploads from anon, authenticated;
