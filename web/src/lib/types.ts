export type Course = {
  id: string;
  name: string;
  code: string | null;
  kind: "course" | "lab" | "project" | "self";
  year: number | null;
  semester: string | null;
  lecturer: string | null;
  ta: string | null;
  exam_type: "mcq" | "open" | "mixed" | "none" | null;
  grade_weights: { name: string; weight: number }[];
  notes: string | null;
  archived: boolean;
  syllabus_topics?: string[];
};

export type Lesson = {
  id: string;
  course_id: string;
  kind: "lecture" | "practice" | "lab" | "web" | "other";
  number: number | null;
  title: string | null;
  source_url: string | null;
  status: "queued" | "processing" | "transcribed" | "ready" | "error";
  progress: string | null;
  error: string | null;
  chapter_md: string | null;
  summary_md?: string | null;
  topics: string[];
  slide_count: number;
  author: string | null;
  read_at: string | null;
  created_at: string;
};

export type Question = {
  id: string;
  lesson_id: string | null;
  topic: string | null;
  question: string;
  options: string[];
  correct: number;
  explanation: string | null;
  difficulty: number;
};

export type Deadline = {
  id: string;
  course_id: string | null;
  title: string;
  kind: "assignment" | "exam" | "quiz" | "lab_report" | "other";
  due_at: string;            // when check_due: a placeholder until the real date is known
  done: boolean;
  notes: string | null;
  check_due?: boolean;       // no submission date published yet - remind to check
};

export const KIND_LABEL: Record<Course["kind"], string> = {
  course: "קורס", lab: "מעבדה", project: "פרויקט", self: "לימוד עצמי",
};
export const LESSON_LABEL: Record<Lesson["kind"], string> = {
  lecture: "הרצאה", practice: "תרגול", lab: "ניסוי", web: "מאמר מהאינטרנט", other: "חומר",
};
export const EXAM_LABEL: Record<string, string> = {
  mcq: "אמריקאי", open: "פתוח", mixed: "משולב", none: "ללא מבחן",
};
export const DEADLINE_LABEL: Record<Deadline["kind"], string> = {
  assignment: "מטלה", exam: "מבחן", quiz: "בוחן", lab_report: "דוח מעבדה", other: "אחר",
};

/** A study session written by Claude (random signals retake, 09/11/2026): its title "מפגש N · date · topic" is its name. */
export const isSession = (l: Pick<Lesson, "title">) => (l.title ?? "").startsWith("מפגש ");
/** A completion: material missing from a lesson he already read, as its own short lesson (22/11/2026). */
export const isCompletion = (l: Pick<Lesson, "kind" | "title">) => l.kind === "other" && (l.title ?? "").startsWith("🔁");

export function lessonName(l: Pick<Lesson, "kind" | "number" | "title">) {
  if (isSession(l) || isCompletion(l)) return l.title!;
  const base = `${LESSON_LABEL[l.kind]}${l.number ? ` ${l.number}` : ""}`;
  return l.title && l.kind === "web" ? l.title : base;
}

export type Slot = {
  id: string;
  course_id: string | null;
  title: string;
  kind: "lecture" | "practice" | "lab" | "other";
  weekday: number;
  start_time: string;
  end_time: string;
  room: string | null;
  instructor: string | null;
};

export const DAYS = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"];
export const SLOT_LABEL: Record<Slot["kind"], string> = { lecture: "הרצאה", practice: "תרגול", lab: "מעבדה", other: "אחר" };
export const hhmm = (t: string) => t.slice(0, 5);
