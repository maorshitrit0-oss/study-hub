import Link from "next/link";
import BackLink from "@/components/BackLink";
import { requireUser } from "@/lib/supabase/server";
import Words from "@/components/Words";
import BuildGlossary from "@/components/BuildGlossary";
import type { Term } from "@/lib/glossary";

/** English words from the course material: a word list and a quiz on them. */
// 13/12/2026 (his request): the exams that may be in English are digital circuits (all English) and linear circuits -
// by default only their words, digital first, no duplicates; every other course is one tap away.
const EXAM_EN = ["8acfaf1b-2e07-447f-ae90-7b000bfb35e4", "4bd5c9dc-7a4e-4563-9dc8-4e3cc061a658"];
export default async function WordsPage({ searchParams }: PageProps<"/words">) {
  const courseId = (await searchParams).course as string | undefined;
  const { sb } = await requireUser();
  let q = sb.from("glossary").select("id, course_id, lesson_id, en, he, explanation").order("created_at");
  if (courseId) q = q.eq("course_id", courseId);
  else q = q.in("course_id", EXAM_EN);
  const [{ data: terms, error }, { data: courses }, { data: lessons }] = await Promise.all([
    q,
    sb.from("courses").select("id, name").eq("archived", false).order("name"),
    courseId
      ? sb.from("lessons").select("id").eq("course_id", courseId).eq("status", "ready")
      : Promise.resolve({ data: [] as { id: string }[] }),
  ]);
  const course = courses?.find((c) => c.id === courseId);
  const seen = new Set<string>();
  const list = ((terms ?? []) as Term[])
    .sort((a, b) => (courseId ? 0 : EXAM_EN.indexOf(a.course_id) - EXAM_EN.indexOf(b.course_id)))  // digital first
    .filter((t) => { const k = t.en.trim().toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true; });
  const covered = new Set(list.map((t) => t.lesson_id));
  const missing = (lessons ?? []).filter((l) => !covered.has(l.id)).length;

  return (
    <div className="space-y-4">
      {course && <BackLink href={`/courses/${course.id}`}>→ {course.name}</BackLink>}
      <h1 className="text-2xl font-bold">מילים באנגלית{course ? ` · ${course.name}` : ""}</h1>
      <p className="text-sm text-muted">{courseId ? "המונחים באנגלית מהחומר של הקורס, עם התרגום וההסבר בעברית." : "המבחנים שיכולים להיות באנגלית: מעגלים ספרתיים (כולו באנגלית) ומעגלים ליניאריים – המונחים של החומר ושל ניסוח השאלות."}</p>

      <div className="flex flex-wrap gap-2">
        <Link href="/words" className={`chip ${!courseId ? "border-accent text-accent" : ""}`}>📌 למבחנים באנגלית (ספרתיים + ליניאריים)</Link>
        {(courses ?? []).map((c) => (
          <Link key={c.id} href={`/words?course=${c.id}`} className={`chip ${c.id === courseId ? "border-accent text-accent" : ""}`}>{c.name}</Link>
        ))}
      </div>

      {error && <p className="card text-sm text-warn">צריך להריץ את קוד ה-SQL של המילים ב-Supabase (glossary.sql).</p>}
      {courseId && missing > 0 && !error && (
        <div className="card space-y-2">
          <p className="text-sm">ל-{missing} פרקים בקורס עוד אין רשימת מילים (נכתבו לפני שהתכונה נוספה).</p>
          <BuildGlossary courseId={courseId} />
        </div>
      )}
      <Words terms={list} courseNames={Object.fromEntries((courses ?? []).map((c) => [c.id, c.name]))} showCourse={!courseId} />
    </div>
  );
}
