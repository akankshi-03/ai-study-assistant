create extension if not exists "pgcrypto";

alter table if exists public.users enable row level security;
alter table if exists public.documents enable row level security;
alter table if exists public.document_chunks enable row level security;
alter table if exists public.chat_sessions enable row level security;
alter table if exists public.chat_messages enable row level security;
alter table if exists public.quizzes enable row level security;
alter table if exists public.quiz_attempts enable row level security;
alter table if exists public.study_sessions enable row level security;
alter table if exists public.summaries enable row level security;

drop policy if exists "users_select_own" on public.users;
create policy "users_select_own"
on public.users
for select
to authenticated
using (supabase_user_id = auth.uid()::text);

drop policy if exists "users_update_own" on public.users;
create policy "users_update_own"
on public.users
for update
to authenticated
using (supabase_user_id = auth.uid()::text)
with check (supabase_user_id = auth.uid()::text);

drop policy if exists "documents_manage_own" on public.documents;
create policy "documents_manage_own"
on public.documents
for all
to authenticated
using (
  exists (
    select 1
    from public.users u
    where u.id = documents.user_id
      and u.supabase_user_id = auth.uid()::text
  )
)
with check (
  exists (
    select 1
    from public.users u
    where u.id = documents.user_id
      and u.supabase_user_id = auth.uid()::text
  )
);

drop policy if exists "document_chunks_select_own_document" on public.document_chunks;
create policy "document_chunks_select_own_document"
on public.document_chunks
for select
to authenticated
using (
  exists (
    select 1
    from public.documents d
    join public.users u on u.id = d.user_id
    where d.id = document_chunks.document_id
      and u.supabase_user_id = auth.uid()::text
  )
);

drop policy if exists "chat_sessions_manage_own" on public.chat_sessions;
create policy "chat_sessions_manage_own"
on public.chat_sessions
for all
to authenticated
using (
  exists (
    select 1
    from public.users u
    where u.id = chat_sessions.user_id
      and u.supabase_user_id = auth.uid()::text
  )
)
with check (
  exists (
    select 1
    from public.users u
    where u.id = chat_sessions.user_id
      and u.supabase_user_id = auth.uid()::text
  )
);

drop policy if exists "chat_messages_select_own_session" on public.chat_messages;
create policy "chat_messages_select_own_session"
on public.chat_messages
for select
to authenticated
using (
  exists (
    select 1
    from public.chat_sessions cs
    join public.users u on u.id = cs.user_id
    where cs.id = chat_messages.chat_session_id
      and u.supabase_user_id = auth.uid()::text
  )
);

drop policy if exists "quizzes_manage_own" on public.quizzes;
create policy "quizzes_manage_own"
on public.quizzes
for all
to authenticated
using (
  exists (
    select 1
    from public.users u
    where u.id = quizzes.user_id
      and u.supabase_user_id = auth.uid()::text
  )
)
with check (
  exists (
    select 1
    from public.users u
    where u.id = quizzes.user_id
      and u.supabase_user_id = auth.uid()::text
  )
);

drop policy if exists "quiz_attempts_manage_own" on public.quiz_attempts;
create policy "quiz_attempts_manage_own"
on public.quiz_attempts
for all
to authenticated
using (
  exists (
    select 1
    from public.users u
    where u.id = quiz_attempts.user_id
      and u.supabase_user_id = auth.uid()::text
  )
)
with check (
  exists (
    select 1
    from public.users u
    where u.id = quiz_attempts.user_id
      and u.supabase_user_id = auth.uid()::text
  )
);

drop policy if exists "study_sessions_manage_own" on public.study_sessions;
create policy "study_sessions_manage_own"
on public.study_sessions
for all
to authenticated
using (
  exists (
    select 1
    from public.users u
    where u.id = study_sessions.user_id
      and u.supabase_user_id = auth.uid()::text
  )
)
with check (
  exists (
    select 1
    from public.users u
    where u.id = study_sessions.user_id
      and u.supabase_user_id = auth.uid()::text
  )
);

drop policy if exists "summaries_manage_own" on public.summaries;
create policy "summaries_manage_own"
on public.summaries
for all
to authenticated
using (
  exists (
    select 1
    from public.users u
    where u.id = summaries.user_id
      and u.supabase_user_id = auth.uid()::text
  )
)
with check (
  exists (
    select 1
    from public.users u
    where u.id = summaries.user_id
      and u.supabase_user_id = auth.uid()::text
  )
);

insert into storage.buckets (id, name, public)
values ('documents', 'documents', false)
on conflict (id) do nothing;

drop policy if exists "documents_bucket_service_role_all" on storage.objects;
create policy "documents_bucket_service_role_all"
on storage.objects
for all
to service_role
using (bucket_id = 'documents')
with check (bucket_id = 'documents');
