# Study Hub

Personal study system for an electrical-engineering student who learns by reading, not by watching recordings.
The user writes in Hebrew; answer in Hebrew.

**Start every session by reading `docs/HANDOFF.md`** (who the user is, accounts, his semester, open items),
and update it in the same commit whenever something is decided or built.

- `web/` – Next.js 16 app (Vercel): courses, reading chapters, multiple-choice quizzes, per-topic progress, deadlines, course chat (Gemini). Read `web/AGENTS.md` before changing it.
- `worker/` – Python: download a Zoom recording, snapshot the board, transcribe Hebrew audio (ivrit-ai Whisper), write the chapter + quiz.
- `supabase/schema.sql` – database, row-level security, storage bucket `study` (files under `<user_id>/...`).
- `.github/workflows/process.yml` – runs `worker/hub.py process` on GitHub Actions when the app dispatches it.

## Writing a chapter with Claude (instead of Gemini)

The user may ask from the phone: "כתוב את הפרק של <lesson_id>" or "תכתוב את הפרקים שמחכים".
This needs `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` in the environment (cloud environment secrets).

1. `cd worker && pip install -q -r requirements.txt`
2. `python hub.py queued` – lessons with status `transcribed` are waiting for a chapter. If a lesson is still `queued`
   (no transcript yet), run `python hub.py process <id> --no-author` first (≈ 0.4× the recording length).
3. `python hub.py fetch <id> /tmp/lesson` – writes `transcript.txt`, `meta.json` (course, lesson, earlier topics) and `slides/slide_NNN.webp`.
4. Read the whole transcript and look at the slides (they hold the formulas, code and handwritten board).
5. Write `/tmp/lesson/chapter.json` that follows `author.CHAPTER_SCHEMA` and every rule in `author.SYSTEM`
   (the kind-specific task is in `author.KIND_TASK`). Images go in the markdown as `![תיאור](slide:N)`.
6. Fact-check your own draft exactly as `author.VERIFY_SYSTEM` describes: check every definition, formula
   and number against the transcript, the slides and engineering knowledge; re-solve every quiz question from
   scratch; fix or remove anything doubtful. Record what you changed and what remains uncertain in a
   `verification` object (`fixes`, `uncertain`) in the same JSON. The student is examined on this material.
7. `python hub.py publish <id> /tmp/lesson/chapter.json` (a "✅ בדיקת עובדות" section is appended from `verification`)
8. Tell the user it is ready, with a short summary of the lesson's main points.

Do not invent content that is not in the lecture; flag lecturer mistakes with `> ⚠️`.

**His rule (23/11/2026), for every course and every lecture, practice and exercise: no detail may be missing.**
Every definition, number, unit, assumption, solution step, exercise (also ones given as homework / "try alone", with
full data) and every decision or announcement of the lecturer goes into the chapter; what cannot be heard is written
as unclear, never skipped. The pipeline enforces it: full chapters for all courses (author.summary_mode is off), a thin
chapter is rewritten part by part, and every chapter is compared with each part of its recording (coverage.audit)
before it is marked ready.

## His default for EVERY lecture and practice of EVERY course (10/12/2026) – "watch the lecture for me"

He does not watch the recordings (except the ones he named); the chapter replaces his own notebook summary.
He does NOT want Claude/GPT tokens spent on this (10/12/2026): Gemini (free keys) writes, code checks. So:
- Every lecture / practice goes through `worker/segwrite.py` (hub.cmd_process; hub.CLAUDE_WRITES = False): the
  transcript is split into fixed segments (≤12 frames / ≤14k chars), Gemini writes each with its frames, and code
  checks each one (every frame referenced or explained in `skipped`, refs ascending, length ≥ 45% of what was said,
  ≥ 70% of the numbers said, not cut) – up to 3 tries with the failures fed back; a segment that still fails gets a
  ⚠️ note in place and at the top. Then one call for title / topics / glossary / quiz (lecture 10–12, practice none).
- Gemini never edits these chapters afterwards (coverage CLAUDE_ONLY_STEPS, queue_runner.GEMINI_EDITS_CHAPTERS =
  False, and segwrite lessons are marked audited/v2 so the coverage queue skips them).
- Frames: NO count cap (media.detect_slides). A board that was only written on further is folded into its later state;
  a new slide, an erased board or a pan stays its own frame.
- Existing lessons: `process.yml author=rewrite` (hub.cmd_rewrite) – downloads the recording again for every frame
  (falls back to the stored transcript), backs up the old chapter (chapter_before_segwrite.md), keeps exercises and an
  answered quiz, queues a new video for a lecture.
- Claude writes a chapter by hand only when he asks for it (then the steps above this section apply + `hub.gate()`).

## Checks

- Web: `cd web && npx eslint src && npx next build` (needs `NEXT_PUBLIC_SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_ANON_KEY` set to any value to build).
- Worker: `python -c "import hub"` from `worker/`.

## His rules for every lecture and practice (27/11/2026) – apply to everything built from now on

- Study order is lecture → practice → exercises, nothing else. No separate "extra material" and no "last year": what a
  lecture lacks from course material goes INTO it (coverage.merge_extra). No more completions (🔁) – chapters are
  written full from the start.
- One lesson = one recording. Never merge two recordings (different days / clothes) into one lesson. The same
  recording uploaded twice (link + file) is ONE lesson; the duplicate is deleted. Every lesson shows its source link.
- Details the recording check adds go INTO their own topic, never a "🧩" section at the end.
- Formulas always render as formulas: no red, no symbol inside \text, no indented lines (shown as code), board
  derivations line by line as written. Code only in programming courses, fenced and unbroken.
- Quiz after a lecture: 10–12 understanding questions covering the whole lecture. Practices: no quiz, no video.
- Exercises follow the course exam: waves open (sample exam 09/12: 2 h, 3 questions 30/30/40; the COURSE formula
  sheet + Smith charts are attached to the exam), comm open (+ his assignments), digital / Java / linear multiple
  choice (always with the full worked method – he writes it in the notebook), micro: Q1–6 short, 10 pts each (moed A
  short open answers, moed B mostly multiple choice – practise both) + Q7–8 long code analysis, 20 pts each. Java
  grade: 80% MCQ exam + 20% optional mini project at the end of the semester (he does it). Java: he watches ONLY the
  practices; lectures he learns from the chapter + explainer video.
  Quiz stays multiple choice everywhere. He is entitled to the alternative assessment (reservist): waves 4 of 5 parts
  in Q1–Q2 and all of Q3; digital best 8 of 11; micro 4 of Q1–6 + both Q7–8; linear 5 of 6, NO assignments (reservist exemption – he does not submit them, 21/12/2026); comm may skip
  1.5 parts, assignments optional (he submits them).
- Linear circuits (his rule 10/12/2026): a week's exercises are Prof. Gadi Golan's exam questions ONLY (3; fewer →
  the week's own exercises fill up to 3) – weekset.EXAM_ONLY.
- Exercises of a week = the lecture's and practice's own exercises at exam level + matching exam / assignment
  exercises. Drop trivial ones (the "1+1" of the exam's material). Never 1 exercise, never one already solved.
- Everything checked for correctness before ready; nothing made up. No podcasts unless he asks. No course chat.
