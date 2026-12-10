import type { SupabaseClient } from "@supabase/supabase-js";
import { fetchAll } from "./fetchAll";
import { classMeetings } from "./recordings";
import { semesterWeek } from "./week";
import type { Exercise } from "@/components/Exercises";

export type ExerciseRow = Exercise & {
  course_id: string; lesson_id: string | null; material_id: string | null; ord: number;
  fits_lesson_id?: string | null; duplicate?: boolean; // supabase/exercises_assign.sql
};

const STUDY_IMG = /\]\(study:([^)\s]+)\)/g;

/** Replaces `study:<path>` image links in exercises with signed URLs of `<userId>/<path>` (bucket "study", 6 h). */
export async function signStudyImages(sb: SupabaseClient, userId: string, rows: Exercise[]) {
  const paths = [...new Set(rows.flatMap((x) => [...`${x.question_md}\n${x.solution_md ?? ""}`.matchAll(STUDY_IMG)].map((m) => m[1])))];
  if (!paths.length) return;
  const { data } = await sb.storage.from("study").createSignedUrls(paths.map((p) => `${userId}/${p}`), 6 * 3600);
  const url = new Map(paths.map((p, i) => [p, data?.[i]?.signedUrl ?? ""]));
  const swap = (md: string) => md.replace(STUDY_IMG, (all, p: string) => (url.get(p) ? `](${url.get(p)})` : all));
  for (const x of rows) {
    x.question_md = swap(x.question_md);
    if (x.solution_md) x.solution_md = swap(x.solution_md);
  }
}

const israelDate = (d: Date) => new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Jerusalem" }).format(d);

/**
 * Exercises by semester week, per course: a lesson's exercises belong to the week it was taught (by the timetable); a
 * file exercise belongs to the week of the one lesson it was placed in (worker/exercises.py assign).
 */
export async function exercisesByWeek(sb: SupabaseClient, courseId?: string, userId?: string) {
  const [{ held }, rows, { data: lessons }, { data: materials }, where] = await Promise.all([
    classMeetings(sb),
    fetchAll<ExerciseRow>(() => {
      const q = sb.from("exercises").select("*").order("created_at").order("ord");
      return courseId ? q.eq("course_id", courseId) : q;
    }).catch(() => [] as ExerciseRow[]),
    (courseId ? sb.from("lessons").select("id, course_id, kind, number, title, topics, created_at").eq("course_id", courseId)
      : sb.from("lessons").select("id, course_id, kind, number, title, topics, created_at")),
    (courseId ? sb.from("materials").select("id, title").eq("course_id", courseId) : sb.from("materials").select("id, title")),
    // the exact page / slide of each exercise (worker/locate.py), his request 08/11/2026
    (courseId && userId ? sb.storage.from("study").download(`${userId}/materials/${courseId}/exercise_where.json`)
      .then(async ({ data }) => (data ? JSON.parse(await data.text()) as Record<string, string> : {})).catch(() => ({}))
      : Promise.resolve({} as Record<string, string>)),
  ]);
  // The exam question as a picture (his request 10/12/2026): ![..](study:materials/<cid>/exq/<id>.png) in the markdown
  // is a private file of his - signed here, so the exercise shows the original question with its drawing.
  if (userId) await signStudyImages(sb, userId, rows);
  // The week a lesson was TAUGHT, by the university timetable: lecture N is the course's Nth lecture meeting, practice N
  // its Nth practice (he uploads a week late, so the upload date or upload order would put it a week off).
  const meetingDates = new Map<string, string[]>(); // `${course}|${kind}` -> dates of its meetings, in order
  for (const m of [...held].sort((a, b) => a.date.localeCompare(b.date))) {
    const k = `${m.slot.course_id}|${m.slot.kind}`;
    const list = meetingDates.get(k) ?? [];
    if (list.at(-1) !== m.date) list.push(m.date); // two slots of the same kind on one day = one meeting
    meetingDates.set(k, list);
  }
  const lessonWeek = new Map<string, number>();
  const lessonDate = new Map<string, string>();
  for (const l of lessons ?? []) {
    const date = l.number ? meetingDates.get(`${l.course_id}|${l.kind}`)?.[l.number - 1] : undefined;
    if (date) lessonDate.set(l.id, `${date.slice(8, 10)}/${date.slice(5, 7)}`);
    // His way of studying (11/11/2026): "week N" = lecture N + practice N, whatever the calendar says. A study
    // session "מפגש N" is week N too; a TA notebook waiting for a later lecture ("📦 ...") is in no week yet.
    const title = (l.title ?? "") as string;
    if (title.startsWith("📦")) continue;
    // A completion ("🔁 השלמה להרצאה N") belongs to week N - not to the calendar week it was written in (it showed as
    // week 6 with no lecture 6, his remark 23/11/2026).
    const comp = title.match(/^🔁 השלמה ל(?:הרצאה|תרגול) (\d+)/);
    if (comp) {
      lessonWeek.set(l.id, Number(comp[1]));
      continue;
    }
    if (l.number && (l.kind === "lecture" || l.kind === "practice" || title.startsWith("מפגש "))) {
      lessonWeek.set(l.id, l.number);
      continue;
    }
    lessonWeek.set(l.id, date ? semesterWeek(date) : semesterWeek(israelDate(new Date(l.created_at))));
  }
  const fileName = new Map((materials ?? []).map((m) => [m.id, m.title as string]));
  const KIND: Record<string, string> = { lecture: "הרצאה", practice: "תרגול" };
  const lessonName = new Map((lessons ?? []).map((l) => [l.id, (l.title ?? "").startsWith("מפגש ") ? (l.title as string).split(" · ").slice(0, 2).join(" · ") :
    `${KIND[l.kind] ?? "שיעור"}${l.number ? ` ${l.number}` : ""}${lessonDate.has(l.id) ? ` (${lessonDate.get(l.id)})` : ""}`]));
  // Where each exercise comes from, shown on it: the lesson, or the file (homework / past exam / exercise booklet).
  const labeled = rows.map((x) => ({
    ...x,
    label: x.material_id ? `📄 מקובץ של הקורס: ${fileName.get(x.material_id) ?? "קובץ"}` : x.lesson_id ? `🎓 ${lessonName.get(x.lesson_id) ?? "שיעור"}` : undefined,
    where: (where as Record<string, string>)[x.id] || undefined,
  }));

  /**
   * The exercises of semester week w in a course: from its lessons, then file exercises placed in one of its lessons
   * (worker/exercises.py assign: the earliest lesson after which the whole exercise can be solved). Each exercise is
   * in exactly one week; one not placed yet (material not taught) or a duplicate of a class exercise is in no week.
   */
  function forWeek(course: string, w: number) {
    const fromLessons = labeled.filter((x) => x.course_id === course && x.lesson_id && lessonWeek.get(x.lesson_id) === w);
    const fromFiles = labeled.filter((x) => x.course_id === course && !x.lesson_id && !x.duplicate && x.fits_lesson_id
      && lessonWeek.get(x.fits_lesson_id) === w).sort((a, b) => Number(b.exam_style) - Number(a.exam_style));
    return { fromLessons, fromFiles };
  }
  const fileExercises = (course: string) => labeled.filter((x) => x.course_id === course && !x.lesson_id);
  /** The week after which a file (e.g. "מטלה 3") can be solved: the last week that taught one of its topics. */
  function fileReadyWeek(course: string, materialId: string) {
    const mine = labeled.filter((x) => x.course_id === course && x.material_id === materialId && !x.duplicate);
    if (!mine.length || mine.some((x) => !x.fits_lesson_id)) return null; // part of it not taught yet
    return Math.max(...mine.map((x) => lessonWeek.get(x.fits_lesson_id!) ?? 0)) || null;
  }
  /** The week an exercise is in (lesson or placed file exercise), or undefined. */
  const weekOf = (x: ExerciseRow) => x.lesson_id ? lessonWeek.get(x.lesson_id)
    : !x.duplicate && x.fits_lesson_id ? lessonWeek.get(x.fits_lesson_id) : undefined;
  /** The weeks the course has, 1..the last one with a lecture / practice / exercise. */
  function weeksOf(course: string) {
    const ls = (lessons ?? []).filter((l) => l.course_id === course).map((l) => lessonWeek.get(l.id) ?? 0);
    return Math.max(1, ...ls.filter((n) => n < 40));
  }
  return { forWeek, fileExercises, fileReadyWeek, weekOf, weeksOf, all: labeled, byId: new Map(labeled.map((x) => [x.id, x])) };
}

/**
 * One task per course for his study week: "✍️ לפתור: <course> שבוע N - k תרגילים" (closes when all are marked solved).
 * Runs when home or the task list loads, like the other synced tasks.
 */
export async function syncExerciseTasks(sb: SupabaseClient) {
  const { studyWeek, STUDY_LAG, weekDays } = await import("./week");
  const { israelLocalToIso } = await import("./format");
  const w = studyWeek();
  const [{ forWeek, weeksOf }, { data: courses }, { data: tasks }] = await Promise.all([
    exercisesByWeek(sb),
    sb.from("courses").select("id, name").eq("archived", false).neq("kind", "self"),
    sb.from("deadlines").select("id, external_uid, done, title").like("external_uid", "ex:%"),
  ]);
  const have = new Map((tasks ?? []).map((t) => [t.external_uid as string, t]));
  const add = [];
  for (const c of courses ?? []) {
    const cw = weeksOf(c.id); // week N = lecture N: the course's latest week
    const { fromLessons, fromFiles } = forWeek(c.id, cw);
    const list = [...fromLessons, ...fromFiles];
    if (!list.length) continue;
    const left = list.filter((x) => !x.done_at).length;
    const uid = `ex:${c.id}:${cw}`;
    const title = `✍️ לפתור: ${c.name} שבוע ${cw} (הרצאה ותרגול ${cw}) - ${list.length} תרגילים`;
    const t = have.get(uid);
    if (t) {
      if ((!left) !== t.done || t.title !== title) await sb.from("deadlines").update({ done: !left, title }).eq("id", t.id);
      continue;
    }
    add.push({
      course_id: c.id, kind: "other", title, done: !left,
      due_at: israelLocalToIso(`${weekDays(w + STUDY_LAG).end}T20:00`),
      notes: `נוצר אוטומטית. התרגילים: /courses/${c.id}/exercises?w=${cw} - נסגר לבד כשמסמנים את כולם כפתורים.`,
      external_uid: uid,
    });
  }
  if (add.length) await sb.from("deadlines").upsert(add, { onConflict: "user_id,external_uid", ignoreDuplicates: true });
}
