create extension if not exists "pgcrypto";

alter table public.users enable row level security;
alter table public.documents enable row level security;
alter table public.document_chunks enable row level security;
alter table public.chat_sessions enable row level security;
alter table public.chat_messages enable row level security;
alter table public.quizzes enable row level security;
alter table public.quiz_attempts enable row level security;
alter table public.study_sessions enable row level security;
alter table public.summaries enable row level security;

create or replace function public.current_app_user_id()
returns uuid
language sql
stable
as $$
  select u.id::uuid
  from public.users u
  where u.supabase_user_id = auth.uid()::text
  limit 1
$$;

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

drop policy if exists "documents_owner_all" on public.documents;
create policy "documents_owner_all"
on public.documents
for all
to authenticated
using (user_id = public.current_app_user_id())
with check (user_id = public.current_app_user_id());

drop policy if exists "document_chunks_owner_read" on public.document_chunks;
create policy "document_chunks_owner_read"
on public.document_chunks
for select
to authenticated
using (
  exists (
    select 1
    from public.documents d
    where d.id = document_chunks.document_id
      and d.user_id = public.current_app_user_id()
  )
);

drop policy if exists "chat_sessions_owner_all" on public.chat_sessions;
create policy "chat_sessions_owner_all"
on public.chat_sessions
for all
to authenticated
using (user_id = public.current_app_user_id())
with check (user_id = public.current_app_user_id());

drop policy if exists "chat_messages_owner_all" on public.chat_messages;
create policy "chat_messages_owner_all"
on public.chat_messages
for all
to authenticated
using (
  exists (
    select 1
    from public.chat_sessions cs
    where cs.id = chat_messages.chat_session_id
      and cs.user_id = public.current_app_user_id()
  )
)
with check (
  exists (
    select 1
    from public.chat_sessions cs
    where cs.id = chat_messages.chat_session_id
      and cs.user_id = public.current_app_user_id()
  )
);

drop policy if exists "quizzes_owner_all" on public.quizzes;
create policy "quizzes_owner_all"
on public.quizzes
for all
to authenticated
using (user_id = public.current_app_user_id())
with check (user_id = public.current_app_user_id());

drop policy if exists "quiz_attempts_owner_all" on public.quiz_attempts;
create policy "quiz_attempts_owner_all"
on public.quiz_attempts
for all
to authenticated
using (user_id = public.current_app_user_id())
with check (user_id = public.current_app_user_id());

drop policy if exists "study_sessions_owner_all" on public.study_sessions;
create policy "study_sessions_owner_all"
on public.study_sessions
for all
to authenticated
using (user_id = public.current_app_user_id())
with check (user_id = public.current_app_user_id());

drop policy if exists "summaries_owner_all" on public.summaries;
create policy "summaries_owner_all"
on public.summaries
for all
to authenticated
using (user_id = public.current_app_user_id())
with check (user_id = public.current_app_user_id());

insert into storage.buckets (id, name, public)
values ('documents', 'documents', false)
on conflict (id) do nothing;

drop policy if exists "documents_bucket_service_role_read" on storage.objects;
create policy "documents_bucket_service_role_read"
on storage.objects
for select
to service_role
using (bucket_id = 'documents');

drop policy if exists "documents_bucket_service_role_write" on storage.objects;
create policy "documents_bucket_service_role_write"
on storage.objects
for insert
to service_role
with check (bucket_id = 'documents');

drop policy if exists "documents_bucket_service_role_update" on storage.objects;
create policy "documents_bucket_service_role_update"
on storage.objects
for update
to service_role
using (bucket_id = 'documents')
with check (bucket_id = 'documents');

drop policy if exists "documents_bucket_service_role_delete" on storage.objects;
create policy "documents_bucket_service_role_delete"
on storage.objects
for delete
to service_role
using (bucket_id = 'documents');
