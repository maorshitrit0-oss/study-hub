import BackLink from "@/components/BackLink";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { requireUser } from "@/lib/supabase/server";
import AddLesson from "@/components/AddLesson";
import DeadlineRow from "@/components/DeadlineRow";
import Materials from "@/components/Materials";
import SiteImport from "@/components/SiteImport";
import LabUploads from "@/components/LabUploads";
import Fold from "@/components/Fold";
import StudyTrack from "@/components/StudyTrack";
import { studyWeeks } from "@/lib/studyTrack";
import { isSiteLesson } from "@/lib/week";
import Studio from "@/components/Studio";
import { loadMedia } from "@/lib/studio";
import CourseFacts, { type Fact } from "@/components/CourseFacts";
import { isWeak, pct, topicStats } from "@/lib/progress";
import { isPast } from "@/lib/format";
import { forProjection, needed, pending, sameCode, totals, type GradeRow } from "@/lib/gradeGoal";
import { LEVEL_LABEL, LEVEL_TONE, weeklyPlan } from "@/lib/plan";
import { mergedFacts } from "@/lib/facts";
import { DAYS, EXAM_LABEL, KIND_LABEL, SLOT_LABEL, hhmm, type Slot, lessonName, isSession, isCompletion, type Course, type Deadline, type Lesson } from "@/lib/types";

const STATUS: Record<Lesson["status"], [string, string]> = {
  queued: ["בתור", "text-muted"],
  processing: ["בעיבוד", "text-warn"],
  transcribed: ["מחכה לכתיבה", "text-warn"],
  ready: ["מוכן", "text-good"],
  error: ["שגיאה", "text-bad"],
};

const HEB_PART: Record<string, number> = { א: 1, ב: 2, ג: 3, ד: 4 };
/** "חלק 2" / "חלק ב" in the title -> 2 (parts of one lecture share its number). */
function partOf(l: Lesson) {
  const m = (l.title ?? "").match(/חלק\s*['׳]?\s*(\d+|[אבגד](?![א-ת]))/);
  return m ? Number(m[1]) || HEB_PART[m[1]] || 0 : 0;
}

/**
 * In the order he studies them (04/11/2026): lecture N (part 1, part 2...) and then practice N - lecture, practice,
 * lecture, practice. Without a number they go last, by upload time.
 */
const KIND_RANK = (l: Lesson) => (l.kind === "lecture" ? 0 : l.kind === "practice" ? 1 : 2);

function byMeeting(a: Lesson, b: Lesson) {
  return (a.number ?? 999) - (b.number ?? 999)
    || KIND_RANK(a) - KIND_RANK(b)
    || partOf(a) - partOf(b)
    || a.created_at.localeCompare(b.created_at);
}

/** Status label; last year's lecture kept only for comparison is done once transcribed (it gets no chapter). */
function statusOf(l: Lesson): [string, string] {
  if (l.status === "transcribed" && (l.title ?? "").includes("(להשוואה)")) return ["📼 להשוואה - מוכן", "text-muted"];
  if (l.status === "queued" && (l.progress ?? "").startsWith("⏳")) return ["⏳ בתור", "text-muted"];
  return STATUS[l.status];
}

const ARCHIVE = "🗄️ ארכיון - לא בסדר הלימוד (מה שחסר בהרצאות כבר שולב בהן)";

/** Lectures and practices interleaved, then other material (a lab keeps one list). */
function groupLessons(ls: Lesson[], isLab: boolean): [string, Lesson[]][] {
  if (isLab) return [["", ls]];
  const groups: [string, Lesson[]][] = [
    ["📅 מפגשים", ls.filter(isSession).sort((a, b) => (a.number ?? 99) - (b.number ?? 99))],
    ["הרצאות ותרגולים", ls.filter((l) => (l.kind === "lecture" || l.kind === "practice" || isCompletion(l)) && !isSiteLesson(l) && !isSession(l)).sort(byMeeting)],
    // His rule 27/11/2026: he studies lecture -> practice -> exercises only. Extra material (course site, last year,
    // summaries) is never a lesson of its own: what a lecture lacks is merged into it (worker coverage.merge_extra),
    // and the rest is kept closed at the bottom.
    [ARCHIVE, ls.filter((l) => l.kind !== "lecture" && l.kind !== "practice" && !isCompletion(l) && !isSession(l))
      .sort((a, b) => (a.number ?? 99) - (b.number ?? 99))],
  ];
  return groups.filter(([, g]) => g.length);
}

export default async function CoursePage({ params }: PageProps<"/courses/[id]">) {
  const { id } = await params;
  const { sb, userId } = await requireUser();
  // 📝 graded assignments with solutions, when the course has them (communication systems, 16/11/2026)
  const { data: asg } = await sb.storage.from("study").list(`${userId}/materials/${id}`, { search: "assignments.json" });
  const hasAssignments = (asg ?? []).some((f) => f.name === "assignments.json");
  const [{ data: course }, { data: lessons }, { data: materials }, { data: deadlines }, stats, { data: facts }, { data: settings }, { data: slots }] = await Promise.all([
    sb.from("courses").select("*").eq("id", id).maybeSingle(),
    sb.from("lessons").select("id, kind, number, title, status, progress, read_at, created_at, source_url").eq("course_id", id).order("created_at"),
    sb.from("materials").select("id, title, kind, storage_path").eq("course_id", id).order("created_at"),
    sb.from("deadlines").select("*").eq("course_id", id).order("due_at"),
    topicStats(sb, id),
    sb.from("course_facts").select("id, category, text, lesson_id").eq("course_id", id).order("created_at"),
    sb.from("settings").select("is_reservist").eq("user_id", userId).maybeSingle(),
    sb.from("schedule_slots").select("*").eq("course_id", id).order("weekday").order("start_time"),
  ]);
  if (!course) notFound();
  const c = course as Course;
  if (c.kind === "self") redirect(`/self/${id}`); // self-study has its own page
  const { count: studyDocs } = await sb.from("study_docs").select("id", { count: "exact", head: true }).eq("course_id", id);
  // practice exams (13/12/2026: waves, then comm + digital) – the study page shows them even without study_docs
  const { count: mockQs } = await sb.from("exercises").select("id", { count: "exact", head: true }).eq("course_id", id).like("title", "🎯 מבחן תרגול%");
  const pastExams = (materials ?? []).some((m) => m.kind === "past_exam");
  // his week as a checklist with the next step and debts (13/12/2026)
  const track = await studyWeeks(sb, id, c.name, userId);
  const [plan, { data: grades }] = await Promise.all([
    weeklyPlan(sb).then((all) => all.find((p) => p.course.id === id)),
    sb.from("grades").select("*"),
  ]);
  // Grade needed here for a 90 average at the end of the degree, assuming the same grade in everything left.
  const gradeRows = forProjection((grades ?? []) as GradeRow[]);
  const open = pending(gradeRows).filter((r) => Number(r.credits) > 0);
  const mine = open.find((r) => sameCode(r.code, c.code) || r.name === c.name);
  const sofar = totals(gradeRows);
  const need90 = mine ? needed(90, sofar.sum, sofar.credits, open.reduce((a, r) => a + Number(r.credits), 0)) : null;
  // a part merged into another lesson ("📦 (שולב ב...)", his request 21/11/2026: one practice 5, not three) is hidden
  const ls = ((lessons ?? []) as Lesson[]).filter((l) => !(l.title ?? "").startsWith("📦 (שולב"));
  const merged = await mergedFacts(sb, userId, id, (facts ?? []) as Fact[]);
  const nextByKind = Object.fromEntries(["lecture", "practice", "lab", "other"]
    .map((k) => [k, Math.max(0, ...ls.filter((l) => l.kind === k).map((l) => l.number ?? 0)) + 1]));
  const upcoming = ((deadlines ?? []) as Deadline[]).filter((d) => !d.done || !isPast(d.due_at));
  const answered = stats.reduce((a, s) => a + s.answered, 0);
  const readyCount = ls.filter((l) => l.status === "ready").length;
  const readCount = ls.filter((l) => l.status === "ready" && l.read_at).length;

  const header = (
      <header>
        <div className="flex justify-between items-start gap-3">
          <div>
            <h1 className="text-2xl font-bold">{c.name}</h1>
            <p className="text-sm text-muted mt-0.5">
              {KIND_LABEL[c.kind]}
              {c.year ? ` · שנה ${c.year}` : ""}
              {c.semester ? ` · סמסטר ${c.semester}` : ""}
              {c.lecturer ? ` · ${c.lecturer}` : ""}
            </p>
          </div>
          <Link href={`/courses/${id}/edit`} className="btn-ghost text-sm">עריכה</Link>
        </div>
        <div className="flex flex-wrap gap-2 mt-3">
          {c.exam_type && <span className="chip">מבחן: {EXAM_LABEL[c.exam_type]}</span>}
          {c.grade_weights.map((w) => <span key={w.name} className="chip">{w.name} {w.weight}%</span>)}
          {c.archived && <span className="chip">בארכיון</span>}
          {need90 !== null && (
            <Link href="/grades" className="chip">🎯 לממוצע 90 בסוף התואר: {need90 > 100 ? "לא אפשרי" : `צריך ${Math.ceil(need90)}`}</Link>
          )}
        </div>
        {c.notes && <p className="text-sm text-muted mt-2 whitespace-pre-line">{c.notes}</p>}
        {(slots ?? []).length > 0 && (
          <ul className="text-sm mt-2 space-y-0.5">
            {((slots ?? []) as Slot[]).map((s) => (
              <li key={s.id} className="text-muted">
                🕒 {SLOT_LABEL[s.kind]}: יום {DAYS[s.weekday]} {hhmm(s.start_time)}–{hhmm(s.end_time)}{s.room ? ` · חדר ${s.room}` : ""}
              </li>
            ))}
          </ul>
        )}
      </header>
  );

  // Lab 2 (03/11/2026): only what he uses - the practical exam, entry quizzes, summary reports, the lecturer's
  // recorded remarks about the exam, and files. Lessons, exercises and summaries are not shown (nothing is deleted).
  if (c.kind === "lab") {
    const reports = (materials ?? []).filter((m) => /דוח מסכם/.test(m.title));
    const recordings = ls.filter((l) => (l.title ?? "").startsWith("🎙️"));
    // One lesson per experiment (11/11/2026): the chapter, then its video and podcast on the lesson page.
    const experiments = ls.filter((l) => l.kind === "lab").sort((a, b) => (a.number ?? 99) - (b.number ?? 99));
    return (
      <div className="space-y-5">
        <BackLink href={"/courses"}>→ כל הקורסים</BackLink>
        {header}
        <div className="grid grid-cols-2 gap-3">
          <Link href={`/courses/${id}/practical`} className="card text-center font-medium">🧪 מבחן מעשי</Link>
          <Link href={`/courses/${id}/entry`} className="card text-center font-medium">🎯 בוחני כניסה</Link>
        </div>
        <Link href={`/courses/${id}/entry#report`} className="card block text-center font-medium bg-accent-soft">
          ✍️ להכניס את השאלות שהיו בבוחן הכניסה בניסוי
        </Link>
        {experiments.length > 0 && (
          <Fold id="lab-experiments" title="🔬 הניסויים – פרק, סרטון ופודקאסט" hint={`${experiments.length}`}>
            <ul className="divide-y divide-line">
              {experiments.map((l) => (
                <li key={l.id}>
                  <Link href={`/lessons/${l.id}`} className="flex justify-between gap-3 py-2.5 text-sm">
                    <span>ניסוי {l.number}{l.title ? ` · ${l.title}` : ""}</span>
                    <span className={`text-xs shrink-0 ${statusOf(l)[1]}`}>{statusOf(l)[0]}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </Fold>
        )}
        <LabUploads courseId={id} userId={userId} reports={reports.map((m) => m.title)} />
        {recordings.length > 0 && (
          <Fold id="lab-recordings" title="🎙️ מה המרצה אמרה על המבחן" hint={`${recordings.length}`}>
            <ul className="divide-y divide-line">
              {recordings.map((l) => (
                <li key={l.id}>
                  <Link href={`/lessons/${l.id}`} className="flex justify-between py-2.5 text-sm">
                    <span>{l.title}</span>
                    <span className={`text-xs ${statusOf(l)[1]}`}>{statusOf(l)[0]}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </Fold>
        )}
        <CourseFacts courseId={id} facts={(facts ?? []) as Fact[]} merged={merged} reservist={!!settings?.is_reservist}
          lessonNames={new Map(ls.map((l) => [l.id, lessonName(l)]))} />
        <Fold id="files" title="קבצים (חוברות, דוחות, מבחנים מעשיים קודמים)" hint={`${(materials ?? []).length}`}>
          <Materials courseId={id} userId={userId} items={materials ?? []} isLab />
        </Fold>
        <Fold id="tasks" title="משימות" hint={`${upcoming.length} פתוחות`}>
          {upcoming.length ? (
            <ul className="divide-y divide-line">{upcoming.map((d) => <DeadlineRow key={d.id} d={d} />)}</ul>
          ) : <p className="text-sm text-muted py-2">אין משימות פתוחות.</p>}
        </Fold>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <BackLink href={"/courses"}>→ כל הקורסים</BackLink>
      {header}

      {track && <StudyTrack courseId={id} data={track} />}

      {!!(studyDocs || mockQs || pastExams) && <Link href={`/courses/${id}/study`} className="card block text-center font-semibold bg-accent-soft">🎯 מבחנים: מבחני עבר ומבחני תרגול</Link>}
      <Link href={`/courses/${id}/warmup`} className="card block text-center font-semibold bg-accent-soft">🔥 חימום לפני השיעור הבא</Link>

      <div className="grid grid-cols-2 gap-3">
        {/* the course chat was removed (his request 27/11/2026: he hardly uses it) */}
        <Link href={`/courses/${id}/exercises`} className="card text-center font-medium">✍️ תרגילים</Link>
        <Link href={`/courses/${id}/forecast`} className="card text-center font-medium">🎯 מבחן צפוי</Link>
        {hasAssignments && <Link href={`/courses/${id}/assignments`} className="card text-center font-medium">📝 מטלות ופתרונות</Link>}
        <Link href={`/words?course=${id}`} className="card text-center font-medium">🔤 מילים באנגלית</Link>
        <Link href={`/courses/${id}/doc/formulas`} className="card text-center font-medium">📄 דף נוסחאות</Link>
      </div>

      {plan && (
        <Fold id="plan" title="המצב שלי מול הכיתה"
          hint={<span className={`text-xs rounded-full px-2 py-0.5 ${LEVEL_TONE[plan.level]}`}>{LEVEL_LABEL[plan.level]}</span>}>
          {/* Lectures and practices are counted separately in every course (the lab has its own page above). */}
          <div className="grid grid-cols-4 gap-2 text-center">
            {[[plan.lectures, "הרצאות בכיתה"], [plan.practices, "תרגולים בכיתה"], [plan.read, "קראתי"]].map(([n, label]) => (
              <div key={label} className="rounded-xl bg-accent-soft p-2">
                <div className="text-xl font-bold">{n}</div>
                <div className="text-xs text-muted">{label}</div>
              </div>
            ))}
            <div className="rounded-xl bg-accent-soft p-2">
              <div className="text-xl font-bold">{plan.mastery === null ? "—" : `${plan.mastery}%`}</div>
              <div className="text-xs text-muted">שליטה בחומר</div>
            </div>
          </div>
          {plan.reasons.length > 0 && <p className="text-sm text-muted mt-3">השבוע: {plan.reasons.join(" · ")}</p>}
          {plan.reminders.length > 0 && (
            <ul className="text-sm mt-2 space-y-1">
              {plan.reminders.map((r) => <li key={r.text}><Link href={r.href}>📌 {r.text}</Link></li>)}
            </ul>
          )}
        </Fold>
      )}

      {(c.syllabus_topics?.length ?? 0) > 0 && plan && (
        <Fold id="syllabus" title="הסילבוס" hint={`נלמדו ${plan.covered.size}/${c.syllabus_topics!.length}`}>
          <ol className="space-y-1.5 text-sm">
            {c.syllabus_topics!.map((t, i) => {
              const n = i + 1;
              const taught = plan.covered.has(n);
              const read = plan.readCovered.has(n);
              return (
                <li key={n} className="flex gap-2">
                  <span className="w-5 shrink-0 text-center">{read ? "✅" : taught ? "🟡" : "⚪"}</span>
                  <span className={taught ? "" : "text-muted"}>{n}. {t}</span>
                </li>
              );
            })}
          </ol>
          <p className="text-xs text-muted mt-3">✅ נלמד וקראתי · 🟡 נלמד בכיתה ועוד לא קראתי · ⚪ עוד לא נלמד</p>
        </Fold>
      )}

      <CourseFacts courseId={id} facts={(facts ?? []) as Fact[]} merged={merged} reservist={!!settings?.is_reservist}
        lessonNames={new Map(ls.map((l) => [l.id, lessonName(l)]))} />

      <Fold id="add" title="➕ הוספת הרצאה / תרגול">
        <AddLesson courseId={id} userId={userId} nextByKind={nextByKind} isLab={false} />
      </Fold>

      <Fold id="lessons" title="חומר הקורס" hint={readyCount > 0 ? `קראת ${readCount}/${readyCount}` : `${ls.length}`}>
        {readyCount > 0 && (
          <div className="h-1.5 rounded-full bg-bg overflow-hidden mb-2">
            <div className="h-full bg-good" style={{ width: `${(100 * readCount) / readyCount}%` }} />
          </div>
        )}
        {ls.length ? (
          groupLessons(ls, false).map(([label, group]) => (
            <details key={label} open={label !== ARCHIVE}>
              {label && <summary className="text-sm text-muted mt-3 cursor-pointer">{label} ({group.length})</summary>}
              <ul className="divide-y divide-line">
                {group.map((l) => (
                  <li key={l.id}>
                    <Link href={`/lessons/${l.id}`} className="flex items-center justify-between gap-3 py-3">
                      <span className="min-w-0">
                        <span className={`font-medium ${l.read_at ? "text-muted" : ""}`}>{lessonName(l)}</span>
                        {l.title && l.kind !== "web" && !isSession(l) && <span className="text-sm text-muted"> · {l.title}</span>}
                        {l.read_at && <span className="text-xs text-good"> ✓ נקרא</span>}
                      </span>
                      <span className={`text-xs shrink-0 ${statusOf(l)[1]}`}>{statusOf(l)[0]}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </details>
          ))
        ) : (
          <p className="text-sm text-muted py-2">עוד אין חומר. הדבק קישור לזום למעלה.</p>
        )}
      </Fold>

      {stats.length > 0 && (
        <Fold id="stats" title="איפה אני עומד" hint={stats.some(isWeak) ? `${stats.filter(isWeak).length} לחזק` : `${stats.length} נושאים`}>
          <p className="text-xs text-muted mb-3">
            לפי התשובה האחרונה לכל שאלה. {answered ? "" : "פתור שאלונים כדי לראות את המצב."}
          </p>
          <ul className="space-y-2.5">
            {stats.sort((a, b) => (pct(a) ?? 101) - (pct(b) ?? 101)).map((s) => {
              const p = pct(s);
              return (
                <li key={s.topic}>
                  <Link href={`/courses/${id}/practice?topic=${encodeURIComponent(s.topic)}`}>
                    <div className="flex justify-between text-sm">
                      <span>{s.topic}{isWeak(s) && <span className="text-bad"> · לחזק</span>}</span>
                      <span className="text-muted">{p === null ? "לא נבדק" : `${p}%`} · {s.answered}/{s.total}</span>
                    </div>
                    <div className="mt-1 h-1.5 rounded-full bg-bg overflow-hidden">
                      <div className={`h-full ${p === null ? "" : p < 70 ? "bg-bad" : p < 85 ? "bg-warn" : "bg-good"}`}
                        style={{ width: `${p ?? 0}%` }} />
                    </div>
                  </Link>
                </li>
              );
            })}
          </ul>
        </Fold>
      )}

      {readyCount > 0 && (
        <Studio courseId={id} items={(await loadMedia(sb, { courseId: id }))?.filter((m) => m.kind !== "examples") ?? null}
          lessons={ls.filter((l) => l.status === "ready").map((l) => ({ id: l.id, label: `${lessonName(l)}${l.title && l.kind !== "web" && !isSession(l) ? ` · ${l.title}` : ""}` }))} />
      )}

      <Fold id="files" title="קבצים (מצגות, מבחני עבר, סילבוס)" hint={`${(materials ?? []).length}`}>
        <Materials courseId={id} userId={userId} items={materials ?? []} />
        <SiteImport courseId={id} imported={(materials ?? []).some((m) => m.storage_path.endsWith("/site.md"))} />
      </Fold>

      <Fold id="tasks" title="משימות ומבחנים" hint={`${upcoming.length} פתוחות`}>
        <Link href={`/deadlines?course=${id}`} className="text-sm text-accent">+ הוספה</Link>
        {upcoming.length ? (
          <ul className="divide-y divide-line">{upcoming.map((d) => <DeadlineRow key={d.id} d={d} />)}</ul>
        ) : (
          <p className="text-sm text-muted py-2">אין משימות פתוחות.</p>
        )}
      </Fold>
    </div>
  );
}
