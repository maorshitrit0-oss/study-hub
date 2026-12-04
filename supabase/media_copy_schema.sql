-- 04/12/2026: the real DDL of the main project's public schema (built from pg_catalog by Claude, scripts/db_copy.py), applied to
-- the second project (study-media) with the "study" bucket + storage policies scoped to it. Reference only.
create table public."attempts" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "question_id" uuid not null,
  "course_id" uuid not null,
  "chosen" integer not null,
  "is_correct" boolean not null,
  "created_at" timestamp with time zone default now() not null,
  constraint "attempts_pkey" PRIMARY KEY (id)
);
create table public."chat_messages" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "role" text not null,
  "content" text not null,
  "image_paths" jsonb default '[]'::jsonb not null,
  "created_at" timestamp with time zone default now() not null,
  "thread_id" uuid,
  constraint "chat_messages_pkey" PRIMARY KEY (id),
  constraint "chat_messages_role_check" CHECK ((role = ANY (ARRAY['user'::text, 'model'::text])))
);
create table public."chat_threads" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "title" text not null,
  "created_at" timestamp with time zone default now() not null,
  constraint "chat_threads_pkey" PRIMARY KEY (id)
);
create table public."course_facts" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "lesson_id" uuid,
  "category" text default 'other'::text not null,
  "text" text not null,
  "created_at" timestamp with time zone default now() not null,
  "source" text default 'auto'::text not null,
  constraint "course_facts_pkey" PRIMARY KEY (id)
);
create table public."courses" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "name" text not null,
  "kind" text default 'course'::text not null,
  "year" integer,
  "semester" text,
  "lecturer" text,
  "ta" text,
  "exam_type" text,
  "grade_weights" jsonb default '[]'::jsonb not null,
  "notes" text,
  "archived" boolean default false not null,
  "created_at" timestamp with time zone default now() not null,
  "code" text,
  "syllabus_topics" jsonb default '[]'::jsonb not null,
  constraint "courses_pkey" PRIMARY KEY (id),
  constraint "courses_exam_type_check" CHECK ((exam_type = ANY (ARRAY['mcq'::text, 'open'::text, 'mixed'::text, 'none'::text]))),
  constraint "courses_kind_check" CHECK ((kind = ANY (ARRAY['course'::text, 'lab'::text, 'project'::text, 'self'::text])))
);
create table public."deadlines" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid,
  "title" text not null,
  "kind" text default 'assignment'::text not null,
  "due_at" timestamp with time zone not null,
  "done" boolean default false not null,
  "notes" text,
  "external_uid" text,
  "created_at" timestamp with time zone default now() not null,
  "check_due" boolean default false not null,
  constraint "deadlines_pkey" PRIMARY KEY (id),
  constraint "deadlines_user_id_external_uid_key" UNIQUE (user_id, external_uid),
  constraint "deadlines_kind_check" CHECK ((kind = ANY (ARRAY['assignment'::text, 'exam'::text, 'quiz'::text, 'lab_report'::text, 'other'::text])))
);
create table public."entry_reports" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "experiment" integer,
  "text" text,
  "image_paths" jsonb default '[]'::jsonb not null,
  "material_id" uuid,
  "status" text default 'new'::text not null,
  "error" text,
  "created_at" timestamp with time zone default now() not null,
  constraint "entry_reports_pkey" PRIMARY KEY (id),
  constraint "entry_reports_status_check" CHECK ((status = ANY (ARRAY['new'::text, 'done'::text, 'error'::text])))
);
create table public."exercises" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "lesson_id" uuid,
  "material_id" uuid,
  "source" text default 'lesson'::text not null,
  "ord" integer default 0 not null,
  "title" text,
  "question_md" text not null,
  "solution_md" text,
  "topic" text,
  "exam_style" boolean default false not null,
  "uncertain" boolean default false not null,
  "done_at" timestamp with time zone,
  "created_at" timestamp with time zone default now() not null,
  "fits_lesson_id" uuid,
  "duplicate" boolean default false not null,
  constraint "exercises_pkey" PRIMARY KEY (id),
  constraint "exercises_source_check" CHECK ((source = ANY (ARRAY['lesson'::text, 'homework'::text, 'exam'::text, 'sheet'::text])))
);
create table public."glossary" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "lesson_id" uuid,
  "en" text not null,
  "he" text not null,
  "explanation" text,
  "created_at" timestamp with time zone default now() not null,
  constraint "glossary_pkey" PRIMARY KEY (id)
);
create table public."grades" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "academic_year" text not null,
  "semester" text not null,
  "code" text,
  "name" text not null,
  "kind" text,
  "lecturer" text,
  "credits" numeric default 0 not null,
  "grade" text,
  "failed" boolean default false not null,
  "created_at" timestamp with time zone default now() not null,
  constraint "grades_pkey" PRIMARY KEY (id),
  constraint "grades_user_id_code_academic_year_semester_key" UNIQUE (user_id, code, academic_year, semester)
);
create table public."lesson_media" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "lesson_ids" uuid[] not null,
  "kind" text not null,
  "title" text,
  "status" text default 'queued'::text not null,
  "progress" text,
  "error" text,
  "storage_path" text,
  "script" text,
  "duration_sec" integer,
  "created_at" timestamp with time zone default now() not null,
  constraint "lesson_media_pkey" PRIMARY KEY (id),
  constraint "lesson_media_kind_check" CHECK ((kind = ANY (ARRAY['podcast'::text, 'video'::text, 'examples'::text]))),
  constraint "lesson_media_status_check" CHECK ((status = ANY (ARRAY['queued'::text, 'processing'::text, 'ready'::text, 'error'::text])))
);
create table public."lessons" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "kind" text default 'lecture'::text not null,
  "number" integer,
  "title" text,
  "source_url" text,
  "status" text default 'queued'::text not null,
  "progress" text,
  "error" text,
  "chapter_md" text,
  "topics" jsonb default '[]'::jsonb not null,
  "transcript" text,
  "slide_count" integer default 0 not null,
  "author" text,
  "read_at" timestamp with time zone,
  "created_at" timestamp with time zone default now() not null,
  "updated_at" timestamp with time zone default now() not null,
  "source_path" text,
  "syllabus_covered" jsonb default '[]'::jsonb not null,
  "summary_md" text,
  constraint "lessons_pkey" PRIMARY KEY (id),
  constraint "lessons_kind_check" CHECK ((kind = ANY (ARRAY['lecture'::text, 'practice'::text, 'lab'::text, 'web'::text, 'other'::text]))),
  constraint "lessons_status_check" CHECK ((status = ANY (ARRAY['queued'::text, 'processing'::text, 'transcribed'::text, 'ready'::text, 'error'::text])))
);
create table public."materials" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "title" text not null,
  "kind" text default 'other'::text not null,
  "storage_path" text not null,
  "mime" text,
  "size_bytes" bigint,
  "created_at" timestamp with time zone default now() not null,
  constraint "materials_pkey" PRIMARY KEY (id),
  constraint "materials_kind_check" CHECK ((kind = ANY (ARRAY['syllabus'::text, 'slides'::text, 'past_exam'::text, 'solution'::text, 'lab_guide'::text, 'prev_report'::text, 'other'::text])))
);
create table public."push_config" (
  "id" integer default 1 not null,
  "public_key" text not null,
  "private_key" text not null,
  constraint "push_config_pkey" PRIMARY KEY (id),
  constraint "push_config_id_check" CHECK ((id = 1))
);
create table public."push_subscriptions" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "endpoint" text not null,
  "p256dh" text not null,
  "auth" text not null,
  "created_at" timestamp with time zone default now() not null,
  constraint "push_subscriptions_pkey" PRIMARY KEY (id),
  constraint "push_subscriptions_endpoint_key" UNIQUE (endpoint)
);
create table public."questions" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "lesson_id" uuid,
  "topic" text,
  "question" text not null,
  "options" jsonb not null,
  "correct" integer not null,
  "explanation" text,
  "difficulty" integer default 2,
  "created_at" timestamp with time zone default now() not null,
  "source" text,
  "experiment" integer,
  constraint "questions_pkey" PRIMARY KEY (id)
);
create table public."recording_marks" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "slot_id" uuid not null,
  "class_date" date not null,
  "status" text not null,
  "created_at" timestamp with time zone default now() not null,
  constraint "recording_marks_pkey" PRIMARY KEY (id),
  constraint "recording_marks_slot_id_class_date_key" UNIQUE (slot_id, class_date),
  constraint "recording_marks_status_check" CHECK ((status = ANY (ARRAY['uploaded'::text, 'none'::text])))
);
create table public."schedule_slots" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid,
  "title" text not null,
  "kind" text default 'lecture'::text not null,
  "weekday" integer not null,
  "start_time" time without time zone not null,
  "end_time" time without time zone not null,
  "room" text,
  "instructor" text,
  "created_at" timestamp with time zone default now() not null,
  constraint "schedule_slots_pkey" PRIMARY KEY (id),
  constraint "schedule_slots_kind_check" CHECK ((kind = ANY (ARRAY['lecture'::text, 'practice'::text, 'lab'::text, 'other'::text]))),
  constraint "schedule_slots_weekday_check" CHECK (((weekday >= 0) AND (weekday <= 6)))
);
create table public."settings" (
  "user_id" uuid default auth.uid() not null,
  "moodle_ics_url" text,
  "updated_at" timestamp with time zone default now() not null,
  "is_reservist" boolean default false not null,
  constraint "settings_pkey" PRIMARY KEY (user_id)
);
create table public."skills" (
  "id" uuid default gen_random_uuid() not null,
  "user_id" uuid default auth.uid() not null,
  "course_id" uuid not null,
  "kind" text default 'topic'::text not null,
  "ord" integer default 0 not null,
  "title" text not null,
  "level" integer default 0 not null,
  "notes" text,
  "updated_at" timestamp with time zone default now() not null,
  "created_at" timestamp with time zone default now() not null,
  constraint "skills_pkey" PRIMARY KEY (id),
  constraint "skills_kind_check" CHECK ((kind = ANY (ARRAY['topic'::text, 'project'::text]))),
  constraint "skills_level_check" CHECK (((level >= 0) AND (level <= 4)))
);
create table public."usage_snapshot" (
  "id" integer default 1 not null,
  "data" jsonb not null,
  "updated_at" timestamp with time zone default now() not null,
  constraint "usage_snapshot_pkey" PRIMARY KEY (id),
  constraint "usage_snapshot_id_check" CHECK ((id = 1))
);
alter table public."lessons" add constraint "lessons_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."lessons" add constraint "lessons_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."deadlines" add constraint "deadlines_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."chat_messages" add constraint "chat_messages_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."questions" add constraint "questions_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."glossary" add constraint "glossary_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."chat_messages" add constraint "chat_messages_thread_id_fkey" FOREIGN KEY (thread_id) REFERENCES chat_threads(id) ON DELETE CASCADE;
alter table public."chat_messages" add constraint "chat_messages_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."course_facts" add constraint "course_facts_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."course_facts" add constraint "course_facts_lesson_id_fkey" FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE CASCADE;
alter table public."questions" add constraint "questions_lesson_id_fkey" FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE CASCADE;
alter table public."course_facts" add constraint "course_facts_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."questions" add constraint "questions_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."settings" add constraint "settings_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."chat_threads" add constraint "chat_threads_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."chat_threads" add constraint "chat_threads_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."push_subscriptions" add constraint "push_subscriptions_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."glossary" add constraint "glossary_lesson_id_fkey" FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE CASCADE;
alter table public."exercises" add constraint "exercises_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."exercises" add constraint "exercises_material_id_fkey" FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE SET NULL;
alter table public."exercises" add constraint "exercises_lesson_id_fkey" FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE CASCADE;
alter table public."recording_marks" add constraint "recording_marks_slot_id_fkey" FOREIGN KEY (slot_id) REFERENCES schedule_slots(id) ON DELETE CASCADE;
alter table public."lesson_media" add constraint "lesson_media_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."recording_marks" add constraint "recording_marks_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."schedule_slots" add constraint "schedule_slots_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."entry_reports" add constraint "entry_reports_material_id_fkey" FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE SET NULL;
alter table public."exercises" add constraint "exercises_fits_lesson_id_fkey" FOREIGN KEY (fits_lesson_id) REFERENCES lessons(id) ON DELETE SET NULL;
alter table public."schedule_slots" add constraint "schedule_slots_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."glossary" add constraint "glossary_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."entry_reports" add constraint "entry_reports_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."exercises" add constraint "exercises_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."skills" add constraint "skills_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."lesson_media" add constraint "lesson_media_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."grades" add constraint "grades_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."entry_reports" add constraint "entry_reports_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."materials" add constraint "materials_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."materials" add constraint "materials_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."attempts" add constraint "attempts_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE;
alter table public."courses" add constraint "courses_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."attempts" add constraint "attempts_question_id_fkey" FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE;
alter table public."attempts" add constraint "attempts_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
alter table public."deadlines" add constraint "deadlines_course_id_fkey" FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL;
alter table public."skills" add constraint "skills_user_id_fkey" FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
CREATE INDEX lesson_media_course ON public.lesson_media USING btree (course_id, created_at);
CREATE INDEX entry_reports_course ON public.entry_reports USING btree (course_id);
CREATE INDEX questions_entry ON public.questions USING btree (course_id, experiment) WHERE (source IS NOT NULL);
CREATE INDEX exercises_course ON public.exercises USING btree (course_id, lesson_id);
CREATE INDEX lessons_course ON public.lessons USING btree (course_id, created_at);
CREATE INDEX questions_lesson ON public.questions USING btree (lesson_id);
CREATE INDEX questions_course ON public.questions USING btree (course_id);
CREATE INDEX attempts_course ON public.attempts USING btree (user_id, course_id);
CREATE INDEX chat_course ON public.chat_messages USING btree (course_id, created_at);
CREATE INDEX chat_threads_course ON public.chat_threads USING btree (course_id, created_at);
CREATE INDEX chat_messages_thread ON public.chat_messages USING btree (thread_id, created_at);
CREATE INDEX course_facts_course ON public.course_facts USING btree (course_id);
CREATE INDEX schedule_user ON public.schedule_slots USING btree (user_id, weekday, start_time);
CREATE INDEX skills_course ON public.skills USING btree (course_id, kind, ord);
CREATE INDEX glossary_course ON public.glossary USING btree (course_id);
CREATE OR REPLACE FUNCTION public.push_public_key()
 RETURNS text
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$ select public_key from push_config where id = 1 $function$;
CREATE OR REPLACE FUNCTION public.usage_stats()
 RETURNS json
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO 'public', 'storage'
AS $function$
  select json_build_object(
    'storage_bytes', (select coalesce(sum((metadata->>'size')::bigint), 0) from storage.objects),
    'db_bytes', pg_database_size(current_database())
  )
$function$;
CREATE OR REPLACE FUNCTION public.mfa_ok()
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
  select coalesce(auth.jwt()->>'aal', '') = 'aal2'
      or not exists (select 1 from auth.mfa_factors f where f.user_id = auth.uid() and f.status = 'verified')
$function$;
alter table public."lesson_media" enable row level security;
alter table public."entry_reports" enable row level security;
alter table public."exercises" enable row level security;
alter table public."chat_threads" enable row level security;
alter table public."questions" enable row level security;
alter table public."lessons" enable row level security;
alter table public."courses" enable row level security;
alter table public."materials" enable row level security;
alter table public."attempts" enable row level security;
alter table public."deadlines" enable row level security;
alter table public."chat_messages" enable row level security;
alter table public."course_facts" enable row level security;
alter table public."settings" enable row level security;
alter table public."push_subscriptions" enable row level security;
alter table public."push_config" enable row level security;
alter table public."recording_marks" enable row level security;
alter table public."schedule_slots" enable row level security;
alter table public."usage_snapshot" enable row level security;
alter table public."skills" enable row level security;
alter table public."glossary" enable row level security;
alter table public."grades" enable row level security;
create policy "own_rows" on public."courses" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."lessons" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."questions" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."attempts" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."materials" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."deadlines" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."chat_messages" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."settings" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."push_subscriptions" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."course_facts" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."schedule_slots" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "own_rows" on public."recording_marks" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "read_usage" on public."usage_snapshot" as PERMISSIVE for SELECT to authenticated using (true);
create policy "own_rows" on public."exercises" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "require_mfa" on public."courses" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."lessons" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."questions" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."attempts" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."materials" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."deadlines" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."chat_messages" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."settings" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."push_subscriptions" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."course_facts" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."schedule_slots" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."recording_marks" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."usage_snapshot" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "own_rows" on public."glossary" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "require_mfa" on public."glossary" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "own_rows" on public."grades" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "require_mfa" on public."grades" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "own_rows" on public."skills" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "require_mfa" on public."skills" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "own_rows" on public."chat_threads" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "require_mfa" on public."chat_threads" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "own_rows" on public."lesson_media" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "require_mfa" on public."lesson_media" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "own_rows" on public."entry_reports" as PERMISSIVE for ALL to authenticated using ((user_id = auth.uid())) with check ((user_id = auth.uid()));
create policy "require_mfa" on public."entry_reports" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
create policy "require_mfa" on public."exercises" as RESTRICTIVE for ALL to authenticated using (( SELECT mfa_ok() AS mfa_ok)) with check (( SELECT mfa_ok() AS mfa_ok));
revoke all on public."attempts" from anon, authenticated, service_role;
revoke all on public."chat_messages" from anon, authenticated, service_role;
revoke all on public."chat_threads" from anon, authenticated, service_role;
revoke all on public."course_facts" from anon, authenticated, service_role;
revoke all on public."courses" from anon, authenticated, service_role;
revoke all on public."deadlines" from anon, authenticated, service_role;
revoke all on public."entry_reports" from anon, authenticated, service_role;
revoke all on public."exercises" from anon, authenticated, service_role;
revoke all on public."glossary" from anon, authenticated, service_role;
revoke all on public."grades" from anon, authenticated, service_role;
revoke all on public."lesson_media" from anon, authenticated, service_role;
revoke all on public."lessons" from anon, authenticated, service_role;
revoke all on public."materials" from anon, authenticated, service_role;
revoke all on public."push_config" from anon, authenticated, service_role;
revoke all on public."push_subscriptions" from anon, authenticated, service_role;
revoke all on public."questions" from anon, authenticated, service_role;
revoke all on public."recording_marks" from anon, authenticated, service_role;
revoke all on public."schedule_slots" from anon, authenticated, service_role;
revoke all on public."settings" from anon, authenticated, service_role;
revoke all on public."skills" from anon, authenticated, service_role;
revoke all on public."usage_snapshot" from anon, authenticated, service_role;
grant TRUNCATE on public."lesson_media" to anon;
grant REFERENCES on public."lesson_media" to anon;
grant TRIGGER on public."lesson_media" to anon;
grant INSERT on public."lesson_media" to authenticated;
grant SELECT on public."lesson_media" to authenticated;
grant UPDATE on public."lesson_media" to authenticated;
grant DELETE on public."lesson_media" to authenticated;
grant TRUNCATE on public."lesson_media" to authenticated;
grant REFERENCES on public."lesson_media" to authenticated;
grant TRIGGER on public."lesson_media" to authenticated;
grant INSERT on public."lesson_media" to service_role;
grant SELECT on public."lesson_media" to service_role;
grant UPDATE on public."lesson_media" to service_role;
grant DELETE on public."lesson_media" to service_role;
grant TRUNCATE on public."lesson_media" to service_role;
grant REFERENCES on public."lesson_media" to service_role;
grant TRIGGER on public."lesson_media" to service_role;
grant TRUNCATE on public."entry_reports" to anon;
grant REFERENCES on public."entry_reports" to anon;
grant TRIGGER on public."entry_reports" to anon;
grant INSERT on public."entry_reports" to authenticated;
grant SELECT on public."entry_reports" to authenticated;
grant UPDATE on public."entry_reports" to authenticated;
grant DELETE on public."entry_reports" to authenticated;
grant TRUNCATE on public."entry_reports" to authenticated;
grant REFERENCES on public."entry_reports" to authenticated;
grant TRIGGER on public."entry_reports" to authenticated;
grant INSERT on public."entry_reports" to service_role;
grant SELECT on public."entry_reports" to service_role;
grant UPDATE on public."entry_reports" to service_role;
grant DELETE on public."entry_reports" to service_role;
grant TRUNCATE on public."entry_reports" to service_role;
grant REFERENCES on public."entry_reports" to service_role;
grant TRIGGER on public."entry_reports" to service_role;
grant TRUNCATE on public."exercises" to anon;
grant REFERENCES on public."exercises" to anon;
grant TRIGGER on public."exercises" to anon;
grant INSERT on public."exercises" to authenticated;
grant SELECT on public."exercises" to authenticated;
grant UPDATE on public."exercises" to authenticated;
grant DELETE on public."exercises" to authenticated;
grant TRUNCATE on public."exercises" to authenticated;
grant REFERENCES on public."exercises" to authenticated;
grant TRIGGER on public."exercises" to authenticated;
grant INSERT on public."exercises" to service_role;
grant SELECT on public."exercises" to service_role;
grant UPDATE on public."exercises" to service_role;
grant DELETE on public."exercises" to service_role;
grant TRUNCATE on public."exercises" to service_role;
grant REFERENCES on public."exercises" to service_role;
grant TRIGGER on public."exercises" to service_role;
grant TRUNCATE on public."chat_threads" to anon;
grant REFERENCES on public."chat_threads" to anon;
grant TRIGGER on public."chat_threads" to anon;
grant INSERT on public."chat_threads" to authenticated;
grant SELECT on public."chat_threads" to authenticated;
grant UPDATE on public."chat_threads" to authenticated;
grant DELETE on public."chat_threads" to authenticated;
grant TRUNCATE on public."chat_threads" to authenticated;
grant REFERENCES on public."chat_threads" to authenticated;
grant TRIGGER on public."chat_threads" to authenticated;
grant INSERT on public."chat_threads" to service_role;
grant SELECT on public."chat_threads" to service_role;
grant UPDATE on public."chat_threads" to service_role;
grant DELETE on public."chat_threads" to service_role;
grant TRUNCATE on public."chat_threads" to service_role;
grant REFERENCES on public."chat_threads" to service_role;
grant TRIGGER on public."chat_threads" to service_role;
grant INSERT on public."questions" to authenticated;
grant SELECT on public."questions" to authenticated;
grant UPDATE on public."questions" to authenticated;
grant DELETE on public."questions" to authenticated;
grant TRUNCATE on public."questions" to authenticated;
grant REFERENCES on public."questions" to authenticated;
grant TRIGGER on public."questions" to authenticated;
grant INSERT on public."questions" to service_role;
grant SELECT on public."questions" to service_role;
grant UPDATE on public."questions" to service_role;
grant DELETE on public."questions" to service_role;
grant TRUNCATE on public."questions" to service_role;
grant REFERENCES on public."questions" to service_role;
grant TRIGGER on public."questions" to service_role;
grant INSERT on public."lessons" to authenticated;
grant SELECT on public."lessons" to authenticated;
grant UPDATE on public."lessons" to authenticated;
grant DELETE on public."lessons" to authenticated;
grant TRUNCATE on public."lessons" to authenticated;
grant REFERENCES on public."lessons" to authenticated;
grant TRIGGER on public."lessons" to authenticated;
grant INSERT on public."lessons" to service_role;
grant SELECT on public."lessons" to service_role;
grant UPDATE on public."lessons" to service_role;
grant DELETE on public."lessons" to service_role;
grant TRUNCATE on public."lessons" to service_role;
grant REFERENCES on public."lessons" to service_role;
grant TRIGGER on public."lessons" to service_role;
grant INSERT on public."courses" to authenticated;
grant SELECT on public."courses" to authenticated;
grant UPDATE on public."courses" to authenticated;
grant DELETE on public."courses" to authenticated;
grant TRUNCATE on public."courses" to authenticated;
grant REFERENCES on public."courses" to authenticated;
grant TRIGGER on public."courses" to authenticated;
grant INSERT on public."courses" to service_role;
grant SELECT on public."courses" to service_role;
grant UPDATE on public."courses" to service_role;
grant DELETE on public."courses" to service_role;
grant TRUNCATE on public."courses" to service_role;
grant REFERENCES on public."courses" to service_role;
grant TRIGGER on public."courses" to service_role;
grant INSERT on public."materials" to authenticated;
grant SELECT on public."materials" to authenticated;
grant UPDATE on public."materials" to authenticated;
grant DELETE on public."materials" to authenticated;
grant TRUNCATE on public."materials" to authenticated;
grant REFERENCES on public."materials" to authenticated;
grant TRIGGER on public."materials" to authenticated;
grant INSERT on public."materials" to service_role;
grant SELECT on public."materials" to service_role;
grant UPDATE on public."materials" to service_role;
grant DELETE on public."materials" to service_role;
grant TRUNCATE on public."materials" to service_role;
grant REFERENCES on public."materials" to service_role;
grant TRIGGER on public."materials" to service_role;
grant INSERT on public."attempts" to authenticated;
grant SELECT on public."attempts" to authenticated;
grant UPDATE on public."attempts" to authenticated;
grant DELETE on public."attempts" to authenticated;
grant TRUNCATE on public."attempts" to authenticated;
grant REFERENCES on public."attempts" to authenticated;
grant TRIGGER on public."attempts" to authenticated;
grant INSERT on public."attempts" to service_role;
grant SELECT on public."attempts" to service_role;
grant UPDATE on public."attempts" to service_role;
grant DELETE on public."attempts" to service_role;
grant TRUNCATE on public."attempts" to service_role;
grant REFERENCES on public."attempts" to service_role;
grant TRIGGER on public."attempts" to service_role;
grant INSERT on public."deadlines" to authenticated;
grant SELECT on public."deadlines" to authenticated;
grant UPDATE on public."deadlines" to authenticated;
grant DELETE on public."deadlines" to authenticated;
grant TRUNCATE on public."deadlines" to authenticated;
grant REFERENCES on public."deadlines" to authenticated;
grant TRIGGER on public."deadlines" to authenticated;
grant INSERT on public."deadlines" to service_role;
grant SELECT on public."deadlines" to service_role;
grant UPDATE on public."deadlines" to service_role;
grant DELETE on public."deadlines" to service_role;
grant TRUNCATE on public."deadlines" to service_role;
grant REFERENCES on public."deadlines" to service_role;
grant TRIGGER on public."deadlines" to service_role;
grant INSERT on public."chat_messages" to authenticated;
grant SELECT on public."chat_messages" to authenticated;
grant UPDATE on public."chat_messages" to authenticated;
grant DELETE on public."chat_messages" to authenticated;
grant TRUNCATE on public."chat_messages" to authenticated;
grant REFERENCES on public."chat_messages" to authenticated;
grant TRIGGER on public."chat_messages" to authenticated;
grant INSERT on public."chat_messages" to service_role;
grant SELECT on public."chat_messages" to service_role;
grant UPDATE on public."chat_messages" to service_role;
grant DELETE on public."chat_messages" to service_role;
grant TRUNCATE on public."chat_messages" to service_role;
grant REFERENCES on public."chat_messages" to service_role;
grant TRIGGER on public."chat_messages" to service_role;
grant INSERT on public."course_facts" to authenticated;
grant SELECT on public."course_facts" to authenticated;
grant UPDATE on public."course_facts" to authenticated;
grant DELETE on public."course_facts" to authenticated;
grant TRUNCATE on public."course_facts" to authenticated;
grant REFERENCES on public."course_facts" to authenticated;
grant TRIGGER on public."course_facts" to authenticated;
grant INSERT on public."course_facts" to service_role;
grant SELECT on public."course_facts" to service_role;
grant UPDATE on public."course_facts" to service_role;
grant DELETE on public."course_facts" to service_role;
grant TRUNCATE on public."course_facts" to service_role;
grant REFERENCES on public."course_facts" to service_role;
grant TRIGGER on public."course_facts" to service_role;
grant INSERT on public."settings" to authenticated;
grant SELECT on public."settings" to authenticated;
grant UPDATE on public."settings" to authenticated;
grant DELETE on public."settings" to authenticated;
grant TRUNCATE on public."settings" to authenticated;
grant REFERENCES on public."settings" to authenticated;
grant TRIGGER on public."settings" to authenticated;
grant INSERT on public."settings" to service_role;
grant SELECT on public."settings" to service_role;
grant UPDATE on public."settings" to service_role;
grant DELETE on public."settings" to service_role;
grant TRUNCATE on public."settings" to service_role;
grant REFERENCES on public."settings" to service_role;
grant TRIGGER on public."settings" to service_role;
grant INSERT on public."push_subscriptions" to authenticated;
grant SELECT on public."push_subscriptions" to authenticated;
grant UPDATE on public."push_subscriptions" to authenticated;
grant DELETE on public."push_subscriptions" to authenticated;
grant TRUNCATE on public."push_subscriptions" to authenticated;
grant REFERENCES on public."push_subscriptions" to authenticated;
grant TRIGGER on public."push_subscriptions" to authenticated;
grant INSERT on public."push_subscriptions" to service_role;
grant SELECT on public."push_subscriptions" to service_role;
grant UPDATE on public."push_subscriptions" to service_role;
grant DELETE on public."push_subscriptions" to service_role;
grant TRUNCATE on public."push_subscriptions" to service_role;
grant REFERENCES on public."push_subscriptions" to service_role;
grant TRIGGER on public."push_subscriptions" to service_role;
grant TRUNCATE on public."push_config" to authenticated;
grant REFERENCES on public."push_config" to authenticated;
grant TRIGGER on public."push_config" to authenticated;
grant INSERT on public."push_config" to service_role;
grant SELECT on public."push_config" to service_role;
grant UPDATE on public."push_config" to service_role;
grant DELETE on public."push_config" to service_role;
grant TRUNCATE on public."push_config" to service_role;
grant REFERENCES on public."push_config" to service_role;
grant TRIGGER on public."push_config" to service_role;
grant INSERT on public."recording_marks" to authenticated;
grant SELECT on public."recording_marks" to authenticated;
grant UPDATE on public."recording_marks" to authenticated;
grant DELETE on public."recording_marks" to authenticated;
grant TRUNCATE on public."recording_marks" to authenticated;
grant REFERENCES on public."recording_marks" to authenticated;
grant TRIGGER on public."recording_marks" to authenticated;
grant INSERT on public."recording_marks" to service_role;
grant SELECT on public."recording_marks" to service_role;
grant UPDATE on public."recording_marks" to service_role;
grant DELETE on public."recording_marks" to service_role;
grant TRUNCATE on public."recording_marks" to service_role;
grant REFERENCES on public."recording_marks" to service_role;
grant TRIGGER on public."recording_marks" to service_role;
grant INSERT on public."schedule_slots" to authenticated;
grant SELECT on public."schedule_slots" to authenticated;
grant UPDATE on public."schedule_slots" to authenticated;
grant DELETE on public."schedule_slots" to authenticated;
grant TRUNCATE on public."schedule_slots" to authenticated;
grant REFERENCES on public."schedule_slots" to authenticated;
grant TRIGGER on public."schedule_slots" to authenticated;
grant INSERT on public."schedule_slots" to service_role;
grant SELECT on public."schedule_slots" to service_role;
grant UPDATE on public."schedule_slots" to service_role;
grant DELETE on public."schedule_slots" to service_role;
grant TRUNCATE on public."schedule_slots" to service_role;
grant REFERENCES on public."schedule_slots" to service_role;
grant TRIGGER on public."schedule_slots" to service_role;
grant SELECT on public."usage_snapshot" to authenticated;
grant TRUNCATE on public."usage_snapshot" to authenticated;
grant REFERENCES on public."usage_snapshot" to authenticated;
grant TRIGGER on public."usage_snapshot" to authenticated;
grant INSERT on public."usage_snapshot" to service_role;
grant SELECT on public."usage_snapshot" to service_role;
grant UPDATE on public."usage_snapshot" to service_role;
grant DELETE on public."usage_snapshot" to service_role;
grant TRUNCATE on public."usage_snapshot" to service_role;
grant REFERENCES on public."usage_snapshot" to service_role;
grant TRIGGER on public."usage_snapshot" to service_role;
grant TRUNCATE on public."skills" to anon;
grant REFERENCES on public."skills" to anon;
grant TRIGGER on public."skills" to anon;
grant INSERT on public."skills" to authenticated;
grant SELECT on public."skills" to authenticated;
grant UPDATE on public."skills" to authenticated;
grant DELETE on public."skills" to authenticated;
grant TRUNCATE on public."skills" to authenticated;
grant REFERENCES on public."skills" to authenticated;
grant TRIGGER on public."skills" to authenticated;
grant INSERT on public."skills" to service_role;
grant SELECT on public."skills" to service_role;
grant UPDATE on public."skills" to service_role;
grant DELETE on public."skills" to service_role;
grant TRUNCATE on public."skills" to service_role;
grant REFERENCES on public."skills" to service_role;
grant TRIGGER on public."skills" to service_role;
grant TRUNCATE on public."glossary" to anon;
grant REFERENCES on public."glossary" to anon;
grant TRIGGER on public."glossary" to anon;
grant INSERT on public."glossary" to authenticated;
grant SELECT on public."glossary" to authenticated;
grant UPDATE on public."glossary" to authenticated;
grant DELETE on public."glossary" to authenticated;
grant TRUNCATE on public."glossary" to authenticated;
grant REFERENCES on public."glossary" to authenticated;
grant TRIGGER on public."glossary" to authenticated;
grant INSERT on public."glossary" to service_role;
grant SELECT on public."glossary" to service_role;
grant UPDATE on public."glossary" to service_role;
grant DELETE on public."glossary" to service_role;
grant TRUNCATE on public."glossary" to service_role;
grant REFERENCES on public."glossary" to service_role;
grant TRIGGER on public."glossary" to service_role;
grant TRUNCATE on public."grades" to anon;
grant REFERENCES on public."grades" to anon;
grant TRIGGER on public."grades" to anon;
grant INSERT on public."grades" to authenticated;
grant SELECT on public."grades" to authenticated;
grant UPDATE on public."grades" to authenticated;
grant DELETE on public."grades" to authenticated;
grant TRUNCATE on public."grades" to authenticated;
grant REFERENCES on public."grades" to authenticated;
grant TRIGGER on public."grades" to authenticated;
grant INSERT on public."grades" to service_role;
grant SELECT on public."grades" to service_role;
grant UPDATE on public."grades" to service_role;
grant DELETE on public."grades" to service_role;
grant TRUNCATE on public."grades" to service_role;
grant REFERENCES on public."grades" to service_role;
grant TRIGGER on public."grades" to service_role;
revoke all on function public."mfa_ok" from public, anon, authenticated;
revoke all on function public."usage_stats" from public, anon, authenticated;
revoke all on function public."push_public_key" from public, anon, authenticated;
grant execute on function public."push_public_key" to authenticated;
grant execute on function public."usage_stats" to authenticated;
grant execute on function public."usage_stats" to service_role;
grant execute on function public."mfa_ok" to authenticated;
