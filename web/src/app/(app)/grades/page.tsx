import BackLink from "@/components/BackLink";
import type { SupabaseClient } from "@supabase/supabase-js";
import { requireUser } from "@/lib/supabase/server";
import GradeGoal from "@/components/GradeGoal";
import { forProjection, official, sameCode, totals, type GradeRow } from "@/lib/gradeGoal";
import { ensureDegreePlan, REST as REST_YEAR, similar, THIS_YEAR as CURRENT_YEAR } from "@/lib/degreePlan";
import { deleteGradeRow } from "@/app/(app)/actions";
import { predict, type Signals } from "@/lib/predict";
import { topicStats } from "@/lib/progress";
import { weeklyPlan } from "@/lib/plan";

/** What he does in the app per current course: quiz answers and reading vs the class. */
async function learningSignals(sb: SupabaseClient, rows: GradeRow[]) {
  const [{ data: courses }, stats, plan] = await Promise.all([
    sb.from("courses").select("id, name, code").eq("archived", false),
    topicStats(sb),
    weeklyPlan(sb),
  ]);
  const out = new Map<string, Signals>();
  for (const r of rows.filter((x) => !x.grade)) {
    const c = (courses ?? []).find((c) => sameCode(r.code, c.code) || similar(r.name, c.name));
    if (!c) continue;
    const cs = stats.filter((t) => (t as { course_id?: string }).course_id === c.id);
    const p = plan.find((x) => x.course.id === c.id);
    out.set(r.id, {
      answered: cs.reduce((a, t) => a + t.answered, 0),
      correct: cs.reduce((a, t) => a + t.correct, 0),
      read: p?.read ?? 0,
      classLessons: p?.classLessons ?? 0,
    });
  }
  return out;
}

/** Current courses get a grade row (no grade yet) so the target calculator includes them. */
async function addCurrentCourses(sb: SupabaseClient, rows: GradeRow[]) {
  const { data: courses } = await sb.from("courses").select("name, code, kind, semester").eq("archived", false).in("kind", ["course", "lab", "project"]);
  const add = (courses ?? []).filter((c) => !rows.some((r) => sameCode(r.code, c.code) || similar(r.name, c.name)))
    .map((c) => ({ academic_year: CURRENT_YEAR, semester: c.semester || "א", code: c.code ? c.code.slice(0, 11) : null, name: c.name, kind: c.kind === "lab" ? "מעבדה" : "הרצאה", credits: 0 }));
  if (add.length) await sb.from("grades").insert(add);
  return add.length;
}

type Grade = {
  id: string; academic_year: string; semester: string; code: string | null; name: string; kind: string | null;
  lecturer: string | null; credits: number; grade: string | null; failed: boolean;
  goal_min?: number | string | null; goal_max?: number | string | null;
};

/** Final degree average if every course still open gets its goal (his two plans, 22/12/2026). */
function planAverage(rows: Grade[], key: "goal_min" | "goal_max") {
  const future = forProjection(rows as GradeRow[]) as Grade[];
  const open = future.filter((r) => !r.grade && Number(r.credits) > 0);
  if (!open.length || open.some((r) => r[key] == null)) return null;
  const t = totals(future as GradeRow[], Object.fromEntries(open.map((r) => [r.id, Number(r[key])])));
  return t.credits ? (t.sum / t.credits).toFixed(1) : null;
}

const SEM_ORDER: Record<string, number> = { "א": 1, "ב": 2, "ק": 3, "השנה": 4, "ד-א": 5, "ד-ב": 6, "נותר": 7 };
const SEM_LABEL: Record<string, string> = { "א": "סמסטר א", "ב": "סמסטר ב", "ק": "קיץ", "השנה": "רשום השנה", "נותר": "עוד לא משובץ", "ד-א": "שנה ד' · סמסטר א'", "ד-ב": "שנה ד' · סמסטר ב'" };

/**
 * Average as the university computes it (checked against the official sheet of 07/10/2026):
 * numeric grades of courses with credit points, weighted by credits; failed courses count too.
 */
function average(all: Grade[]) {
  let sum = 0, credits = 0;
  for (const r of official(all as GradeRow[]) as Grade[]) {
    const g = Number(r.grade), c = Number(r.credits);
    if (r.grade && Number.isFinite(g) && c > 0) {
      sum += g * c;
      credits += c;
    }
  }
  return credits ? (sum / credits).toFixed(2) : null;
}

export default async function GradesPage() {
  const { sb } = await requireUser();
  const load = () => sb.from("grades").select("*").order("academic_year").order("created_at");
  let { data, error } = await load();
  if (!error) {
    const added = await addCurrentCourses(sb, (data ?? []) as GradeRow[]).catch(() => 0);
    if (added) ({ data, error } = await load());
    const planned = await ensureDegreePlan(sb, (data ?? []) as GradeRow[]).catch(() => false);
    if (planned) ({ data, error } = await load());
  }
  const rows = (data ?? []) as Grade[];
  const years = [...new Set(rows.map((r) => r.academic_year))];
  const gradedYears = years.filter((y) => average(rows.filter((r) => r.academic_year === y)) !== null);
  const failed = rows.filter((r) => r.failed && r.credits > 0);
  const pending = rows.filter((r) => !r.grade && r.academic_year !== REST_YEAR && r.academic_year !== CURRENT_YEAR);

  return (
    <div className="space-y-5">
      <BackLink href="/courses">→ קורסים</BackLink>
      <h1 className="text-2xl font-bold">גיליון ציונים</h1>
      {error && <p className="card text-sm text-warn">צריך להריץ את קוד ה-SQL של הציונים ב-Supabase.</p>}

      {rows.length > 0 && (
        <div className="grid grid-cols-3 gap-2 text-center">
          {gradedYears.map((y) => (
            <div key={y} className="card p-3">
              <div className="text-xl font-bold">{average(rows.filter((r) => r.academic_year === y)) ?? "—"}</div>
              <div className="text-xs text-muted">ממוצע {y}</div>
            </div>
          ))}
          <div className="card p-3">
            <div className="text-xl font-bold text-accent">{average(rows) ?? "—"}</div>
            <div className="text-xs text-muted">ממוצע מצטבר</div>
          </div>
        </div>
      )}

      {planAverage(rows, "goal_min") && (
        <section className="card text-sm space-y-1">
          <h2 className="font-semibold">🎯 היעדים שלי עד סוף התואר</h2>
          <p>🎯 <b>יעד מינימלי</b> בכל קורס ← ממוצע סופי <b>{planAverage(rows, "goal_min")}</b></p>
          <p>🚀 <b>יעד מקסימלי</b> בכל קורס ← ממוצע סופי <b>{planAverage(rows, "goal_max")}</b></p>
          <p className="text-xs text-muted">היעד של כל קורס רשום מתחת לשם שלו בגיליון. מעל היעד המינימלי בקורס אחד מפצה על פחות בקורס אחר.</p>
        </section>
      )}

      {rows.length > 0 && <GradeGoal rows={rows} predictions={Object.fromEntries(predict(rows as GradeRow[], await learningSignals(sb, rows as GradeRow[]).catch(() => new Map())))} />}

      {(failed.length > 0 || pending.length > 0) && (
        <section className="card text-sm space-y-1">
          {pending.map((r) => <p key={r.id}>⏳ עוד אין ציון: {r.name} ({r.academic_year} · {SEM_LABEL[r.semester] ?? r.semester})</p>)}
          {failed.map((r) => <p key={r.id} className="text-bad">⚠️ לא עבר: {r.name} ({r.grade}) - לבדוק אם צריך לחזור על הקורס או לגשת למועד נוסף</p>)}
        </section>
      )}

      {years.map((y) => {
        const inYear = rows.filter((r) => r.academic_year === y);
        const sems = [...new Set(inYear.map((r) => r.semester))].sort((a, b) => (SEM_ORDER[a] ?? 9) - (SEM_ORDER[b] ?? 9));
        return (
          <section key={y} className="card">
            <h2 className="font-semibold mb-2">{y}</h2>
            {sems.map((s) => (
              <div key={s} className="mb-3">
                <h3 className="text-sm text-muted mb-1">{SEM_LABEL[s] ?? s}</h3>
                <ul className="divide-y divide-line">
                  {inYear.filter((r) => r.semester === s).map((r) => (
                    <li key={r.id} className="flex justify-between gap-3 py-2">
                      <span className="min-w-0">
                        <span className="font-medium">{r.name}</span>
                        <span className="block text-xs text-muted">
                          {r.lecturer ?? ""}{r.credits ? ` · ${r.credits} נק"ז` : " · ללא נק\"ז"}
                        </span>
                        {!r.grade && r.goal_min != null && (
                          <span className="block text-xs text-accent">🎯 יעד מינימלי {Number(r.goal_min)} · 🚀 מקסימלי {Number(r.goal_max)}</span>
                        )}
                      </span>
                      <span className="flex items-center gap-2 shrink-0">
                        <span className={`font-bold ${r.failed ? "text-bad" : !r.grade ? "text-muted" : ""}`}>
                          {r.grade ?? (r.academic_year === REST_YEAR ? "—" : "טרם נקבע")}
                        </span>
                        {!r.grade && (
                          <form action={deleteGradeRow.bind(null, r.id)}>
                            <button aria-label="הסרה" className="text-muted px-1">×</button>
                          </form>
                        )}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </section>
        );
      })}
      <p className="text-xs text-muted">ממוצע משוקלל לפי נקודות זכות, כמו בגיליון של האוניברסיטה (כולל קורסים שלא עברו; &quot;עבר&quot; וקורסים בלי נק&quot;ז לא נכנסים).</p>
    </div>
  );
}
