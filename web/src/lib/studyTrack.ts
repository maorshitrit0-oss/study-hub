import type { SupabaseClient } from "@supabase/supabase-js";
import { exercisesByWeek } from "./exercises";
import { understandingOnly } from "./review";

/**
 * How he studies each course, and his week as a checklist (his request 13/12/2026: "when I open the course it tells me
 * today you do 1, 2, 3 and runs with me; I see where I stand; I stay clean of debts"). One day a week per course until
 * the end of the semester; he is always one week behind the class (he studies week N while the class is in N+1), so
 * "this week" = the latest week he uploaded, and anything left in an earlier week is a 🔴 debt.
 */

export type StepKind = "read" | "brief" | "video" | "watch" | "quiz" | "exercises" | "practical" | "words";

type Method = {
  day: number;              // his study day for the course (0 = Sunday)
  how: string[];            // "how to study this course", a few lines
  lecture: StepKind[];      // steps for each lecture, in order
  practice: StepKind[];     // steps for each practice, in order
  week: StepKind[];         // once a week, after the practice
  exam: string[];           // the road to the exam (dates from his exam table)
};

const BASE: Pick<Method, "lecture" | "practice" | "week"> = {
  lecture: ["read", "quiz"], practice: ["read"], week: ["exercises"],
};

/** Matched by course name (the ids differ between the two Supabase projects' history, names do not). */
const METHODS: [RegExp, Method][] = [
  [/גלים/, {
    ...BASE, day: 0,
    how: [
      "לא צופים בהקלטה – הפרק מחליף אותה (רק קטע שלא ברור).",
      "📖 פרק ההרצאה ← ❓ חידון (טעות = לקרוא את הנושא בפרק) ← 📖 פרק התרגול ← ✍️ תרגילי השבוע לבד על דף.",
      "המבחן דומה מאוד לדוגמאות מההרצאות: כל שבוע שאלה אחת ממבחן תרגול עם שעון (🧭 מסלול למידה).",
      "🪖 במבחן: 4 מתוך 5 סעיפים בשאלות 1–2, ושאלה 3 כולה. דף הנוסחאות של הקורס ודיאגרמת סמית מצורפים.",
    ],
    exam: [
      "עד 7/1: יום ראשון בשבוע – השבוע החדש + שאלה ממבחן תרגול.",
      "7/1 מבחן מלא (שעתיים) · 8/1 נקודות חלשות · 9/1 מבחן מלא · 10/1 מבחני עבר · 11/1 חזרה קלה.",
      "12/1 המבחן.",
    ],
  }],
  [/תקשורת/, {
    ...BASE, day: 1,
    how: [
      "לא צופים בהקלטה – הפרק מחליף אותה.",
      "📖 פרק ההרצאה ← ❓ חידון ← 📖 פרק התרגול ← ✍️ תרגילי השבוע לבד על דף (כמו במבחן: לנמק כל שלב, יחידות dB/dBm).",
      "שרשור רכיבים, ספרת רחש ו-MDS חוזרים כל שנה – אלה שאלות המבחן הראשונות לתרגל.",
      "🪖 במבחן: 2 שאלות × 5 סעיפים, מותר לדלג על 1.5 סעיפים. מצורפים דף זהויות וטבלת בסל.",
    ],
    exam: [
      "עד סוף הסמסטר: יום שני בשבוע.",
      "25/1–1/2: כל יום סעיף–שניים ממבחני תרגול ומבחני עבר · 30/1 מבחן מלא (שעה וחצי).",
      "2/2 המבחן.",
    ],
  }],
  [/ספרתיים/, {
    ...BASE, day: 2, week: ["exercises", "words"],
    how: [
      "לא צופים בהקלטה – הפרק מחליף אותה.",
      "📖 פרק ההרצאה ← ❓ חידון ← 📖 פרק התרגול ← ✍️ תרגילים (אמריקאי – תמיד לכתוב את כל הדרך במחברת).",
      "המבחן כולו באנגלית: 🔤 10 מילים בשבוע לפחות (עמוד המילים).",
      "🪖 במבחן: 11 שאלות במחשב, 90 דק', חומר פתוח לא אלקטרוני – 8 הטובות נספרות.",
    ],
    exam: [
      "עד סוף הסמסטר: יום שלישי בשבוע.",
      "13/1–24/1: 3–4 שאלות ביום עם שעון (8 דק' לשאלה) · 22/1 מועד א 2026 כמבחן מלא.",
      "25/1 המבחן.",
    ],
  }],
  [/Java|ג'אווה/i, {
    day: 3, lecture: ["read", "brief", "video", "quiz"], practice: ["watch", "read"], week: ["exercises"],
    how: [
      "הרצאה: לא צופים – 📖 הפרק המלא ← 📝 הסיכום המתומצת ← 🎬 סרטון ההסבר ← ❓ חידון.",
      "תרגול: 🎬 צופים בתרגול ← 📖 פרק התרגול ← ✍️ תרגילים.",
      "המבחן אמריקאי במחשב: \"מה יודפס\" ומעקב אחרי קוד – לכתוב את הדרך, להבין כל שורה.",
      "הציון: 80% מבחן + 20% מיני-פרויקט בסוף הסמסטר.",
    ],
    exam: [
      "עד סוף הסמסטר: יום רביעי בשבוע.",
      "מתחילים חזרה כבר בשבוע של 4/1 (שלושה מבחנים צמודים: 17/1, 18/1, 19/1).",
      "17/1 המבחן.",
    ],
  }],
  [/מיקרו/, {
    day: 3, lecture: ["watch", "brief", "quiz"], practice: ["watch", "brief"], week: ["exercises", "practical"],
    how: [
      "צופים בהרצאה ובתרגול (שניהם מעניינים) ← 📝 הסיכום המתומצת. משהו לא ברור? 📖 הפרק המלא.",
      "❓ חידון ← ✍️ תרגילים ← 🛠️ תרגיל מעשי (קוד אמיתי – להבין את המערכת).",
      "שאלות מבחן: קודם מועד א ומועד ב, אחר כך תאומים באותן נקודות הבנה.",
      "🪖 במבחן: 4 משאלות 1–6 (10 נק') ושתי שאלות הקוד 7–8 (20 נק').",
    ],
    exam: [
      "עד סוף הסמסטר: יום רביעי בשבוע.",
      "חזרה מהשבוע של 4/1 · מבחני עבר עם שעון.",
      "18/1 המבחן.",
    ],
  }],
  [/ליניאר|לינאר/, {
    ...BASE, day: 4,
    how: [
      "לא צופים בהקלטה – קוראים: 📖 פרק ההרצאה ← ❓ חידון ← 📖 פרק התרגול.",
      "✍️ תרגילי השבוע = שאלות מבחן של גדי גולן (הוא חוזר על אותם סוגי שאלות).",
      "אמריקאי – לכתוב את כל הדרך במחברת.",
      "🪖 במבחן: 5 מתוך 6. המטלות רשות (מגישים בכל זאת).",
    ],
    exam: [
      "עד סוף הסמסטר: יום חמישי בשבוע.",
      "חזרה מהשבוע של 4/1 · מבחני גולן עם שעון.",
      "19/1 המבחן.",
    ],
  }],
];

export const DAY_NAME = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"];

export function methodOf(courseName: string): Method | null {
  return METHODS.find(([re]) => re.test(courseName))?.[1] ?? null;
}

export type Step = {
  key: string;          // study_checks key (also for computed steps: a tick overrides)
  label: string;
  href?: string;
  external?: boolean;
  done: boolean;
  waiting?: boolean;    // the lesson is still being processed
  readLesson?: string;  // "read" steps: ticking marks the lesson read (lessons.read_at)
  note?: string;
};
export type Week = { n: number; steps: Step[]; done: boolean; cleared: boolean };

const LABEL: Record<StepKind, string> = {
  read: "📖 לקרוא את הפרק", brief: "📝 הסיכום המתומצת", video: "🎬 סרטון ההסבר", watch: "🎬 לצפות בהקלטה",
  quiz: "❓ חידון", exercises: "✍️ תרגילי השבוע לבד על דף", practical: "🛠️ תרגיל מעשי", words: "🔤 10 מילים באנגלית",
};
const NAME = { lecture: "הרצאה", practice: "תרגול" } as const;

type L = { id: string; kind: "lecture" | "practice"; number: number; title: string | null; status: string; read_at: string | null; source_url: string | null; created_at: string };

export async function studyWeeks(sb: SupabaseClient, courseId: string, courseName: string, userId: string) {
  const m = methodOf(courseName);
  if (!m) return null;
  const [{ data: lessons }, { data: checks }, ex] = await Promise.all([
    sb.from("lessons").select("id, kind, number, title, status, read_at, source_url, created_at").eq("course_id", courseId)
      .in("kind", ["lecture", "practice"]).not("number", "is", null).order("created_at"),
    sb.from("study_checks").select("key").eq("course_id", courseId),
    exercisesByWeek(sb, courseId, userId),
  ]);
  // the week's list as the exercises page shows it: worker/weekset.py's set when it exists, else the lesson exercises
  type WeekSet = { practice: string[]; exam: { id: string }[] };
  const sets: { weeks: Record<string, WeekSet> } | null = await sb.storage.from("study")
    .download(`${userId}/materials/${courseId}/week_sets.json`)
    .then(async ({ data }) => (data ? JSON.parse(await data.text()) : null)).catch(() => null);
  const weekList = (n: number) => {
    const set = sets?.weeks[String(n)];
    if (set) return [...set.practice, ...set.exam.map((e) => e.id)].map((i) => ex.byId.get(i)).filter((x) => !!x);
    return ex.forWeek(courseId, n).fromLessons;
  };
  const ls = ((lessons ?? []) as L[]).filter((l) => !(l.title ?? "").startsWith("📦"));
  const ticked = new Set((checks ?? []).map((c) => c.key as string));
  // quizzes: the understanding questions of each lesson and how many of them he answered
  const ids = ls.map((l) => l.id);
  const [{ data: qs }, { data: att }] = ids.length ? await Promise.all([
    sb.from("questions").select("id, lesson_id, question, options").in("lesson_id", ids),
    sb.from("attempts").select("question_id").eq("course_id", courseId),
  ]) : [{ data: [] }, { data: [] }];
  const answered = new Set((att ?? []).map((a) => a.question_id as string));
  const quizOf = new Map<string, { total: number; done: number }>();
  for (const l of ls) {
    const mine = understandingOnly(((qs ?? []) as { id: string; lesson_id: string; question: string; options: string[] }[])
      .filter((q) => q.lesson_id === l.id));
    quizOf.set(l.id, { total: mine.length, done: mine.filter((q) => answered.has(q.id)).length });
  }

  const last = Math.max(0, ...ls.map((l) => l.number));
  const weeks: Week[] = [];
  for (let n = 1; n <= last; n++) {
    const steps: Step[] = [];
    const cleared = ticked.has(`w${n}:all`);
    for (const kind of ["lecture", "practice"] as const) {
      const parts = ls.filter((l) => l.kind === kind && l.number === n);
      parts.forEach((l, i) => {
        const name = `${NAME[kind]} ${n}${parts.length > 1 ? ` (חלק ${i + 1})` : ""}`;
        const waiting = l.status !== "ready";
        for (const s of kind === "lecture" ? m.lecture : m.practice) {
          const key = `w${n}:${s}:${l.id}`;
          let done = cleared || ticked.has(key);
          let href = `/lessons/${l.id}`;
          let external = false;
          let note: string | undefined;
          if (s === "read") { done ||= !!l.read_at; href += `#chapter-${l.id}`; }
          if (s === "brief") href += `#brief-${l.id}`;
          if (s === "watch" && l.source_url) { href = l.source_url; external = true; }
          if (s === "quiz") {
            const q = quizOf.get(l.id)!;
            if (!q.total) continue; // practices / lessons without a quiz
            // the lesson page asks ~10 of them (old lessons collected many more from warm-ups and reviews)
            done ||= q.done >= Math.ceil(0.7 * Math.min(10, q.total));
            href += `#quiz-${l.id}`;
            note = `${Math.min(q.done, 10)}/${Math.min(q.total, 10)}`;
          }
          steps.push({ key, label: `${LABEL[s]} · ${name}`, href, external, done, waiting, note, readLesson: s === "read" ? l.id : undefined });
        }
      });
    }
    if (!steps.length) continue;
    for (const s of m.week) {
      const key = `w${n}:${s}`;
      let done = cleared || ticked.has(key);
      let href: string | undefined;
      let note: string | undefined;
      if (s === "exercises") {
        const list = weekList(n).filter((x) => !(x.title ?? "").startsWith("🛠️"));
        if (!list.length) continue;
        const solved = list.filter((x) => x.done_at).length;
        done ||= solved === list.length;
        href = `/courses/${courseId}/exercises?w=${n}`;
        note = `${solved}/${list.length}`;
      }
      if (s === "practical") {
        // the hands-on tasks (🛠️ in the title) of the week; none written yet -> no step
        const { fromLessons, fromFiles } = ex.forWeek(courseId, n);
        const list = [...fromLessons, ...fromFiles].filter((x) => (x.title ?? "").startsWith("🛠️"));
        if (!list.length) continue;
        done ||= list.every((x) => x.done_at);
        href = `/courses/${courseId}/exercises?w=${n}`;
      }
      if (s === "words") href = `/words?course=${courseId}`;
      steps.push({ key, label: `${LABEL[s]} · שבוע ${n}`, href, done, note });
    }
    weeks.push({ n, steps, cleared, done: steps.every((s) => s.done) });
  }
  return { method: m, weeks, current: weeks.at(-1)?.n ?? 0 };
}
