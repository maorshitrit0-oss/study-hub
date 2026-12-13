import type { SupabaseClient } from "@supabase/supabase-js";
import { israelLocalToIso } from "./format";
import { SEMESTER_START } from "./recordings";
import { lessonName, type Slot } from "./types";

const DAY_MS = 864e5;
const PREFIX = "prep:";
const NEXT = { lecture: "ההרצאה הבאה", practice: "התרגול הבא" } as const;

const israelDate = (d: Date) => new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Jerusalem" }).format(d);

/** Start of the course's first class after `from`: same kind (lecture/practice) if the timetable has one. */
function nextClass(slots: Slot[], courseId: string, kind: string, from: Date) {
  const mine = slots.filter((s) => s.course_id === courseId);
  const pool = mine.some((s) => s.kind === kind) ? mine.filter((s) => s.kind === kind) : mine;
  for (let k = 1; k <= 14 && pool.length; k++) {
    const date = israelDate(new Date(from.getTime() + k * DAY_MS));
    const weekday = new Date(`${date}T12:00:00Z`).getUTCDay();
    const slot = pool.filter((s) => s.weekday === weekday).sort((a, b) => a.start_time.localeCompare(b.start_time))[0];
    if (slot) return israelLocalToIso(`${date}T${slot.start_time.slice(0, 5)}`);
  }
  return new Date(from.getTime() + 7 * DAY_MS).toISOString();
}

/**
 * Every lecture/practice gets a task "learn it before the next class of the course", due when that class starts;
 * the task closes itself once the chapter is marked read. Idempotent - runs when the task list is shown.
 */
export async function syncPrepTasks(sb: SupabaseClient) {
  const [{ data: lessons }, { data: slots }, { data: tasks }, { data: courses }] = await Promise.all([
    sb.from("lessons").select("id, course_id, kind, number, title, read_at, created_at")
      .in("kind", ["lecture", "practice"]).gte("created_at", `${SEMESTER_START}T00:00:00+03:00`),
    sb.from("schedule_slots").select("*"),
    sb.from("deadlines").select("id, external_uid, done, title").like("external_uid", `${PREFIX}%`),
    sb.from("courses").select("id, kind, name"),
  ]);
  const kinds = new Map((courses ?? []).map((c) => [c.id, c.kind]));
  // A course with a study checklist on its page (lib/studyTrack, 13/12/2026) gets no "📖 ללמוד את..." tasks: the
  // checklist replaces them (they came in duplicates, one per part). Open ones are closed, never deleted.
  const { methodOf } = await import("./studyTrack");
  const tracked = new Set((courses ?? []).filter((c) => methodOf(c.name ?? "")).map((c) => c.id));
  const have = new Map((tasks ?? []).map((t) => [t.external_uid as string, t]));
  const add = [];
  // A course with no lecture / practice in the timetable (random signals: a retake studied in Thursday sessions from
  // old recordings) gets no "learn before the next class" tasks - and the ones it had close (his screenshot 14/11/2026).
  const inClass = new Set(((slots ?? []) as Slot[]).filter((s) => s.kind === "lecture" || s.kind === "practice").map((s) => s.course_id));
  for (const l of lessons ?? []) {
    if (!["course", "project"].includes(kinds.get(l.course_id) ?? "")) continue;
    if (!inClass.has(l.course_id) || tracked.has(l.course_id)) {
      const t = have.get(PREFIX + l.id);
      if (t && !t.done) await sb.from("deadlines").update({ done: true }).eq("id", t.id);
      continue;
    }
    const title = `📖 ללמוד את ${lessonName(l)} לפני ${NEXT[l.kind as keyof typeof NEXT]}`;
    const t = have.get(PREFIX + l.id);
    if (t) {
      // Follow the lesson: read -> done; renumbered -> new title.
      if ((l.read_at && !t.done) || t.title !== title) await sb.from("deadlines").update({ done: t.done || !!l.read_at, title }).eq("id", t.id);
      continue;
    }
    add.push({
      course_id: l.course_id,
      kind: "other",
      title,
      due_at: nextClass((slots ?? []) as Slot[], l.course_id, l.kind, new Date(l.created_at)),
      done: !!l.read_at,
      notes: "נוצר אוטומטית. נסגר לבד כשמסמנים את הפרק כנקרא.",
      external_uid: PREFIX + l.id,
    });
  }
  if (add.length) await sb.from("deadlines").upsert(add, { onConflict: "user_id,external_uid", ignoreDuplicates: true });
  // "📝" homework heard in an OLD recording of such a course is not his (random signals: a retake, his assignments are
  // already graded 100%; his screenshot 16/11/2026 - "solve homework 1-6" on a Monday). Closed, never deleted.
  const { data: hw } = await sb.from("deadlines").select("id, course_id").like("external_uid", "hw:%").eq("done", false);
  for (const t of hw ?? []) {
    if (t.course_id && kinds.has(t.course_id) && !inClass.has(t.course_id)) await sb.from("deadlines").update({ done: true }).eq("id", t.id);
  }
}

/**
 * One-off repair: the Moodle tasks of 22/10/2026 were inserted by SQL that looked for "ליניאר", but his course is
 * spelled "לינאריים", so they were left without a course. Attach them (and any like them) to the right course.
 */
export async function attachOrphanTasks(sb: SupabaseClient) {
  // The add form numbered practices after the lectures, so the first waves practice became "תרגול 2" (fixed 22/10/2026).
  const { data: waves } = await sb.from("courses").select("id").like("name", "%גלים ומערכות%");
  for (const c of waves ?? []) {
    const { data: pr } = await sb.from("lessons").select("id, number").eq("course_id", c.id).eq("kind", "practice");
    if (pr?.length === 1 && pr[0].number === 2) await sb.from("lessons").update({ number: 1 }).eq("id", pr[0].id);
  }
  // Readable Moodle screenshot (22/10/2026): linear circuits assignments 1-5 all close Fri 08/01/2027 23:00.
  await sb.from("deadlines").update({
    due_at: "2027-01-08T23:00:00+02:00", check_due: false,
    notes: "לפי המודל: נפתחה 21/10/2026, נסגרת יום שישי 08/01/2027 בשעה 23:00 (כל 5 המטלות באותו מועד).",
  }).like("external_uid", "moodle-shot-linear-%").eq("check_due", true);
  const { data: orphans } = await sb.from("deadlines").select("id, external_uid").is("course_id", null).like("external_uid", "moodle-shot-%");
  if (!orphans?.length) return;
  const { data: courses } = await sb.from("courses").select("id, name, kind").neq("kind", "lab");
  const find = (re: RegExp) => (courses ?? []).find((c) => re.test(c.name))?.id;
  const target: Record<string, string | undefined> = { linear: find(/לינאר|ליניאר/), java: find(/java/i) };
  for (const o of orphans) {
    const key = (o.external_uid as string).replace(/^moodle-shot-/, "").replace(/-\d+$/, "");
    if (target[key]) await sb.from("deadlines").update({ course_id: target[key] }).eq("id", o.id);
  }
}

/** Close the lesson's prep task when it is read (and reopen it if the read mark is removed). */
export async function closePrepTask(sb: SupabaseClient, lessonId: string, read: boolean) {
  await sb.from("deadlines").update({ done: read }).eq("external_uid", PREFIX + lessonId);
}
