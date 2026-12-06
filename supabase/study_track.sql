-- The weekly study track of a course (his plan 06/12/2026, waves first): documents (today's session, basics, per-lecture
-- one-pagers / full format) and the list of question types with a recipe card and his status for each.
create table if not exists study_docs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  course_id uuid not null references courses on delete cascade,
  key text not null,              -- 'session-2026-12-06', 'basics', 'lecture-1', ...
  lecture int,                    -- the lecture it belongs to (null: the course)
  title text not null,
  md text not null,
  ord int not null default 0,
  created_at timestamptz not null default now(),
  unique (course_id, key)
);
create table if not exists study_types (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  course_id uuid not null references courses on delete cascade,
  lecture int not null,
  name text not null,             -- = exercises.topic of its bank exercises
  recipe_md text,                 -- the recipe card
  status text not null default 'new' check (status in ('new', 'card', 'solo')),
  ord int not null default 0,
  created_at timestamptz not null default now(),
  unique (course_id, name)
);
do $$ declare t text; begin
  foreach t in array array['study_docs', 'study_types'] loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists own_rows on %I', t);
    execute format('create policy own_rows on %I for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid())', t);
    execute format('grant select, insert, update, delete on table %I to authenticated', t);
    execute format('grant all on table %I to service_role', t);
    if to_regprocedure('public.mfa_ok()') is not null then
      execute format('drop policy if exists require_mfa on %I', t);
      execute format('create policy require_mfa on %I as restrictive for all to authenticated using ((select public.mfa_ok())) with check ((select public.mfa_ok()))', t);
    end if;
  end loop;
end $$;
