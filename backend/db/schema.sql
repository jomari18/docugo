-- DocuGo database schema. Only the backend connects (with DATABASE_URL);
-- RLS is on with no policies, so Supabase's public anon key can read nothing.

create extension if not exists vector;

create table if not exists documents (
  id uuid primary key default gen_random_uuid(),
  workspace_id uuid,
  name text not null check (length(name) <= 100),
  pages int not null,
  is_sample boolean not null default false,
  created_at timestamptz not null default now()
);
create index if not exists documents_workspace_idx on documents (workspace_id);

create table if not exists chunks (
  id bigint generated always as identity primary key,
  document_id uuid not null references documents (id) on delete cascade,
  page int not null,
  chunk_index int not null,
  content text not null,
  embedding vector(768) not null
);
create index if not exists chunks_document_idx on chunks (document_id);
create index if not exists chunks_embedding_idx on chunks using hnsw (embedding vector_cosine_ops);

create table if not exists usage_counters (
  key text not null,
  day date not null,
  count int not null default 0,
  primary key (key, day)
);

alter table documents enable row level security;
alter table chunks enable row level security;
alter table usage_counters enable row level security;

-- SUPABASE ONLY BELOW (needs the pg_cron extension; skipped in tests)
create extension if not exists pg_cron;
select cron.schedule(
  'docugo-cleanup',
  '0 * * * *',
  $$delete from documents where not is_sample and created_at < now() - interval '24 hours';
    delete from usage_counters where day < current_date - 2;$$
);
