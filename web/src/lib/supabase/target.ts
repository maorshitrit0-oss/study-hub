/**
 * Which Supabase project the app reads and writes (04/12/2026). "main" normally. "media" while the main project is
 * blocked for its free download quota (12–22/12/2026): a full copy of the database (and his account, login =
 * his email with "+study" before the @, same password) lives in his second project. See docs/HANDOFF.md.
 * The media project's anon key is public by design (it only works with the row-level security of the tables).
 */
export const DB_TARGET = "media" as "main" | "media";

const MEDIA_URL = "https://zpjjrsgosphapghxlbsl.supabase.co";
const MEDIA_ANON = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Inpwampyc2dvc3BoYXBnaHhsYnNsIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTQ0NjA1MDcsImV4cCI6MjExMDAzNjUwN30.jOFrfsAY43HJqS8QC6fkMi_yyL1iMzJYpxR3RR1wLBc";

export const SUPABASE_URL = DB_TARGET === "media" ? MEDIA_URL : process.env.NEXT_PUBLIC_SUPABASE_URL!;
export const SUPABASE_KEY = DB_TARGET === "media" ? MEDIA_ANON : process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!;
