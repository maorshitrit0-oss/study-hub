"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { requireUser } from "@/lib/supabase/server";
import { dispatchExercises, dispatchNotify, dispatchSite, dispatchStudio } from "@/lib/github";
import { loadCancelled, saveCancelled } from "@/lib/cancelled";
import { startLesson } from "@/lib/queue";
import { isoFromNow, israelLocalToIso } from "@/lib/format";
import { extractSyllabus, looksLikeSyllabus } from "@/lib/syllabus";
import { DRIVE_PREFIX, cleanTitle, driveId, materialBlob } from "@/lib/files";
import { fillGlossary } from "@/lib/glossary";
import { closePrepTask } from "@/lib/prep";
import { importEntryFiles, processReport } from "@/lib/entryQuiz";
import { buildDoc, type DocKind } from "@/lib/courseDocs";
import { friendlyGeminiError } from "@/lib/gemini";

const str = (f: FormData, k: string) => {
  const v = String(f.get(k) ?? "").trim();
  return v || null;
};
const int = (f: FormData, k: string) => {
  const v = parseInt(String(f.get(k) ?? ""), 10);
  return Number.isFinite(v) ? v : null;
};

function courseFields(f: FormData) {
  const weights = String(f.get("grade_weights") ?? "")
    .split(/[,\n]/)
    .map((p) => p.match(/^\s*(.+?)\s*[:\-]?\s*(\d+)\s*%?\s*$/))
    .filter(Boolean)
    .map((m) => ({ name: m![1], weight: Number(m![2]) }));
  return {
    name: str(f, "name") ?? "קורס",
    code: str(f, "code"),
    kind: str(f, "kind") ?? "course",
    year: int(f, "year"),
    semester: str(f, "semester"),
    lecturer: str(f, "lecturer"),
    ta: str(f, "ta"),
    exam_type: str(f, "exam_type"),
    grade_weights: weights,
    notes: str(f, "notes"),
  };
}

// Security scan 09/12/2026: the actions below start GitHub workflows that run with the service key. Row-level security
// stops a foreign id in the app's own queries, but not the dispatch - so it starts only for the user's own row.
async function ownsCourse(sb: Awaited<ReturnType<typeof requireUser>>["sb"], id: string) {
  const { data } = await sb.from("courses").select("id").eq("id", id).maybeSingle();
  return !!data;
}

// ---------- courses ----------

export async function createCourse(f: FormData) {
  const { sb } = await requireUser();
  const fields = courseFields(f);
  const { data, error } = await sb.from("courses").insert(fields).select("id").single();
  if (error) throw new Error(error.message);
  redirect(fields.kind === "self" ? `/self/${data.id}` : `/courses/${data.id}`);
}

export async function updateCourse(id: string, f: FormData) {
  const { sb } = await requireUser();
  const { error } = await sb.from("courses").update(courseFields(f)).eq("id", id);
  if (error) throw new Error(error.message);
  revalidatePath(`/courses/${id}`);
}

export async function setArchived(id: string, archived: boolean) {
  const { sb } = await requireUser();
  await sb.from("courses").update({ archived }).eq("id", id);
  revalidatePath("/courses");
  revalidatePath(`/courses/${id}`);
}

export async function deleteCourse(id: string) {
  const { sb } = await requireUser();
  await sb.from("courses").delete().eq("id", id);
  redirect("/courses");
}

// ---------- lessons ----------

export type AddLessonState = { error?: string; ok?: boolean };

export async function addLesson(courseId: string, _: AddLessonState, f: FormData): Promise<AddLessonState> {
  const { sb } = await requireUser();
  const url = str(f, "url") ?? (str(f, "source_path") ? str(f, "watch_url") : null); // the link of an uploaded file = "המקור"
  const sourcePath = str(f, "source_path");
  const kind = str(f, "kind") ?? "lecture";
  if (!url && !sourcePath) return { error: "צריך קישור או קובץ" };
  if (url && kind !== "web" && !/zoom\.us\/|drive\.google\.com|docs\.google\.com|youtube\.com\/|youtu\.be\//.test(url)) {
    return { error: "צריך קישור להקלטת זום, ליוטיוב או לקובץ בגוגל דרייב" };
  }
  if (url && /drive\.google\.com\/drive\/folders/.test(url)) {
    return { error: "זה קישור לתיקייה - צריך קישור לקובץ עצמו (פותחים את הקובץ ← שיתוף ← העתקת קישור)" };
  }

  // His rule 27/11/2026: one recording = one lesson. The same link uploaded again is not a second lesson.
  if (url) {
    const { data: twin } = await sb.from("lessons").select("id, kind, number").eq("course_id", courseId).eq("source_url", url).limit(1);
    if (twin && twin.length) return { error: "ההקלטה הזו כבר הועלתה לקורס (אותו קישור) – אין צורך להעלות שוב" };
  }

  const { data, error } = await sb
    .from("lessons")
    .insert({ course_id: courseId, kind, number: int(f, "number"), title: str(f, "title"), source_url: url, source_path: sourcePath })
    .select("id")
    .single();
  if (error) return { error: error.message };

  const author = f.get("author") === "claude" ? "none" : "gemini";
  const dispatchError = await startLesson(sb, data.id, author);
  if (dispatchError) {
    await sb.from("lessons").update({ status: "error", error: dispatchError }).eq("id", data.id);
  }
  revalidatePath(`/courses/${courseId}`);
  return { ok: true };
}

/**
 * Lab 2 (his request 10/11/2026): what the lecturer said, typed instead of recorded. It becomes a "🎙️" item like a
 * recording: the text is its transcript, so processing only writes the exam remarks from it (no download).
 */
export async function addLecturerText(courseId: string, text: string): Promise<string> {
  const { sb } = await requireUser();
  const body = text.trim();
  if (body.length < 20) return "צריך לכתוב קצת יותר (לפחות משפט)";
  const day = new Date().toLocaleDateString("he-IL", { timeZone: "Asia/Jerusalem" });
  const { data, error } = await sb.from("lessons").insert({
    course_id: courseId, kind: "other", title: `🎙️ המרצה על המבחן (${day}) – בכתב`, transcript: body,
  }).select("id").single();
  if (error) return error.message;
  const err = await startLesson(sb, data.id, "gemini");
  if (err) await sb.from("lessons").update({ status: "error", error: err }).eq("id", data.id);
  revalidatePath(`/courses/${courseId}`);
  return err ? `נשמר, אבל העיבוד לא התחיל: ${err}` : "✓ נשמר – הדגשים ייכנסו למבחן המעשי";
}

/** The full reading chapter of one lesson, on request (lessons get a summary + exercises by default). */
export async function requestFullChapter(id: string) {
  const { sb } = await requireUser();
  const { data } = await sb.from("lessons").update({ status: "processing", progress: "כותב פרק מלא...", error: null }).eq("id", id).select("id");
  if (!data?.length) return;
  await startLesson(sb, id, "gemini", "full");
  revalidatePath(`/lessons/${id}`);
}

/** Builds (or rebuilds) a course document: formula sheet / practical-exam preparation. */
export async function rebuildDoc(courseId: string, kind: DocKind): Promise<string> {
  const { sb } = await requireUser();
  // The formula sheet is updated by worker/docs.py (exercises.yml): only additions to a sheet Claude wrote, and the PDF
  // to print made again every time (08/11/2026) - the app itself cannot make the PDF.
  if (kind === "formulas") {
    if (!(await ownsCourse(sb, courseId))) return "הקורס לא נמצא";
    const err = await dispatchExercises(courseId);
    return err ?? "✓ מתעדכן ברקע (הדף וה-PDF) - בעוד כמה דקות לרענן";
  }
  try {
    await buildDoc(sb, courseId, kind);
    revalidatePath(`/courses/${courseId}/doc/${kind}`);
    return "✓ עודכן";
  } catch (e) {
    return (e as Error).message;
  }
}

/** The lab's practical-exam bank, rebuilt now (worker/practical.py through exercises.yml - minutes). */
export async function rebuildPractical(courseId: string): Promise<string> {
  const { sb } = await requireUser();
  if (!(await ownsCourse(sb, courseId))) return "הקורס לא נמצא";
  const err = await dispatchExercises(courseId);
  return err ?? "✓ נבנה מחדש - בעוד כמה דקות לרענן את הדף";
}

/** Marks an exercise solved (or not). */
export async function toggleExercise(id: string, done: boolean) {
  const { sb } = await requireUser();
  await sb.from("exercises").update({ done_at: done ? new Date().toISOString() : null }).eq("id", id);
}

/** His status for a question type of the study track: not started / with the card / alone (06/12/2026). */
export async function setTypeStatus(id: string, status: "new" | "card" | "solo") {
  const { sb } = await requireUser();
  await sb.from("study_types").update({ status }).eq("id", id);
}

export async function retryLesson(id: string) {
  const { sb } = await requireUser();
  // Row-level security limits the update to the user's own lessons; dispatch only if it matched.
  const { data } = await sb.from("lessons").update({ status: "queued", error: null, progress: null }).eq("id", id).select("id");
  if (!data?.length) return;
  const err = await startLesson(sb, id);
  if (err) await sb.from("lessons").update({ status: "error", error: err }).eq("id", id);
  revalidatePath(`/lessons/${id}`);
}

/**
 * A recording the server cannot download (Zoom behind a bot check, 16/11/2026): he pastes the transcript Zoom shows next
 * to the video, and the chapter is written from it (hub reuses an existing transcript instead of downloading).
 */
export async function pasteTranscript(id: string, f: FormData) {
  const { sb } = await requireUser();
  const text = str(f, "transcript");
  if (!text || text.length < 200) return;
  const { data } = await sb.from("lessons")
    .update({ transcript: `<!-- pasted transcript -->\n${text}`, status: "queued", error: null, progress: "תמלול שהודבק - בתור" })
    .eq("id", id).select("id");
  if (!data?.length) return;
  const err = await startLesson(sb, id);
  if (err) await sb.from("lessons").update({ status: "error", error: err }).eq("id", id);
  revalidatePath(`/lessons/${id}`);
}

/** The Zoom bookmarklet's transcript (lib/zoomBookmarklet.ts): the lesson whose link is this recording gets it. */
export async function pasteZoomTranscript(src: string, text: string): Promise<{ lessonId?: string; error?: string }> {
  const { sb } = await requireUser();
  const key = (src.split("?")[0].match(/\/rec\/(?:play|share)\/([^/?#]+)/) ?? [])[1];
  if (!key || text.length < 500) return { error: "לא זוהה קישור הקלטה של זום, או שהתמלול קצר מדי." };
  const { data } = await sb.from("lessons").select("id, status, created_at").like("source_url", `%${key}%`).order("created_at", { ascending: false });
  const l = (data ?? []).find((x) => x.status !== "ready") ?? (data ?? [])[0];
  if (!l) return { error: "לא מצאתי שיעור עם הקישור הזה. קודם להוסיף את ההקלטה לקורס (כרגיל), ואחר כך ללחוץ שוב על הסימנייה." };
  if (l.status === "ready") return { lessonId: l.id };
  await sb.from("lessons").update({ transcript: `<!-- zoom transcript -->\n${text}`, status: "queued", error: null, progress: "תמלול מזום - בתור" }).eq("id", l.id);
  const err = await startLesson(sb, l.id);
  if (err) await sb.from("lessons").update({ status: "error", error: err }).eq("id", l.id);
  revalidatePath(`/lessons/${l.id}`);
  return { lessonId: l.id };
}

export async function deleteLesson(id: string, courseId: string) {
  const { sb, userId } = await requireUser();
  const { data: files } = await sb.storage.from("study").list(`${userId}/lessons/${id}`, { limit: 1000 });
  if (files?.length) await sb.storage.from("study").remove(files.map((x) => `${userId}/lessons/${id}/${x.name}`));
  await sb.from("lessons").delete().eq("id", id);
  redirect(`/courses/${courseId}`);
}

export async function updateLesson(id: string, f: FormData) {
  const { sb } = await requireUser();
  const kind = str(f, "kind");
  const url = str(f, "url") ?? (str(f, "source_path") ? str(f, "watch_url") : null);
  const { data: before } = await sb.from("lessons").select("source_url, status").eq("id", id).single();
  if (!before) return;  // not his lesson
  // A new recording link (e.g. the class Zoom instead of a YouTube link YouTube would not serve): process it again.
  // Only for a lesson that never finished: a ready chapter (and its transcript) is never thrown away.
  const relink = !!url && url !== before?.source_url && before?.status !== "ready"
    && /zoom\.us\/|drive\.google\.com|docs\.google\.com|youtube\.com\/|youtu\.be\//.test(url);
  // ...or a recording he uploaded from the device (20/11/2026; the path is his own folder - storage rules check it)
  const sourcePath = str(f, "source_path");
  const reupload = !!sourcePath && before?.status !== "ready";
  const { data } = await sb.from("lessons")
    .update({
      number: int(f, "number"), title: str(f, "title"), ...(kind ? { kind } : {}),
      ...(relink ? { source_url: url, status: "queued", error: null, transcript: null, progress: "קישור חדש - בתור" } : {}),
      // the uploaded file is what gets processed; the link (if he gave one) stays as "המקור" to watch the lecture
      ...(reupload ? { source_path: sourcePath, source_url: url ?? before?.source_url ?? null, status: "queued", error: null, transcript: null, progress: "הקלטה הועלתה - בתור" } : {}),
      // a ready lesson: a new link only becomes "המקור" (to watch it) - nothing is processed again (20/11/2026)
      ...(!relink && !reupload && url && url !== before?.source_url && before?.status === "ready" ? { source_url: url } : {}),
    })
    .eq("id", id).select("course_id").single();
  if (relink || reupload) await startLesson(sb, id);
  revalidatePath(`/lessons/${id}`);
  if (data) revalidatePath(`/courses/${data.course_id}`);
}

export async function markRead(id: string, read = true) {
  const { sb } = await requireUser();
  await sb.from("lessons").update({ read_at: read ? new Date().toISOString() : null }).eq("id", id);
  await closePrepTask(sb, id, read);
  // A VLSI session lesson: "סיימתי" also marks the session done (his request, 06/11/2026 - by what he did, not the clock).
  const { data: l } = await sb.from("lessons").select("number, transcript").eq("id", id).maybeSingle();
  if (l?.number && (l.transcript ?? "").startsWith("<!-- vlsi-session -->")) {
    const { VLSI_PROGRAM, sessionKey } = await import("@/lib/vlsiProgram");
    const s = VLSI_PROGRAM[l.number - 1];
    if (s) await sb.from("deadlines").update({ done: read }).eq("external_uid", `vlsi:${sessionKey(s)}`);
    revalidatePath("/self");
  }
  revalidatePath(`/lessons/${id}`);
  revalidatePath("/deadlines");
  revalidatePath("/");
}

/** "Done -> next lesson" in one tap (his request 16/11/2026): marks this lesson read and opens the next one. */
export async function markReadAndGo(id: string, href: string) {
  await markRead(id, true);
  redirect(href.startsWith("/") ? href : `/lessons/${href}`);
}

// ---------- quiz ----------

/** Records an answer and returns the correct option (checked on the server). */
export async function answerQuestion(questionId: string, chosen: number) {
  const { sb } = await requireUser();
  const { data: q } = await sb.from("questions").select("course_id, correct").eq("id", questionId).single();
  if (!q) throw new Error("question not found");
  await sb.from("attempts").insert({
    question_id: questionId,
    course_id: q.course_id,
    chosen,
    is_correct: chosen === q.correct,
  });
  return q.correct as number;
}

// ---------- lab entry quizzes ----------

/** What classmates said they were asked -> questions for the experiment's entry-quiz practice (one Gemini call). */
export async function addEntryReport(courseId: string, experiment: number, text: string, imagePaths: string[]): Promise<string> {
  const { sb } = await requireUser();
  if (!(experiment > 0)) return "צריך לבחור מספר ניסוי";
  if (!text.trim() && !imagePaths.length) return "צריך לכתוב את השאלות או לצרף צילום";
  const { data, error } = await sb.from("entry_reports")
    .insert({ course_id: courseId, experiment, text: text.trim() || null, image_paths: imagePaths }).select("id").single();
  if (error) return error.message.includes("entry_reports") ? "צריך קודם להריץ את supabase/entry_quiz.sql" : error.message;
  try {
    const msg = await processReport(sb, data.id);
    revalidatePath(`/courses/${courseId}/entry`);
    return msg;
  } catch (e) {
    return `הדיווח נשמר, אבל יצירת השאלות נכשלה: ${(e as Error).message}. אפשר ללחוץ "לנסות שוב" ברשימת הדיווחים.`;
  }
}

export async function retryEntryReport(id: string, courseId: string): Promise<string> {
  const { sb } = await requireUser();
  try {
    const msg = await processReport(sb, id);
    revalidatePath(`/courses/${courseId}/entry`);
    return msg;
  } catch (e) {
    return (e as Error).message;
  }
}

export async function readEntryFiles(courseId: string): Promise<string> {
  const { sb } = await requireUser();
  try {
    const msg = await importEntryFiles(sb, courseId);
    revalidatePath(`/courses/${courseId}/entry`);
    return msg;
  } catch (e) {
    return (e as Error).message;
  }
}

// ---------- materials ----------

/** Imports the lecturer's course site: its files, and a chapter + quiz per week (runs on GitHub, ~10-30 minutes). */
export async function importSite(courseId: string, url: string): Promise<string> {
  const { sb } = await requireUser();
  const link = url.trim();
  if (!/^https:\/\/[\w.-]*notion\.(site|so|com)\/\S*[0-9a-f]{32}/i.test(link.replace(/-/g, ""))) {
    return "כרגע אפשר לייבא רק אתר Notion ציבורי (כתובת שמסתיימת במזהה ארוך של הדף)";
  }
  const { data } = await sb.from("courses").select("id").eq("id", courseId).single();
  if (!data) return "הקורס לא נמצא";
  const err = await dispatchSite(courseId, link);
  return err ?? "✓ הייבוא התחיל. בעוד כ-10 דקות הקבצים יופיעו כאן, והפרקים ייכתבו אחד אחרי השני (מה שלא ייכנס היום ימשיך מחר בבוקר).";
}

export async function addMaterial(courseId: string, m: { title: string; kind: string; path: string; mime: string; size: number }) {
  const { sb } = await requireUser();
  const title = cleanTitle(m.title);
  // A file named like a syllabus is treated as one even if another type was picked.
  const kind = (m.kind === "other" || m.kind === "slides") && looksLikeSyllabus(title) ? "syllabus" : m.kind;
  const { data } = await sb.from("materials").insert({
    course_id: courseId, title, kind, storage_path: m.path, mime: m.mime, size_bytes: m.size,
  }).select("id").single();
  revalidatePath(`/courses/${courseId}`);
  if (!data) return null;  // not his course (row-level security refused the insert): start nothing
  // Homework, exams and exercise sheets: their exercises are read right away (worker/exercises.py), no button needed.
  dispatchExercises(courseId).catch(() => null);
  return kind === "syllabus" && data ? readSyllabus(data.id) : null;
}

/** Big files: a shared Google Drive link instead of an upload (Supabase free allows 50 MB per file). */
export async function addDriveMaterial(courseId: string, url: string, kind: string, title: string) {
  const id = driveId(url);
  if (!id) return "זה לא קישור לקובץ בדרייב. בדרייב: שיתוף ← 'כל מי שיש לו את הקישור' ← העתקת קישור";
  const name = title.trim() || "קובץ מהדרייב";
  const mime = /\.docx$/i.test(name) ? "application/vnd.openxmlformats-officedocument.wordprocessingml.document" : "application/pdf";
  return (await addMaterial(courseId, { title: name, kind, path: `${DRIVE_PREFIX}${id}`, mime, size: 0 })) ?? "✓ נוסף";
}

export async function setMaterialKind(id: string, kind: string) {
  const { sb } = await requireUser();
  const { data } = await sb.from("materials").update({ kind }).eq("id", id).select("course_id").single();
  if (data) revalidatePath(`/courses/${data.course_id}`);
  return kind === "syllabus" ? readSyllabus(id) : null;
}

/** (Re)reads a syllabus file into the course info. Returns a status line for the user. */
export async function readSyllabus(materialId: string): Promise<string> {
  const { sb } = await requireUser();
  const { data: m } = await sb.from("materials").select("*").eq("id", materialId).single();
  if (!m) return "הקובץ לא נמצא";
  if (m.kind !== "syllabus") await sb.from("materials").update({ kind: "syllabus" }).eq("id", materialId);
  try {
    const file = await materialBlob(sb, m);
    return await extractSyllabus(sb, m.course_id, file, m.mime ?? file.type, m.title);
  } catch (e) {
    return `קריאת הסילבוס נכשלה: ${(e as Error).message}`;
  } finally {
    revalidatePath(`/courses/${m.course_id}`);
  }
}

// ---------- studio ----------

export type StudioState = { error?: string; ok?: boolean };

/** Starts a podcast / video / everyday examples for one or more lessons; the worker notifies when ready. */
export async function createMedia(courseId: string, kind: string, lessonIds: string[], title?: string): Promise<StudioState> {
  const { sb } = await requireUser();
  if (!["podcast", "video", "examples"].includes(kind) || !lessonIds.length) return { error: "לא נבחרו שיעורים" };
  if (!(await ownsCourse(sb, courseId))) return { error: "הקורס לא נמצא" };
  const { data, error } = await sb.from("lesson_media")
    .insert({ course_id: courseId, kind, lesson_ids: lessonIds.slice(0, 30), title: title ?? null }).select("id").single();
  if (error || !data) return { error: /lesson_media/.test(error?.message ?? "") ? "צריך להריץ את קוד ה-SQL של הסטודיו ב-Supabase" : (error?.message ?? "שגיאה") };
  const err = await dispatchStudio(data.id);
  if (err) {
    await sb.from("lesson_media").update({ status: "error", error: err }).eq("id", data.id);
    return { error: err };
  }
  revalidatePath(`/courses/${courseId}`);
  for (const id of lessonIds) revalidatePath(`/lessons/${id}`);
  return { ok: true };
}

export async function deleteMedia(id: string) {
  const { sb } = await requireUser();
  const { data } = await sb.from("lesson_media").select("storage_path, course_id, lesson_ids").eq("id", id).single();
  if (data?.storage_path) await sb.storage.from("study").remove([data.storage_path]);
  await sb.from("lesson_media").delete().eq("id", id);
  if (data) revalidatePath(`/courses/${data.course_id}`);
  for (const l of data?.lesson_ids ?? []) revalidatePath(`/lessons/${l}`);
}

// ---------- chats ----------

/** A VLSI program session: a new tutor chat named after it, opened with the session's plan. */
export async function startSession(courseId: string, key: string, title: string) {
  const { sb } = await requireUser();
  const { data } = await sb.from("chat_threads").insert({ course_id: courseId, title }).select("id").single();
  redirect(data ? `/self/${courseId}/chat?t=${data.id}&s=${encodeURIComponent(key)}` : `/self/${courseId}/chat`);
}

/** Writes (once) and opens the lesson of a VLSI program session. */
export async function openSessionLesson(courseId: string, idx: number) {
  const { sb } = await requireUser();
  const { ensureSessionLesson } = await import("@/lib/selfPlan");
  const lesson = await ensureSessionLesson(sb, courseId, idx);
  redirect(lesson ? `/lessons/${lesson.id}` : "/self");
}

export async function setSessionDone(key: string, done: boolean) {
  const { sb } = await requireUser();
  await sb.from("deadlines").update({ done }).eq("external_uid", `vlsi:${key}`);
  revalidatePath("/self");
  revalidatePath("/");
}

export async function createThread(courseId: string, base: string) {
  const { sb } = await requireUser();
  const { data } = await sb.from("chat_threads").insert({ course_id: courseId, title: "צ'אט חדש" }).select("id").single();
  redirect(data ? `${base}?t=${data.id}` : base);
}

// ---------- grades ----------

export async function setGradeRow(id: string, fields: { credits?: number; grade?: string | null }) {
  const { sb } = await requireUser();
  await sb.from("grades").update(fields).eq("id", id);
  revalidatePath("/grades");
}

/** Only rows without a grade (planned / current courses) can be removed; real grades stay. */
export async function deleteGradeRow(id: string) {
  const { sb } = await requireUser();
  await sb.from("grades").delete().eq("id", id).is("grade", null);
  revalidatePath("/grades");
}

// ---------- self-study roadmap ----------

export async function setSkillLevel(id: string, level: number) {
  const { sb } = await requireUser();
  const { data } = await sb.from("skills").update({ level: Math.max(0, Math.min(4, level)), updated_at: new Date().toISOString() })
    .eq("id", id).select("course_id").single();
  if (data) revalidatePath(`/self/${data.course_id}`);
}

export async function addSkill(courseId: string, f: FormData) {
  const { sb } = await requireUser();
  const kind = str(f, "kind") === "project" ? "project" : "topic";
  const { data: last } = await sb.from("skills").select("ord").eq("course_id", courseId).eq("kind", kind)
    .order("ord", { ascending: false }).limit(1).maybeSingle();
  await sb.from("skills").insert({ course_id: courseId, kind, title: str(f, "title") ?? "נושא", ord: (last?.ord ?? 0) + 1 });
  revalidatePath(`/self/${courseId}`);
}

// ---------- English words ----------

export async function buildGlossary(courseId: string): Promise<string> {
  const { sb } = await requireUser();
  try {
    const n = await fillGlossary(sb, courseId);
    return n ? `✓ נוספו ${n} מילים` : "לכל הפרקים בקורס כבר יש מילים";
  } catch (e) {
    return `⚠️ ${friendlyGeminiError(e)}`;
  } finally {
    revalidatePath("/words");
  }
}

export async function deleteTerm(id: string) {
  const { sb } = await requireUser();
  await sb.from("glossary").delete().eq("id", id);
  revalidatePath("/words");
}

export async function deleteMaterial(id: string, courseId: string) {
  const { sb } = await requireUser();
  const { data } = await sb.from("materials").select("storage_path").eq("id", id).single();
  if (data && !data.storage_path.startsWith(DRIVE_PREFIX)) await sb.storage.from("study").remove([data.storage_path]);
  await sb.from("materials").delete().eq("id", id);
  revalidatePath(`/courses/${courseId}`);
}

// ---------- deadlines ----------

const UNKNOWN_DUE_DAYS = 120;

function deadlineFields(f: FormData) {
  const checkDue = f.get("check_due") === "on";
  const due = str(f, "due_at");
  return {
    title: str(f, "title") ?? "משימה",
    kind: str(f, "kind") ?? "assignment",
    course_id: str(f, "course_id"),
    // No date yet: park it far ahead so it never looks urgent; the app and the push remind to check instead.
    due_at: due && !checkDue ? israelLocalToIso(due) : isoFromNow(UNKNOWN_DUE_DAYS),
    check_due: checkDue || !due,
    notes: str(f, "notes"),
  };
}

/** Writes a deadline; before the check_due column exists, falls back to a plain dated one. */
async function saveDeadline(sb: Awaited<ReturnType<typeof requireUser>>["sb"], fields: ReturnType<typeof deadlineFields>, id?: string) {
  const run = (row: Partial<typeof fields>) => (id ? sb.from("deadlines").update(row).eq("id", id) : sb.from("deadlines").insert(row));
  const { error } = await run(fields);
  if (error && /check_due/.test(error.message)) {
    const { check_due: _, ...rest } = fields;
    void _;
    await run(rest);
  }
}

export async function addDeadline(f: FormData) {
  const { sb } = await requireUser();
  await saveDeadline(sb, deadlineFields(f));
  revalidatePath("/deadlines");
  revalidatePath("/exams");
  revalidatePath("/");
}

export async function updateDeadline(id: string, f: FormData) {
  const { sb } = await requireUser();
  const fields = deadlineFields(f);
  await saveDeadline(sb, fields, id);
  revalidatePath("/");
  redirect(fields.kind === "exam" ? "/exams" : "/deadlines");
}

export async function toggleDeadline(id: string, done: boolean) {
  const { sb } = await requireUser();
  await sb.from("deadlines").update({ done }).eq("id", id);
  revalidatePath("/deadlines");
  revalidatePath("/");
}

export async function deleteDeadline(id: string) {
  const { sb } = await requireUser();
  const { data } = await sb.from("deadlines").delete().eq("id", id).select("kind").maybeSingle();
  revalidatePath("/");
  redirect(data?.kind === "exam" ? "/exams" : "/deadlines");
}

// ---------- settings ----------
// 23/11/2026: the Moodle calendar sync was removed at his request (it caused him problems).

export async function setReservist(on: boolean) {
  const { sb, userId } = await requireUser();
  await sb.from("settings").upsert({ user_id: userId, is_reservist: on, updated_at: new Date().toISOString() });
  revalidatePath("/settings");
  revalidatePath("/courses", "layout");
}

// ---------- push notifications ----------

export async function pushPublicKey(): Promise<string | null> {
  const { sb } = await requireUser();
  const { data } = await sb.rpc("push_public_key");
  if (data) return data as string;
  // First use: ask the notification worker to create the signing keys (takes ~1 minute).
  await dispatchNotify("setup");
  return null;
}

export async function savePushSubscription(sub: { endpoint: string; keys: { p256dh: string; auth: string } }) {
  const { sb, userId } = await requireUser();
  await sb.from("push_subscriptions").delete().eq("endpoint", sub.endpoint);
  const { error } = await sb.from("push_subscriptions").insert({
    user_id: userId, endpoint: sub.endpoint, p256dh: sub.keys.p256dh, auth: sub.keys.auth,
  });
  if (error) throw new Error(error.message);
}

export async function removePushSubscription(endpoint: string) {
  const { sb } = await requireUser();
  await sb.from("push_subscriptions").delete().eq("endpoint", endpoint);
}

export async function sendTestPush() {
  const { userId } = await requireUser();
  return dispatchNotify("test", userId);
}

// ---------- timetable ----------

function slotFields(f: FormData) {
  return {
    title: str(f, "title") ?? "שיעור",
    kind: str(f, "kind") ?? "lecture",
    course_id: str(f, "course_id"),
    weekday: int(f, "weekday") ?? 0,
    start_time: str(f, "start_time") ?? "09:00",
    end_time: str(f, "end_time") ?? "10:00",
    room: str(f, "room"),
    instructor: str(f, "instructor"),
  };
}

export async function addSlot(f: FormData) {
  const { sb } = await requireUser();
  await sb.from("schedule_slots").insert(slotFields(f));
  revalidatePath("/schedule");
  revalidatePath("/");
}

export async function updateSlot(id: string, f: FormData) {
  const { sb } = await requireUser();
  await sb.from("schedule_slots").update(slotFields(f)).eq("id", id);
  revalidatePath("/");
  redirect("/schedule");
}

export async function deleteSlot(id: string) {
  const { sb } = await requireUser();
  await sb.from("schedule_slots").delete().eq("id", id);
  revalidatePath("/");
  redirect("/schedule");
}

// ---------- recording reminders ----------

export async function markRecording(slotId: string, classDate: string, status: "uploaded" | "none") {
  const { sb } = await requireUser();
  await sb.from("recording_marks").upsert({ slot_id: slotId, class_date: classDate, status }, { onConflict: "slot_id,class_date" });
  revalidatePath("/");
}

/** A class meeting cancelled (make-up later) - or not cancelled after all. */
export async function setCancelled(slotId: string, date: string, cancelled: boolean) {
  const { sb, userId } = await requireUser();
  const keys = await loadCancelled(sb, userId);
  const k = `${slotId}|${date}`;
  if (cancelled) keys.add(k); else keys.delete(k);
  await saveCancelled(sb, userId, keys);
  revalidatePath("/");
  revalidatePath("/schedule");
}

// ---------- course info (facts) ----------

export async function addFact(courseId: string, f: FormData) {
  const { sb } = await requireUser();
  const text = str(f, "text");
  if (!text) return;
  const row = { course_id: courseId, category: str(f, "category") ?? "other", text };
  const { error } = await sb.from("course_facts").insert({ ...row, source: "manual" });
  if (error) await sb.from("course_facts").insert(row); // database without the source column yet
  revalidatePath(`/courses/${courseId}`);
}

export async function deleteFact(id: string, courseId: string) {
  const { sb } = await requireUser();
  await sb.from("course_facts").delete().eq("id", id);
  revalidatePath(`/courses/${courseId}`);
}

/** A merged line of course info (lib/facts.ts) is removed with all the rows it stands for - only when he presses ✕. */
export async function deleteFacts(ids: string[], courseId: string) {
  const { sb } = await requireUser();
  if (ids.length) await sb.from("course_facts").delete().in("id", ids);
  revalidatePath(`/courses/${courseId}`);
}

/** A step of his week on the course page (lib/studyTrack): "read" marks the lesson read, the rest are ticks. */
export async function studyTick(courseId: string, key: string, done: boolean, readLesson?: string) {
  const { sb } = await requireUser();
  if (readLesson) await markRead(readLesson, done);
  else if (done) await sb.from("study_checks").upsert({ course_id: courseId, key }, { onConflict: "user_id,course_id,key" });
  else await sb.from("study_checks").delete().eq("course_id", courseId).eq("key", key);
  revalidatePath(`/courses/${courseId}`);
}
