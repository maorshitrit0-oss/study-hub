import { notFound } from "next/navigation";
import BackLink from "@/components/BackLink";
import Chapter from "@/components/Chapter";
import Exercises, { type Exercise } from "@/components/Exercises";
import Fold from "@/components/Fold";
import TypeStatus from "@/components/TypeStatus";
import { requireUser } from "@/lib/supabase/server";

type Doc = { id: string; key: string; lecture: number | null; title: string; md: string; ord: number };
type Type = { id: string; lecture: number; name: string; recipe_md: string | null; status: "new" | "card" | "solo"; ord: number };

const LEVELS = [
  { n: 1, title: "🟢 רמה 1 · חימום" },
  { n: 2, title: "🔵 רמה 2 · מהקורס (העיקר - המבחן בנוי מהם)" },
  { n: 3, title: "🟣 רמה 3 · תאומים (מספרים אחרים)" },
  { n: 4, title: "🔴 רמה 4 · סגנון מבחן" },
];

/**
 * The course's study track (his plan 06/12/2026, waves first): today's session, the basics, and per lecture its page
 * (one-pager or the full format), its question types with a recipe card and his status, and the exercise bank by level.
 * The bank = this lecture's / practice's exercises whose title starts "רמה N" (topic = the question type).
 */
export default async function StudyTrack({ params }: PageProps<"/courses/[id]/study">) {
  const { id } = await params;
  const { sb } = await requireUser();
  const [{ data: course }, { data: docs }, { data: types }, { data: lessons }] = await Promise.all([
    sb.from("courses").select("name").eq("id", id).maybeSingle(),
    sb.from("study_docs").select("id, key, lecture, title, md, ord").eq("course_id", id).order("ord"),
    sb.from("study_types").select("id, lecture, name, recipe_md, status, ord").eq("course_id", id).order("lecture").order("ord"),
    sb.from("lessons").select("id, number, kind").eq("course_id", id).in("kind", ["lecture", "practice"]),
  ]);
  if (!course) notFound();
  const weekOf = new Map((lessons ?? []).map((l) => [l.id as string, l.number as number]));
  const { data: ex } = await sb.from("exercises").select("*").eq("course_id", id).like("title", "%רמה _ ·%").order("ord");
  // 13/12/2026 (his request, a month before the exam): full practice exams in the course format, titled "🎯 מבחן תרגול N · שאלה k"
  const { data: mock } = await sb.from("exercises").select("*").eq("course_id", id).like("title", "🎯 מבחן תרגול%").order("ord");  // not "🎯 שאלה צפויה" (predicted questions)
  const exams = [...new Set((mock ?? []).map((x) => (x.title as string).split(" · ")[0]))];
  // The course's real past exams, each as a whole exam (his rule 13/12/2026: first the lecturer's own exams, then twins)
  const { data: pastMats } = await sb.from("materials").select("id, title, created_at").eq("course_id", id).eq("kind", "past_exam")
    .order("created_at", { ascending: false });
  const { data: pastEx } = (pastMats ?? []).length ? await sb.from("exercises").select("*").eq("course_id", id)
    .in("material_id", (pastMats ?? []).map((m) => m.id)).order("ord") : { data: [] };
  const past = (pastMats ?? []).map((m) => ({ ...m, qs: ((pastEx ?? []) as (Exercise & { material_id: string })[]).filter((x) => x.material_id === m.id) }))
    .filter((m) => m.qs.length);
  const bank = (ex ?? []).filter((x) => x.lesson_id && weekOf.has(x.lesson_id)) as (Exercise & { lesson_id: string })[];
  const D = (docs ?? []) as Doc[], T = (types ?? []) as Type[];
  const lectures = [...new Set([...D.map((d) => d.lecture), ...T.map((t) => t.lecture), ...bank.map((x) => weekOf.get(x.lesson_id))])]
    .filter((n): n is number => typeof n === "number").sort((a, b) => a - b);
  const count = (s: Type["status"]) => T.filter((t) => t.status === s).length;

  return (
    <div className="space-y-4">
      <BackLink href={`/courses/${id}`}>→ {course.name}</BackLink>
      <h1 className="text-2xl font-bold">🧭 מסלול למידה</h1>
      {T.length > 0 && (
        <p className="card text-sm">
          סוגי שאלות: ⚪ {count("new")} לא התחלתי · 🟡 {count("card")} עם כרטיס · 🟢 {count("solo")} לבד
          <span className="block text-xs text-muted mt-1">לוחצים על הסטטוס של סוג כדי לעדכן אותו.</span>
        </p>
      )}
      {exams.map((t, k) => {
        const qs = (mock ?? []).filter((x) => (x.title as string).startsWith(t + " ·")) as Exercise[];
        return (
          <Fold key={t} id={`study-mock-${k}`} title={t} hint={`${qs.filter((x) => x.done_at).length}/${qs.length} נפתרו`} defaultOpen={k === exams.length - 1}>
            <Exercises items={qs} />
          </Fold>
        );
      })}
      {past.length > 0 && (
        <Fold id="study-past" title="📄 מבחני עבר של הקורס – קודם אותם" hint={`${past.length} מבחנים`}>
          <p className="text-xs text-muted mb-2">כל מבחן כמו במבחן אמיתי: עם שעון, על דף, ורק אחר כך הפתרון.</p>
          <div className="space-y-2">
            {past.map((m) => (
              <Fold key={m.id} id={`study-past-${m.id}`} title={`📄 ${m.title.replace(/\.(pdf|docx?)$/i, "")}`}
                hint={`${m.qs.filter((x) => x.done_at).length}/${m.qs.length} נפתרו`}>
                <Exercises items={m.qs} />
              </Fold>
            ))}
          </div>
        </Fold>
      )}
      {D.filter((d) => d.lecture === null).map((d, k) => (
        <Fold key={d.id} id={`study-${d.key}`} title={d.title} defaultOpen={k === 0 && !exams.length}>
          <Chapter md={d.md} slideUrls={{}} />
        </Fold>
      ))}
      {lectures.map((n) => {
        const ts = T.filter((t) => t.lecture === n);
        const ex = bank.filter((x) => weekOf.get(x.lesson_id) === n);
        return (
          <Fold key={n} id={`study-lecture-${n}`} title={`📘 הרצאה ${n} ותרגול ${n}`}
            hint={ts.length ? `${ts.filter((t) => t.status === "solo").length}/${ts.length} לבד` : undefined}>
            <div className="space-y-4">
              {D.filter((d) => d.lecture === n).map((d) => (
                <section key={d.id} className="space-y-1">
                  <h2 className="text-lg font-bold">{d.title}</h2>
                  <Chapter md={d.md} slideUrls={{}} />
                </section>
              ))}
              {ts.length > 0 && (
                <section className="space-y-2">
                  <h2 className="text-lg font-bold">🗂️ סוגי השאלות ומתכונים</h2>
                  {ts.map((t) => (
                    <div key={t.id} className="rounded-xl border border-line p-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium min-w-0">{t.name}</span>
                        <TypeStatus id={t.id} status={t.status} />
                      </div>
                      {t.recipe_md && (
                        <details className="mt-1">
                          <summary className="cursor-pointer text-sm text-accent">🃏 כרטיס מתכון</summary>
                          <Chapter md={t.recipe_md} slideUrls={{}} />
                        </details>
                      )}
                    </div>
                  ))}
                </section>
              )}
              {LEVELS.map((lv) => {
                const items = ex.filter((x) => new RegExp(`רמה ${lv.n} ·`).test(x.title ?? ""));
                return items.length > 0 && (
                  <section key={lv.n} className="space-y-2">
                    <h2 className="text-lg font-bold">{lv.title}</h2>
                    <Exercises items={items} />
                  </section>
                );
              })}
            </div>
          </Fold>
        );
      })}
    </div>
  );
}
