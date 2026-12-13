"""Study Hub worker CLI.

  python hub.py process <lesson_id> [--no-author]   download/transcribe (or fetch a web page), then author with Gemini
  python hub.py queued                              list lessons waiting to be processed
  python hub.py fetch <lesson_id> <out_dir>         download transcript + slides (for authoring with Claude)
  python hub.py publish <lesson_id> <chapter.json>  save a chapter written elsewhere (e.g. by Claude)

Needs SUPABASE_URL and SUPABASE_SERVICE_KEY; GEMINI_API_KEY for automatic authoring.
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from supabase import create_client

import author
import codefmt
import course_site
import media
import notify

BUCKET = "study"


from tidy import tidy  # noqa: E402 - layout of exercise solutions (11/11/2026)

import meter  # noqa: E402,F401 - counts every byte the worker downloads from Supabase (his 5 GB free quota)


def db():
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])


def now():
    return datetime.now(timezone.utc).isoformat()


class Job:
    def __init__(self, lesson_id):
        self.sb = db()
        self.lesson = self.sb.table("lessons").select("*").eq("id", lesson_id).single().execute().data
        self.course = self.sb.table("courses").select("*").eq("id", self.lesson["course_id"]).single().execute().data
        self.prefix = f"{self.lesson['user_id']}/lessons/{lesson_id}"
        self.mode = os.environ.get("AUTHOR_MODE", "auto")  # "full" = he asked for the full chapter of this lesson

    def update(self, **fields):
        fields["updated_at"] = now()
        self.sb.table("lessons").update(fields).eq("id", self.lesson["id"]).execute()
        self.lesson.update(fields)

    def log(self, msg):
        print(msg, flush=True)
        self.update(progress=msg)

    def label(self):
        kinds = {"lecture": "הרצאה", "practice": "תרגול", "lab": "ניסוי", "web": "מאמר", "other": "חומר"}
        num = f" {self.lesson['number']}" if self.lesson.get("number") else ""
        return f"{kinds.get(self.lesson['kind'], '')}{num} · {self.course['name']}"

    def previous_topics(self):
        rows = (self.sb.table("lessons").select("topics").eq("course_id", self.course["id"])
                .neq("id", self.lesson["id"]).eq("status", "ready").order("created_at").execute().data)
        return [t for r in rows for t in (r["topics"] or [])]


def transcript_with_markers(segments, slides):
    """Merge whisper segments into ~45s paragraphs with slide markers in place."""
    events = [(start, 0, n) for n, start, _ in slides] + [(s, 1, (s, e, txt)) for s, e, txt in segments]
    events.sort(key=lambda x: (x[0], x[1]))
    lines, para, para_start = [], [], None

    def flush():
        nonlocal para, para_start
        if para:
            lines.append(f"[{media.fmt_time(para_start)}] " + " ".join(para))
        para, para_start = [], None

    for t, kind, payload in events:
        if kind == 0:
            flush()
            lines.append(f"===== שקף {payload} (צולם ב-{media.fmt_time(t)} - מראה את מה שהוסבר עד כאן) =====")
        else:
            para_start = t if para_start is None else para_start
            para.append(payload[2])
            if payload[1] - para_start > 45:
                flush()
    flush()
    return "\n\n".join(lines)


def fetch_web(url):
    import trafilatura
    html = trafilatura.fetch_url(url)
    text = trafilatura.extract(html, include_formatting=True, include_tables=True, output_format="markdown") if html else None
    if not text:
        raise RuntimeError("לא הצלחתי לקרוא את תוכן הדף")
    return text


CLAUDE_WRITES = False  # 10/12/2026: lectures / practices are written by Gemini in fixed frame segments (segwrite.py),
# each segment checked by code (every frame, numbers, length) - full chapters with zero Claude tokens (his decision).


def gate(md):
    """Problems that mean a chapter lost or scrambled content (10/12/2026: linear L4 jumped 17 -> 18 -> 30 -> 15):
    slide references out of lecture order, a heading twice, a paragraph cut mid-sentence. [] = passes."""
    bad = []
    refs = [int(n) for n in re.findall(r"\(slide:(\d+)\)", md)]
    back = [(a, b) for a, b in zip(refs, refs[1:]) if b < a]
    if back:
        bad.append(f"שקפים לא בסדר ההרצאה: {back[:5]}")
    heads = [h.strip() for h in re.findall(r"^#{2,3}\s+(.+)$", md, re.M)]
    dup = sorted({h for h in heads if heads.count(h) > 1 and not re.match(r"^(דוגמה|תרגיל|פתרון|סיכום)\b", h)})
    if dup:
        bad.append(f"כותרת כפולה: {dup[:5]}")
    body = md.split("\n---\n### ✅")[0]
    for para in re.split(r"\n\s*\n", body):
        t = para.strip()
        if (t and not t.startswith(("#", "|", "$$", "```", "!", ">", "-", "*", "<")) and len(t) > 80
                and not re.search(r"[.:?!)\]$*`\"׳'״…]$", t)):
            bad.append(f"פסקה נקטעת: …{t[-60:]}")
    return bad


def cmd_process(lesson_id, do_author=True):
    job = Job(lesson_id)
    work = Path(tempfile.mkdtemp(prefix="hub_"))
    try:
        job.update(status="processing", error=None)
        slides, docs = [], []
        url = job.lesson.get("source_url") or ""
        if do_author:
            try:  # start last year's lecture N now, so it transcribes in parallel with this one
                course_site.previous_lecture(job.sb, job.lesson)
            except Exception as e:  # noqa: BLE001
                print(f"previous year lookup failed: {e}", flush=True)
        source = None
        reuse = bool(job.lesson.get("transcript")) and do_author and not os.environ.get("FRESH_FRAMES")
        if reuse:
            # A retry after the chapter step failed: reuse the transcript and snapshots instead of
            # downloading and transcribing the recording again (that takes ~0.4x its length).
            # Lessons made from a course site (course_site.py) start here: their text is the transcript.
            transcript = job.lesson["transcript"]
            from_site = transcript.startswith(course_site.SITE_NOTE)
            job.log("קורא את החומר מאתר הקורס..." if from_site else "משתמש בתמלול שכבר נעשה...")
            slides = load_slides(job, work)
            for path in course_site.FILE_REF.findall(transcript):
                data = job.sb.storage.from_(BUCKET).download(path)
                if sum(len(d) for d, _ in docs) + len(data) < 18 * 1024 * 1024:  # Gemini's inline request limit
                    docs.append((data, "application/pdf"))
            transcript = course_site.FILE_REF.sub("", transcript).replace(course_site.SITE_NOTE, "").strip()
            if re.match(r"<!-- (zoom|pasted) transcript -->", transcript):
                # Zoom's own transcript (16/11/2026: the recordings cannot be downloaded): no board snapshots, so the
                # lecturer's slides from the course files go along - this lecture's file, or the course's slide deck
                transcript = re.sub(r"^<!-- (zoom|pasted) transcript -->\s*", "", transcript)
                for path in lecture_slides(job):
                    data = job.sb.storage.from_(BUCKET).download(path)
                    if sum(len(d) for d, _ in docs) + len(data) < 18 * 1024 * 1024:
                        docs.append((data, "application/pdf"))
                        job.log(f"מצרף את השקפים: {Path(path).name}")
        elif job.lesson.get("source_path"):  # a file uploaded in the app (lab booklet, prelab...)
            job.log("מוריד את הקובץ...")
            source = work / Path(job.lesson["source_path"]).name
            source.write_bytes(job.sb.storage.from_(BUCKET).download(job.lesson["source_path"]))
        elif media.is_drive(url):
            source = media.download_drive(url, work, log=job.log)

        if reuse:
            pass
        elif source is not None and not media.is_video(source):
            docs = [(source.read_bytes(), media.mime_of(source))]
            transcript = ""
        elif job.lesson["kind"] == "web":
            job.log("קורא את הדף...")
            transcript = fetch_web(url)
        elif media.is_youtube(url) and not os.environ.get("YT_COOKIES"):
            # YouTube refuses GitHub's servers, but Gemini reads YouTube videos itself (official video input).
            # 13/12/2026: Google now answers 403 to YouTube links for every key and model (even lecture 4, which
            # worked 26/11; the videos are public). With the YT_COOKIES secret (a signed-in spare account) the
            # recording is downloaded like any other (the else branch below) - with board frames.
            transcript = media.transcribe_youtube(url, log=job.log)
        else:
            video = None
            # His order (24/11/2026): he gives both the Zoom link and the file - the link first; only if it cannot be
            # downloaded, the uploaded file.
            if source is not None and url and media.is_video(source) and not media.is_drive(url):
                try:
                    video, audio, title = media.download(url, work, log=job.log)
                    job.log("ההקלטה נלקחה מהקישור")
                except Exception as e:  # noqa: BLE001
                    job.log(f"הקישור לא עבד ({str(e)[:80]}) - משתמש בקובץ שהועלה")
                    video = None
            if video is not None:
                pass
            elif source is not None:
                video = audio = source
                title = source.stem
                # a screen recording he played faster (16/11/2026: Zoom blocks downloads, he records at x2): the file
                # or lesson title says "x2" / "2x" / "x1.5" -> back to normal speed, so speech and slide times are real
                sp = re.search(r"(?:^|[\s_-])(?:x(\d(?:\.\d+)?)|(\d(?:\.\d+)?)x)(?=$|[\s_.-])", f"{source.stem} {job.lesson.get('title') or ''}", re.I)
                speed = float(sp.group(1) or sp.group(2)) if sp else 1.0
                if 1.1 <= speed <= 3:
                    job.log(f"ההקלטה במהירות x{speed:g} - מחזיר למהירות רגילה...")
                    video = audio = media.slow_down(source, speed, work)
            else:
                video, audio, title = media.download(url, work, log=job.log)
            length = media.duration(audio)
            if length:
                # Measured on GitHub's runners: ~0.4 minutes of processing per minute of recording.
                job.log(f"אורך ההקלטה {media.fmt_time(length)} · זמן עיבוד משוער: כ-{max(5, round(length * 0.4 / 60))} דקות")
            if media.has_video(video):
                job.log("מזהה שקפים / מצבי לוח...")
                scenes = media.detect_slides(video, log=job.log)
                slides = media.save_slides(video, scenes, work)
            else:  # sound only (e.g. a WhatsApp recording of the lecturer): straight to the transcript
                slides = []
            job.log(f"מעלה {len(slides)} צילומי לוח...")
            store = job.sb.storage.from_(BUCKET)
            for n, _, p in slides:
                store.upload(f"{job.prefix}/{p.name}", p.read_bytes(),
                             {"content-type": "image/webp", "upsert": "true"})
            job.update(slide_count=len(slides))
            segments = media.transcribe_local(audio, log=job.log)
            transcript = transcript_with_markers(segments, slides)
            # He may have named it ("חלק 1") while it was downloading: never overwrite his title.
            fresh = job.sb.table("lessons").select("title").eq("id", job.lesson["id"]).single().execute().data
            if not fresh.get("title"):
                job.update(title=title)
        if not reuse:
            job.update(transcript=transcript, status="transcribed", progress="התמלול מוכן")

        if (do_author and CLAUDE_WRITES and job.lesson.get("kind") in ("lecture", "practice")
                and not transcript.startswith((course_site.SITE_NOTE, author.VLSI_NOTE))):
            # His rule (10/12/2026): every lecture and practice is written by Claude from the whole transcript and every
            # snapshot, checked slide by slide - nothing missed. Gemini no longer writes them; the lesson waits here.
            job.update(status="transcribed", progress="התמלול והשקפים מוכנים - Claude כותב את הפרק (כל שקף מול התמלול)")
            return
        if (do_author and os.environ.get("GEMINI_API_KEY") and job.lesson.get("kind") in ("lecture", "practice")
                and not docs and not transcript.startswith((course_site.SITE_NOTE, author.VLSI_NOTE))):
            # His rule (10/12/2026): the chapter replaces watching - every frame and everything said, in order.
            # Written segment by segment (segwrite), never with last year's lecture mixed in.
            import segwrite
            ch = segwrite.write(job.course, job.lesson, transcript, [(n, p) for n, _, p in slides],
                                job.previous_topics(), log=job.log)
            problems = gate(ch["chapter_md"])
            if problems:
                job.log("בדיקת מבנה: " + "; ".join(problems)[:300])
            save_chapter(job, ch, "segwrite")
            try:  # already complete by construction: the coverage queue never "audits" / pastes into it (that scrambled L4)
                import coverage
                st = coverage.load(job.sb)
                st.setdefault("audited", {})[job.lesson["id"]] = 0
                st.setdefault("v2", {})[job.lesson["id"]] = True
                coverage.save(job.sb, st, keys=["audited", "v2"])
            except Exception as e:  # noqa: BLE001
                print(f"::warning title=Coverage mark::{str(e)[:150]}", flush=True)
            return
        if do_author and os.environ.get("GEMINI_API_KEY"):
            transcript = with_previous_year(job, transcript)
            ch = author.author_with_gemini(job.course, job.lesson, transcript,
                                           [(n, p) for n, _, p in slides], job.previous_topics(), log=job.log, docs=docs,
                                           mode=job.mode)
            save_chapter(job, ch, "gemini")
        elif "(להשוואה)" in (job.lesson.get("title") or ""):
            job.log("התמלול מוכן - משמש להשוואה עם ההרצאה של השנה")
        else:
            job.log("התמלול מוכן - מחכה לכתיבת הפרק (Claude)")
    except Exception as e:
        job.update(status="error", error=author.friendly_error(e)[:2000])
        # GitHub annotation: readable through the API even where full logs are not.
        print(f"::error title=Lesson {lesson_id}::{str(e)[:900]}".replace("\n", " "), flush=True)
        # Overloads are retried by themselves; a background fill (queue_runner, QUIET) never pushes.
        # No push for Gemini being busy or out of quota: the queue retries those by itself (05/11/2026 - he got
        # "העיבוד נכשל" every few minutes while the queue was retrying).
        if not os.environ.get("QUIET") and not author._is(e, "UNAVAILABLE", "503", "overloaded", "high demand", "עמוסים",
                                                          "RESOURCE_EXHAUSTED", "429", "quota", "מכסה", "INTERNAL"):
            notify.send(job.sb, job.lesson["user_id"], f"⚠️ העיבוד נכשל: {job.label()}",
                        "לחץ כדי לראות מה קרה ולנסות שוב", f"/lessons/{job.lesson['id']}")
        raise
    finally:
        shutil.rmtree(work, ignore_errors=True)


COMPARE = """=== ההרצאה המקבילה משנה שעברה (אותו מרצה, אותו מספר הרצאה) - להשוואה ===
המקור העיקרי לפרק הוא ההרצאה של השנה (למעלה). השתמש בהרצאה משנה שעברה כך:
- הסבר או דוגמה משנה שעברה על **אותו נושא** שמבהירים יותר - הוסף במקום המתאים, מסומן "📼 משנה שעברה:".
- אם הנושאים שונים (הסדר השתנה) - אל תערבב; ציין זאת בסעיף ההשוואה.
- בסוף הפרק, לפני השאלות: "## 🔄 השוואה להרצאה משנה שעברה" - מה נוסף השנה, מה הושמט, מה הוסבר אחרת,
  ומה מופיע רק משנה שעברה (מסומן כך - ייתכן שלא יהיה במבחן של השנה).
"""


def with_previous_year(job, transcript):
    """Lecture N of a course with an imported site: add last year's lecture N (waits up to an hour for its transcript)."""
    try:
        prev = course_site.previous_lecture(job.sb, job.lesson)
    except Exception as e:  # noqa: BLE001 - the comparison is a bonus, never a reason to fail
        print(f"previous year lookup failed: {e}", flush=True)
        return transcript
    if not prev:
        return transcript
    for _ in range(60):  # it started with this job; a 3-hour Zoom takes ~65 minutes
        row = job.sb.table("lessons").select("transcript, status").eq("id", prev["id"]).single().execute().data
        if row.get("transcript") or row["status"] == "error":
            break
        job.log("מחכה לתמלול ההרצאה המקבילה משנה שעברה (להשוואה)...")
        time.sleep(60)
    if not row.get("transcript"):
        job.log("ההרצאה משנה שעברה עוד לא מוכנה - כותב בלי השוואה")
        return transcript
    # Its board snapshots are not attached here: drop their markers so no image of the wrong lecture is cited.
    prev_text = re.sub(r"^===== שקף \d+ .*$", "", row["transcript"], flags=re.M)
    return f"{transcript}\n\n{COMPARE}\n{prev_text}"


def load_slides(job, work):
    """The lesson's board snapshots from storage, as (number, start, path) like media.save_slides."""
    store, slides = job.sb.storage.from_(BUCKET), []
    for n in range(1, (job.lesson.get("slide_count") or 0) + 1):
        p = work / f"slide_{n:03d}.webp"
        try:
            p.write_bytes(store.download(f"{job.prefix}/{p.name}"))
            slides.append((n, None, p))
        except Exception:  # noqa: BLE001
            pass
    return slides


def save_exercises(job, exercises):
    """The lesson's exercises (summary mode). Ones he already marked solved stay as they are."""
    try:
        kept = (job.sb.table("exercises").select("title").eq("lesson_id", job.lesson["id"])
                .not_.is_("done_at", "null").execute().data)
        job.sb.table("exercises").delete().eq("lesson_id", job.lesson["id"]).is_("done_at", "null").execute()
    except Exception as e:  # noqa: BLE001 - database without the exercises table yet (supabase/exercises.sql)
        print(f"exercises not saved: {e}", flush=True)
        return
    done = {k["title"] for k in kept}
    rows = [{
        "user_id": job.lesson["user_id"], "course_id": job.course["id"], "lesson_id": job.lesson["id"], "source": "lesson",
        "ord": i, "title": x.get("title"), "question_md": tidy(x["question_md"]), "solution_md": tidy(x.get("solution_md") or ""),
        "topic": x.get("topic"), "exam_style": bool(x.get("exam_style")), "uncertain": bool(x.get("uncertain")),
    } for i, x in enumerate(exercises) if x.get("title") not in done]
    if rows:
        job.sb.table("exercises").insert(rows).execute()


def lecture_slides(job):
    """The PDF slides of this lecture / practice among the course files: a file named "הרצאה N" / "תרגול N" / "lecture N"
    first; otherwise the course's slide deck (kind slides, or a file named after the course / "Introduction")."""
    n, kind = job.lesson.get("number"), job.lesson.get("kind")
    mats = [m for m in job.sb.table("materials").select("title, kind, storage_path, size_bytes").eq("course_id", job.course["id"]).execute().data
            if (m.get("storage_path") or "").lower().endswith(".pdf")]
    if n:
        word = r"(?:הרצאה|lecture|שיעור)" if kind == "lecture" else r"(?:תרגול|תרגיל|practice|tutorial)"
        own = [m for m in mats if re.search(rf"{word}\s*0?{n}(?!\d)", m["title"], re.I)]
        if own:
            return [m["storage_path"] for m in own[:2]]
    deck = [m for m in mats if m.get("kind") == "slides" or re.search(r"introduction|מצגת|slides|שקפים", m["title"], re.I)]
    deck.sort(key=lambda m: -(m.get("size_bytes") or 0))
    return [m["storage_path"] for m in deck[:1]]


def next_class(sb, course_id):
    """Start of the course's next class (any kind) in the timetable, ISO; a week from now if none is set."""
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    tz = ZoneInfo("Asia/Jerusalem")
    now = datetime.now(tz)
    slots = sb.table("schedule_slots").select("weekday, start_time").eq("course_id", course_id).execute().data
    for k in range(1, 15):
        d = now + timedelta(days=k)
        todays = sorted(s["start_time"] for s in slots if s["weekday"] == (d.weekday() + 1) % 7)
        if todays:
            h, m = map(int, todays[0][:5].split(":"))
            return d.replace(hour=h, minute=m, second=0, microsecond=0).isoformat()
    return (now + timedelta(days=7)).isoformat()


def save_homework(job, items):
    """What the lecturer / TA asked to do by next time -> tasks due at the course's next class."""
    if not items:
        return
    # a course with no lecture / practice in the timetable (random signals: a retake from old recordings, assignments
    # already graded) gets no homework tasks - his screenshot 16/11/2026
    kinds = {x["kind"] for x in job.sb.table("schedule_slots").select("kind").eq("course_id", job.course["id"]).execute().data}
    if not kinds & {"lecture", "practice"}:
        return
    due = next_class(job.sb, job.course["id"])
    rows = [{"user_id": job.lesson["user_id"], "course_id": job.course["id"], "kind": "assignment",
             "title": f"📝 {text[:180]}", "due_at": due, "done": False,
             "notes": f"נאמר ב{job.label()}. עד השיעור הבא (אם נאמר מועד אחר - לעדכן).",
             "external_uid": f"hw:{job.lesson['id']}:{i}"} for i, text in enumerate(items) if text.strip()]
    try:
        job.sb.table("deadlines").upsert(rows, on_conflict="user_id,external_uid", ignore_duplicates=True).execute()
    except Exception as e:  # noqa: BLE001
        print(f"homework tasks not saved: {e}", flush=True)


def mark_progress(lesson_id, text):
    db().table("lessons").update({"status": "processing", "progress": text, "error": None}).eq("id", lesson_id).execute()


def answered(job):
    """Has he answered any question of this lesson's own quiz?"""
    ids = [q["id"] for q in job.sb.table("questions").select("id").eq("lesson_id", job.lesson["id"]).execute().data]
    if not ids:
        return False
    return bool(job.sb.table("attempts").select("id").in_("question_id", ids[:500]).limit(1).execute().data)


# Courses where every new lecture gets a podcast and a video by itself (his request 08/11/2026: he listens to the
# podcast and watches the video first, then reads). Gemini TTS - the free quota is shared with the chapters.
AUTO_STUDIO = re.compile(r"גלים ומערכות|VLSI|אקראיים|תקשורת|לינאר|ליניאר|מיקרו|מעגלים ספרתיים|java", re.I)  # no lab videos (23/11/2026)
# 09/11/2026: every lecture of all his courses (and every self-study / random-signals session) gets a podcast AND a video.
# 08/11/2026 evening: "הסרטון האחרון שיצרת יצא פגז, ככה אני רוצה מהיום והלאה לכל הרצאה" - the explainer video (subtitles,
# synced narration) for every new lecture. Podcasts stay manual (he did not ask for them again).
AUTO_KINDS = ("video",)  # podcasts dropped (his choice 22/11/2026: he watches the videos)


WAIT_MSG = "ממתין למכסה של קול Gemini - ייווצר לבד כשתתפנה"


def auto_studio(job, wait=False):
    """Once per lecture: a podcast and a video (lesson_media rows + media.yml), never twice for the same lesson."""
    les, course = job.lesson, job.course
    session = (les.get("title") or "").startswith("מפגש ")  # a study session (kind other) gets its video too
    # Lab experiments too (his request 11/11/2026: a video and a podcast on every experiment, to explain it at the board).
    if (les.get("kind") not in ("lecture", "lab") and not session) or not AUTO_STUDIO.search(course.get("name") or "") \
            or (les.get("transcript") or "").startswith(course_site.SITE_NOTE) or os.environ.get("QUIET"):
        return
    try:
        have = job.sb.table("lesson_media").select("id, kind, status").contains("lesson_ids", [les["id"]]).execute().data
        # self-study: a video only (his choice 13/11/2026: the video teaches better than the podcast)
        kinds = ("video",) if (les.get("transcript") or "").startswith(author.VLSI_NOTE) else AUTO_KINDS
        for kind in kinds:
            old = [m for m in have if m["kind"] == kind]
            if any(m["status"] != "error" for m in old):
                continue
            if old:  # it failed before (e.g. the TTS bug of 08/11/2026): the same item goes again
                job.sb.table("lesson_media").update({"status": "queued", "error": None}).eq("id", old[0]["id"]).execute()
                print(f"studio {kind} again: {course_site.dispatch_inputs('media.yml', {'media_id': old[0]['id']})}", flush=True)
                continue
            if wait:  # a backfill of many: queued for retry_studio (2 per queue run) instead of all at once on one quota
                job.sb.table("lesson_media").insert({"user_id": les["user_id"], "course_id": course["id"], "kind": kind,
                                                     "lesson_ids": [les["id"]], "status": "error", "error": WAIT_MSG}).execute()
                print(f"studio {kind}: waiting for the quota", flush=True)
                continue
            row = job.sb.table("lesson_media").insert({"user_id": les["user_id"], "course_id": course["id"], "kind": kind,
                                                       "lesson_ids": [les["id"]]}).execute().data[0]
            print(f"studio {kind}: {course_site.dispatch_inputs('media.yml', {'media_id': row['id']})}", flush=True)
    except Exception as e:  # noqa: BLE001 - the chapter is saved; the studio is an extra
        print(f"::warning title=Auto studio::{str(e)[:200]}", flush=True)


def looks_like_file(title):
    t = title or ""
    return bool(re.search(r"(?i)recording|zoom|shared_screen|speaker_view|\.mp4|^\d{6,}|_{2,}", t)) or ("_" in t and " " not in t)


def match_lecture(job, ch):
    """Which lecture a practice of unknown number belongs to: the lecture whose topics share the most words with the
    practice's topics and headings. No match -> the next lecture number (the lecturer has not reached it yet; his rule
    19/11/2026: then it waits in the latest week)."""
    def words(texts):
        return {w for t in texts for w in re.findall(r"[\w\-]{3,}", (t or "").lower())}
    mine = words((ch.get("topics") or []) + re.findall(r"^#+ (.+)$", ch.get("chapter_md") or "", re.M))
    lectures = job.sb.table("lessons").select("number, topics, chapter_md").eq("course_id", job.course["id"]) \
        .eq("kind", "lecture").execute().data
    best, score = None, 0
    for l in lectures:
        if not l.get("number"):
            continue
        theirs = words((l.get("topics") or []) + re.findall(r"^#+ (.+)$", l.get("chapter_md") or "", re.M))
        sc = len(mine & theirs)
        if sc > score:
            best, score = l["number"], sc
    if best and score >= 3:
        return best
    return max([l["number"] or 0 for l in lectures] or [0]) + 1


def cmd_sync_done(skip_rx):
    """His request 21/11/2026: a week whose lecture(s) AND practice(s) he marked read -> its week-list exercises are
    marked solved too (he solves them in that flow; the marks were missing). Courses matching skip_rx are left alone
    (waves: last week's exercises really are not done). Only adds marks - never removes one."""
    import weekset
    sb = db()
    now = datetime.now(timezone.utc).isoformat()
    skip = re.compile(skip_rx) if skip_rx else None
    for c in sb.table("courses").select("id, name, user_id, kind").eq("archived", False).execute().data:
        if c.get("kind") in ("lab", "self") or (skip and skip.search(c["name"] or "")):
            continue
        weeks = weekset.load(sb, c).get("weeks", {})
        les = sb.table("lessons").select("kind, number, title, read_at, status").eq("course_id", c["id"]).execute().data
        sessions = any((l.get("title") or "").startswith("מפגש ") for l in les)
        total = 0
        for k, w in weeks.items():
            if not k.isdigit():
                continue
            n = int(k)
            mine = [l for l in les if l.get("number") == n and l.get("status") == "ready" and not (l.get("title") or "").startswith("📦")
                    and ((l.get("title") or "").startswith("מפגש ") if sessions else l["kind"] in ("lecture", "practice"))]
            if not mine or not all(l.get("read_at") for l in mine):
                continue
            if not sessions and not {"lecture", "practice"} <= {l["kind"] for l in mine}:
                continue  # both the lecture and the practice of the week, read
            ids = list(w.get("practice", [])) + [e["id"] for e in w.get("exam", [])]
            if ids:
                got = sb.table("exercises").update({"done_at": now}).in_("id", ids).is_("done_at", "null").execute().data
                total += len(got)
                if got:
                    print(f"::notice title=Synced::{c['name']} week {n}: +{len(got)} solved", flush=True)
        print(f"::notice title=Sync::{c['name']}: {total} marked", flush=True)


def cmd_sync_undo(start, end):
    """Removes ONLY the solved marks that sync-done set in [start, end] (one run = one timestamp); his own marks stay."""
    sb = db()
    got = sb.table("exercises").update({"done_at": None}).gte("done_at", start).lte("done_at", end).execute().data
    print(f"::notice title=Sync undone::{len(got)} marks removed", flush=True)


def cmd_done_report():
    """What HE marked solved (his clicks / right first try): per course and week - and which of them are not in the
    week lists (the week page then looks unsolved)."""
    import weekset
    sb = db()
    for c in sb.table("courses").select("id, name, user_id, kind").eq("archived", False).execute().data:
        if c.get("kind") in ("lab", "self"):
            continue
        weeks = weekset.load(sb, c).get("weeks", {})
        where = {i: k for k, w in weeks.items() if k.isdigit() for i in list(w.get("practice", [])) + [e["id"] for e in w.get("exam", [])]}
        les = {l["id"]: l for l in sb.table("lessons").select("id, kind, number, title").eq("course_id", c["id"]).execute().data}
        done = sb.table("exercises").select("id, title, lesson_id, done_at").eq("course_id", c["id"]).not_.is_("done_at", "null").execute().data
        in_list = [x for x in done if x["id"] in where]
        out = [x for x in done if x["id"] not in where]
        print(f"::notice title={c['name'][:20]}::{len(done)} solved by him - {len(in_list)} in week lists, {len(out)} not", flush=True)
        for x in sorted(done, key=lambda x: x["done_at"]):
            l = les.get(x.get("lesson_id")) or {}
            print(f"  {x['done_at'][:16]} | {'week ' + where[x['id']] if x['id'] in where else 'NOT IN LIST'} | "
                  f"{l.get('kind', 'file')} {l.get('number', '')} | {x['title'][:60]}", flush=True)


def cmd_retitle(match, kind, number, title):
    """A lesson's title by hand (e.g. an uploaded file's name)."""
    sb = db()
    course = find_course(sb, match)
    got = sb.table("lessons").update({"title": title}).eq("course_id", course["id"]).eq("kind", kind) \
        .eq("number", int(number)).execute().data
    print(f"::notice title=Retitle::{kind} {number}: {len(got)} -> {title}", flush=True)


def full_from_start(job, chapter_md, short, by):
    """His rule 23/11/2026: from now on no lesson needs completions - a chapter that came out thin (under 15% of the
    transcript, or cut) is written again in full, part by part (coverage.write), BEFORE it is marked ready.
    If Gemini fails here the first chapter stays and the coverage queue rewrites it later (he has not read it yet)."""
    import coverage
    les = dict(job.lesson, chapter_md=chapter_md, status="ready")
    if by in ("claude", "segwrite") or not coverage.eligible(les) or not coverage.thin(les):
        return chapter_md
    try:
        job.sb.table("lessons").update({"progress": "הפרק יצא קצר - נכתב מחדש במלואו"}).eq("id", les["id"]).execute()
        md, qs = coverage.write(job.sb, les, job.course)
    except Exception as e:  # noqa: BLE001
        print(f"::warning title=Full chapter::{str(e)[:200]} - kept the first chapter, the coverage queue redoes it", flush=True)
        return chapter_md
    if len(md) < 0.6 * coverage.THIN * len(les["transcript"]):
        return chapter_md
    print(f"::notice title=Full chapter::{les.get('title') or les['id'][:8]}: thin ({len(chapter_md)}) -> full ({len(md)})", flush=True)
    return md


def complete_chapter(job, chapter_md, short, by):
    """His rule 23/11/2026 - "אל תחסיר ממני שום פרט": (1) a thin chapter is rewritten in full, (2) every chapter is
    compared with each part of its recording and what is missing is added to it - all before it is marked ready.
    If Gemini fails here, the coverage queue does (2) later, still before he reads the lesson."""
    import coverage
    chapter_md = full_from_start(job, chapter_md, short, by)
    les = dict(job.lesson, chapter_md=chapter_md, status="ready")
    if by in ("claude", "segwrite") or not coverage.eligible(les) or len(les.get("transcript") or "") <= 10000:
        return chapter_md
    try:
        job.sb.table("lessons").update({"progress": "בודק את הפרק מול ההקלטה - שלא יחסר אף פרט"}).eq("id", les["id"]).execute()
        new, qs = coverage.audit(job.sb, les, job.course, chapter_md)
        st = coverage.load(job.sb)
        st.setdefault("audited", {})[les["id"]] = len(new) - len(chapter_md)
        coverage.save(job.sb, st, keys=["audited"])
        print(f"::notice title=Audit::{les.get('title') or les['id'][:8]}: +{len(new) - len(chapter_md)} chars", flush=True)
        # self-check (his rule 24/11/2026: "תבדוק את עצמך"): still under 30% of the recording after the audit ->
        # written again in 20-minute parts and audited again (kept only if longer)
        if coverage.thin(dict(les, chapter_md=new)):
            job.sb.table("lessons").update({"chapter_md": new, "progress": "הפרק עדיין קצר - נכתב שוב בחלקים קטנים"}).eq("id", les["id"]).execute()
            coverage.rewrite_lesson(job.sb, les["id"])
            new = job.sb.table("lessons").select("chapter_md").eq("id", les["id"]).execute().data[0]["chapter_md"] or new
        try:  # broken formulas: the queue repairs the course's texts with the site's own renderer (24/11/2026)
            stq = coverage.load(job.sb)
            if not any(j.get("mathfix") and coverage.same_course(j.get("course") or "", job.course.get("name") or "") for j in stq.get("pending") or []):
                stq.setdefault("pending", []).append(coverage.new_job({"course": job.course.get("name"), "mathfix": True}))
                coverage.save(job.sb, stq, keys=["pending"])
        except Exception as e:  # noqa: BLE001
            print(f"::warning title=Math fix queue::{str(e)[:150]}", flush=True)
        try:  # every board block against its snapshot (his rule 24/11/2026)
            job.sb.table("lessons").update({"chapter_md": new}).eq("id", les["id"]).execute()
            coverage.board_check(job.sb, dict(les, chapter_md=new))
            new = job.sb.table("lessons").select("chapter_md").eq("id", les["id"]).execute().data[0]["chapter_md"] or new
        except Exception as e:  # noqa: BLE001
            print(f"::warning title=Boards::{str(e)[:200]}", flush=True)
        try:  # 29/11 (his report: waves L5 repeated itself): one section per topic, in lecture order, nothing lost
            if coverage.dup_score(coverage.body_of(new)) >= 5:
                job.sb.table("lessons").update({"progress": "מאחד נושאים שחוזרים - כל נושא פעם אחת, לפי סדר ההרצאה"}).eq("id", les["id"]).execute()
                merged, why = coverage.consolidate(new)
                if merged:
                    new = merged
                else:
                    print(f"::warning title=Consolidate::kept ({why})", flush=True)
                sub, _ = coverage.consolidate_sub(new)  # repeated ### sub-topics inside a topic
                new = sub or new
        except Exception as e:  # noqa: BLE001
            print(f"::warning title=Consolidate::{str(e)[:200]}", flush=True)
        return new
    except Exception as e:  # noqa: BLE001
        print(f"::warning title=Audit::{str(e)[:200]} - the coverage queue checks it later", flush=True)
        return chapter_md


def save_chapter(job, ch, by):
    ch = author.validate(ch)
    short = bool(ch.get("exercises")) or (by not in ("claude", "segwrite") and author.summary_mode(job.lesson, job.mode, job.course))
    if short:
        if os.environ.get("KEEP_EXERCISES") != "1":  # re-authoring a chapter keeps the exercises Claude already fixed (19/11/2026)
            save_exercises(job, ch["exercises"])
        if not (job.lesson.get("transcript") or "").startswith(author.VLSI_NOTE):  # no "homework" in self-study
            save_homework(job, [h for h in ch.get("homework") or [] if isinstance(h, str)])
    if ch["questions"] and answered(job):
        # He already answered this lesson's quiz: replacing it would delete his answers (attempts cascade) - his
        # study history is never deleted (05/11/2026). The old quiz stays.
        print("quiz kept: it already has his answers", flush=True)
    elif ch["questions"] and job.lesson.get("kind") == "practice":
        print("practice: no quiz (his rule 23/11/2026 - the full chapter only, the exercises follow it)", flush=True)
    elif ch["questions"]:
        # Only the chapter's own quiz is replaced: lab entry-quiz questions (source set) stay. A summary has no quiz,
        # so an earlier quiz of the lesson is kept.
        try:
            job.sb.table("questions").delete().eq("lesson_id", job.lesson["id"]).is_("source", "null").execute()
        except Exception:  # noqa: BLE001 - database without the source column yet (supabase/entry_quiz.sql)
            job.sb.table("questions").delete().eq("lesson_id", job.lesson["id"]).execute()
        job.sb.table("questions").insert([{
            "user_id": job.lesson["user_id"], "course_id": job.course["id"], "lesson_id": job.lesson["id"],
            "topic": q.get("topic"), "question": codefmt.fix(q["question"]) or q["question"], "options": q["options"],
            "correct": q["correct"], "explanation": q.get("explanation"), "difficulty": q.get("difficulty", 2),
        } for q in ch["questions"][:12]]).execute()  # code on one line -> a code block (codefmt.py, 18/11/2026); 10-12 (27/11)
    save_course_facts(job, ch)
    save_glossary(job, ch)
    chapter_md = ch["chapter_md"] + (author.verification_md(ch) if ch.get("verification") else "")
    chapter_md = complete_chapter(job, chapter_md, short, by)
    count = f"{len(ch['exercises'])} תרגילים" if short else ("פרק מלא" if job.lesson.get("kind") == "practice"
                                                              else f"{len(ch['questions'])} שאלות")
    fields = dict(chapter_md=chapter_md, topics=ch["topics"], status="ready",
                  syllabus_covered=[i for i in ch.get("syllabus_covered") or [] if isinstance(i, int)],
                  progress=f"מוכן - {count}", author=by, error=None)
    if short:
        fields["summary_md"] = chapter_md  # the full chapter, if he asks for one later, replaces chapter_md only
    if (ch.get("summary_md") or "").strip():  # Claude writes both: the full chapter and a condensed summary
        fields["summary_md"] = author.fix_arabic(ch["summary_md"].strip())
    if not job.lesson.get("title") or job.lesson["kind"] == "web" or looks_like_file(job.lesson.get("title")):
        fields["title"] = ch.get("title")  # 20/11/2026: an uploaded file's name ("Recording_1_-_..._Zoom") is no title
    if job.lesson["kind"] == "practice" and not job.lesson.get("number"):
        n = match_lecture(job, ch)  # "a practice - I don't know which one" (20/11/2026)
        if n:
            fields["number"] = n
            print(f"::notice title=Practice number::matched to lecture {n}", flush=True)
            try:  # tell him where it went (his request 23/11/2026)
                import notify as _push  # not "notify": a local of that name broke save_chapter (24/11/2026)
                _push.send(job.sb, job.lesson["user_id"], f"📌 {job.course['name']}: התרגול שהעלית = תרגול {n}",
                            f"הנושאים: {', '.join(ch.get('topics') or [])[:120]}", f"/lessons/{job.lesson['id']}")
            except Exception:  # noqa: BLE001
                pass
    try:
        job.update(**fields)
    except Exception:  # noqa: BLE001 - database without the syllabus_covered / summary_md column yet
        fields.pop("syllabus_covered", None)
        fields.pop("summary_md", None)
        job.update(**fields)
    if job.lesson.get("kind") in ("lecture", "practice") and not os.environ.get("QUIET") \
            and job.course.get("kind") != "self" and not (job.lesson.get("transcript") or "").startswith(author.VLSI_NOTE):
        try:  # the week's exercise set again, now that this lesson has its exercises (weekset.py, 11/11/2026)
            import weekset
            # only a week that has no list yet (20/11/2026: rebuilding every week with Gemini made a publish take
            # 20+ minutes when the quota was gone; existing weeks are rebuilt by the Saturday run)
            weekset.run("^" + re.escape(job.course["name"]) + "$", only_missing=True)
        except Exception as e:  # noqa: BLE001
            print(f"::warning title=Week sets::{str(e)[:200]}", flush=True)
    try:  # written in the new structure already: enrich.py must not rewrite it
        import enrich
        enrich.mark(job.sb, job.lesson, chapter_md)
    except Exception as e:  # noqa: BLE001
        print(f"structure mark not saved: {e}")
    print(f"published: {count}", flush=True)
    num = fields.get("number") or job.lesson.get("number")
    if job.lesson["kind"] == "practice" and num and not os.environ.get("REWRITE"):  # a second practice N (e.g. his upload matched to lecture N): ONE
        other = [l for l in job.sb.table("lessons").select("id, created_at").eq("course_id", job.course["id"])
                 .eq("kind", "practice").eq("number", num).execute().data if l["id"] != job.lesson["id"]]
        if other:  # his rule 21/11/2026: "practice 5 once, not three times" - merged into the older one
            # 01/12/2026 (his "why are the practices not from the recordings?"): a RECORDING is the practice. A practice
            # written from course files is merged into the recording, never the other way round; two recordings are
            # never merged (his rule 27/11/2026) - both stay.
            def rec(l):
                return bool(l.get("source_url") or l.get("source_path"))
            olds = job.sb.table("lessons").select("id, created_at, source_url, source_path").in_("id", [l["id"] for l in other]).execute().data
            mine = rec(job.lesson)
            if mine and any(rec(o) for o in olds):
                print(f"::warning title=Practice {num}::a second recording of practice {num} - kept as its own lesson", flush=True)
            else:
                if mine:  # the older practice's title names the topics; a recording's title is "...-Exersize"
                    first = job.sb.table("lessons").select("title").eq("id", sorted(olds, key=lambda l: l["created_at"])[0]["id"]).single().execute().data
                    ops = [{"merge": [o["id"] for o in olds], "into": job.lesson["id"], "title": first["title"]}]
                else:
                    ops = [{"merge": [job.lesson["id"]], "into": sorted(olds, key=lambda l: l["created_at"])[0]["id"]}]
                tmp = Path(tempfile.mkdtemp()) / "merge.json"
                tmp.write_text(json.dumps(ops), encoding="utf-8")
                cmd_reorder("^" + re.escape(job.course["name"]) + "$", tmp)
                if not mine:
                    return
    auto_studio(job)
    if (job.lesson.get("transcript") or "").startswith(course_site.SITE_NOTE) or os.environ.get("QUIET"):
        return  # last year's material from the course site / a background fill: no push for each
    notify.send(job.sb, job.lesson["user_id"], f"✅ {job.label()} מוכן" + ("" if short else " לקריאה"),
                f"{ch.get('title') or ''}\n" + (f"תקציר + {count} לפתרון" if short else count if count == "פרק מלא" else f"{count} בשאלון"),
                f"/lessons/{job.lesson['id']}")


def save_course_facts(job, ch):
    """Admin info the lecturer mentioned (exam, grading, reservist rules...) collects on the course page."""
    try:
        job.sb.table("course_facts").delete().eq("lesson_id", job.lesson["id"]).execute()
        facts = [f for f in ch.get("course_facts") or [] if f.get("text")]
        if facts:
            job.sb.table("course_facts").insert([{
                "user_id": job.lesson["user_id"], "course_id": job.course["id"], "lesson_id": job.lesson["id"],
                "category": f.get("category") or "other", "text": f["text"],
            } for f in facts]).execute()
        # Fill the course's exam type / weights only if the user hasn't set them.
        update = {}
        if not job.course.get("exam_type") and ch.get("exam_type") in ("mcq", "open", "mixed", "none"):
            update["exam_type"] = ch["exam_type"]
        weights = [w for w in ch.get("grade_weights") or [] if w.get("name") and w.get("weight")]
        if not job.course.get("grade_weights") and weights:
            update["grade_weights"] = weights
        if update:
            job.sb.table("courses").update(update).eq("id", job.course["id"]).execute()
    except Exception as e:  # noqa: BLE001 - the chapter matters more than the facts
        print(f"course facts not saved: {e}")


def save_glossary(job, ch):
    """English terms for the course's vocabulary quiz (the user reads English slowly)."""
    try:
        job.sb.table("glossary").delete().eq("lesson_id", job.lesson["id"]).execute()
        seen, rows = set(), []
        for g in ch.get("glossary") or []:
            key = g["en"].strip().lower()
            if key and key not in seen:
                seen.add(key)
                rows.append({"user_id": job.lesson["user_id"], "course_id": job.course["id"], "lesson_id": job.lesson["id"],
                             "en": g["en"].strip(), "he": g["he"].strip(), "explanation": (g.get("explanation") or "").strip()})
        if rows:
            job.sb.table("glossary").insert(rows).execute()
    except Exception as e:  # noqa: BLE001 - the chapter matters more than the word list
        print(f"glossary not saved: {e}")


def cmd_queued():
    rows = (db().table("lessons").select("id,kind,number,title,status,source_url,course_id,courses(name)")
            .in_("status", ["queued", "transcribed", "error"]).order("created_at").execute().data)
    for r in rows:
        print(f"{r['id']}  {r['status']:11}  {r['courses']['name']} / {r['kind']} {r['number'] or ''}  {r['source_url'] or ''}")


def cmd_fetch(lesson_id, out_dir):
    job = Job(lesson_id)
    out = Path(out_dir)
    (out / "slides").mkdir(parents=True, exist_ok=True)
    (out / "transcript.txt").write_text(job.lesson.get("transcript") or "", encoding="utf-8")
    meta = {"course": job.course, "lesson": {k: v for k, v in job.lesson.items() if k != "transcript"},
            "previous_topics": job.previous_topics()}
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    store = job.sb.storage.from_(BUCKET)
    for n in range(1, (job.lesson.get("slide_count") or 0) + 1):
        name = f"slide_{n:03d}.webp"
        try:
            (out / "slides" / name).write_bytes(store.download(f"{job.prefix}/{name}"))
        except Exception:  # noqa: BLE001 - finished chapters keep only the snapshots they show
            pass
    print(f"fetched to {out}")


def cmd_publish(lesson_id, path):
    ch = json.loads(Path(path).read_text(encoding="utf-8"))
    bad = gate(ch.get("chapter_md") or "")
    if bad and os.environ.get("GATE_OK") != "1":
        raise SystemExit("הפרק לא עבר את הבדיקה:\n" + "\n".join(bad))
    save_chapter(Job(lesson_id), ch, "claude")


def find_course(sb, match):
    rx = re.compile(match, re.I)
    courses = [c for c in sb.table("courses").select("*").eq("archived", False).execute().data if rx.search(c.get("name") or "")]
    if len(courses) != 1:
        raise SystemExit(f"course '{match}': {len(courses)} matches ({', '.join(c['name'] for c in courses)})")
    return courses[0]


def cmd_add(match, kind, number, title, path):
    """A lesson written by Claude without a recording (e.g. the Java self-study labs J0-J4): created once in the course
    (kind + number), then published like `publish`. Running it again updates the same lesson."""
    sb = db()
    course = find_course(sb, match)
    have = (sb.table("lessons").select("id").eq("course_id", course["id"]).eq("kind", kind).eq("number", int(number))
            .execute().data)
    if have:
        lesson_id = have[0]["id"]
    else:
        lesson_id = sb.table("lessons").insert({
            "user_id": course["user_id"], "course_id": course["id"], "kind": kind, "number": int(number), "title": title,
            "transcript": "<!-- written by Claude from course files -->", "status": "processing",
            "progress": "Claude כותב את השיעור"}).execute().data[0]["id"]
    cmd_publish(lesson_id, path)
    print(f"::notice title=Added::{course['name']} {kind} {number}: {lesson_id}", flush=True)


def cmd_exercises(match, path):
    """Corrects exercises Claude checked against the lecture's own slides (his screenshot 08/11/2026: an exercise said
    "from lecture 1" but its data was not the lecture's). JSON list of {kind, number, find, title, question_md,
    solution_md}: the exercise of that lesson whose title contains `find` gets the new text; whether he marked it
    solved is kept. Nothing else is touched."""
    sb = db()
    course = find_course(sb, match)
    fields = ("title", "question_md", "solution_md", "topic", "exam_style", "uncertain", "duplicate")  # duplicate: hidden (28/11)
    week_adds = {}
    for fx in json.loads(Path(path).read_text(encoding="utf-8")):
        for k in ("question_md", "solution_md"):  # clean layout, also for exercises Claude writes (11/11/2026)
            if fx.get(k):
                fx[k] = tidy(fx[k])
        if fx.get("id") and fx.get("to_lesson"):  # move an exercise into a lesson ("kind number"), e.g. a study session
            kind, number = fx["to_lesson"].split()
            les = sb.table("lessons").select("id").eq("course_id", course["id"]).eq("kind", kind).eq("number", int(number)).execute().data
            if les:
                sb.table("exercises").update({"lesson_id": les[0]["id"], "ord": int(fx.get("ord", 0))}).eq("id", fx["id"]).execute()
            print(f"::notice title=Exercise moved::{fx['id'][:8]} -> {fx['to_lesson']} {'ok' if les else 'NO LESSON'}", flush=True)
            continue
        if fx.get("id"):  # by id (from exercises.json of `hub.py materials`)
            got = sb.table("exercises").update({k: fx[k] for k in fields if k in fx}).eq("id", fx["id"]) \
                .eq("course_id", course["id"]).execute().data
            if got and fx.get("lock"):  # final form (e.g. the exam-style multiple choice, 18/11/2026): no reformat pass
                import exercises as exmod
                exmod.mark_read(sb, course, f"exp:{fx['id']}")
                exmod.mark_read(sb, course, f"code:{fx['id']}")
            print(f"::notice title=Exercise {'fixed' if got else 'NOT FOUND'}::{fx.get('title') or fx['id']}", flush=True)
            continue
        if fx.get("add") and fx.get("free"):  # an exercise with no lesson and no file (his own exam, rebuilt from his notebook)
            have = sb.table("exercises").select("id").eq("course_id", course["id"]).is_("lesson_id", "null") \
                .is_("material_id", "null").eq("title", fx.get("title") or "").execute().data
            row = {k: fx[k] for k in fields if k in fx}
            if have:
                sb.table("exercises").update(row).eq("id", have[0]["id"]).execute()
                print(f"::notice title=Exercise updated::{fx.get('title')} = {have[0]['id']}", flush=True)
                continue
            got = sb.table("exercises").insert({"user_id": course["user_id"], "course_id": course["id"],
                                                "source": fx.get("source", "exam"), "ord": int(fx.get("ord", 0)), **row}).execute().data
            print(f"::notice title=Exercise added::{fx.get('title')} = {got[0]['id']}", flush=True)
            continue
        if fx.get("add") and fx.get("material"):  # an exercise from a course file (e.g. a past exam in a course with no lessons)
            mats = [m for m in sb.table("materials").select("id, title, kind").eq("course_id", course["id"]).execute().data
                    if m["title"] == fx["material"]]
            if not mats:
                print(f"::warning title=Exercise add::no file '{fx['material']}'", flush=True)
                continue
            have = sb.table("exercises").select("id").eq("material_id", mats[0]["id"]).eq("title", fx.get("title") or "").execute().data
            row = {k: fx[k] for k in fields if k in fx}
            if have:  # once: running the same file again updates it
                sb.table("exercises").update(row).eq("id", have[0]["id"]).execute()
                print(f"::notice title=Exercise updated::{fx.get('title')} = {have[0]['id']}", flush=True)
                continue
            got = sb.table("exercises").insert({"user_id": course["user_id"], "course_id": course["id"], "material_id": mats[0]["id"],
                                                "source": fx.get("source", "exam"), "ord": int(fx.get("ord", 0)), **row}).execute().data
            print(f"::notice title=Exercise added::{fx.get('title')} = {got[0]['id']}", flush=True)
            continue
        if fx.get("add"):  # an exercise the lesson had and the app was missing
            les = (sb.table("lessons").select("id").eq("course_id", course["id"]).eq("kind", fx["kind"])
                   .eq("number", int(fx["number"])).execute().data)
            if len(les) != 1:
                print(f"::warning title=Exercise add::{fx['kind']} {fx['number']}: {len(les)} lessons", flush=True)
                continue
            row = {k: fx[k] for k in fields if k in fx}
            have = sb.table("exercises").select("id").eq("lesson_id", les[0]["id"]).eq("title", fx.get("title") or "").execute().data
            if have:  # once: running the same file again updates it
                sb.table("exercises").update(row).eq("id", have[0]["id"]).execute()
                ex_id = have[0]["id"]
            else:
                last = sb.table("exercises").select("ord").eq("lesson_id", les[0]["id"]).order("ord", desc=True).limit(1).execute().data
                ex_id = sb.table("exercises").insert({"user_id": course["user_id"], "course_id": course["id"], "lesson_id": les[0]["id"],
                                                      "source": "lesson", "ord": (last[0]["ord"] + 1) if last else 0,
                                                      **row}).execute().data[0]["id"]
            if fx.get("lock"):
                import exercises as exmod
                exmod.mark_read(sb, course, f"exp:{ex_id}")
                exmod.mark_read(sb, course, f"code:{ex_id}")
            if fx.get("week"):  # also into that week's exercise list (written once, after the loop)
                week_adds.setdefault(int(fx["week"]), []).append(ex_id)
            print(f"::notice title=Exercise {'updated' if have else 'added'}::{fx['kind']} {fx['number']}: {fx.get('title')}", flush=True)
            continue
        lessons = (sb.table("lessons").select("id").eq("course_id", course["id"]).eq("kind", fx["kind"])
                   .eq("number", int(fx["number"])).execute().data)
        hit = [x for l in lessons for x in sb.table("exercises").select("id, title").eq("lesson_id", l["id"]).execute().data
               if fx["find"] in (x.get("title") or "")]
        if len(hit) != 1:
            print(f"::warning title=Exercise fix::{fx['kind']} {fx['number']} '{fx['find']}': {len(hit)} matches", flush=True)
            continue
        sb.table("exercises").update({k: fx[k] for k in ("title", "question_md", "solution_md") if fx.get(k)}) \
            .eq("id", hit[0]["id"]).execute()
        print(f"::notice title=Exercise fixed::{fx['kind']} {fx['number']}: {fx.get('title') or hit[0]['title']}", flush=True)
    if week_adds:
        import weekset
        weekset.add(sb, course, week_adds)


def cmd_core(match, path):
    """The weekly core exercises (3-5 a week, his request 08/11/2026) of a course: chapters/<course>_core.json ->
    <user>/materials/<course>/exercise_core.json, read by the course's exercises page (the rest is an optional bank)."""
    sb = db()
    course = find_course(sb, match)
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/exercise_core.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true"})
    print(f"::notice title=Core exercises::{course['name']}: " + ", ".join(f"week {w}: {len(v)}" for w, v in data["weeks"].items()), flush=True)


def cmd_quiz_code(match, apply=False):
    """Quiz questions with code written on one line (his screenshot 18/11/2026) -> the code in a block, one statement
    per line. match "*" = every course. Without apply: counts and prints a few examples only."""
    sb = db()
    courses = sb.table("courses").select("id, name").execute().data if match == "*" else [find_course(sb, match)]
    for c in courses:
        n, shown = 0, 0
        for q in sb.table("questions").select("id, question").eq("course_id", c["id"]).execute().data:
            new = codefmt.fix(q["question"] or "", "c" if "מיקרו" in c["name"] else None)
            if not new:
                continue
            n += 1
            if shown < 30:
                print(f"::notice title=Quiz code {c['name']}::{new[:400]!r}", flush=True)
                shown += 1
            if apply:
                sb.table("questions").update({"question": new}).eq("id", q["id"]).execute()
        print(f"::notice title=Quiz code::{c['name']}: {n} questions {'fixed' if apply else 'to fix'}", flush=True)


def cmd_quiz_add(match, kind, number, path):
    """Adds checked multiple-choice questions to an existing lesson's quiz (17/11/2026: random signals sessions 2-4 had 1-2
    questions). JSON list of {question, options, correct, explanation, topic, difficulty}; a question already there
    (same text) is skipped, so running it again adds nothing."""
    sb = db()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data and isinstance(data[0], dict) and "lesson_id" in data[0]:  # [{lesson_id, questions}] - several lessons at once
        for item in data:            # (21/11/2026: lectures in parts share kind+number, so by id)
            les = sb.table("lessons").select("id, user_id, course_id, title").eq("id", item["lesson_id"]).execute().data
            if not les:
                continue
            have = {q["question"] for q in sb.table("questions").select("question").eq("lesson_id", les[0]["id"]).execute().data}
            rows = [{"user_id": les[0]["user_id"], "course_id": les[0]["course_id"], "lesson_id": les[0]["id"],
                     "topic": q.get("topic"), "question": q["question"], "options": q["options"], "correct": q["correct"],
                     "explanation": q.get("explanation"), "difficulty": q.get("difficulty", 1)}
                    for q in item["questions"] if q["question"] not in have]
            if rows:
                sb.table("questions").insert(rows).execute()
            print(f"::notice title=Quiz::{(les[0].get('title') or '')[:40]}: +{len(rows)}", flush=True)
        return
    course = find_course(sb, match)
    les = sb.table("lessons").select("id, user_id").eq("course_id", course["id"]).eq("kind", kind).eq("number", int(number)).execute().data
    if not les:
        print(f"::warning title=Quiz::{course['name']} {kind} {number}: no such lesson", flush=True)
        return
    have = {q["question"] for q in sb.table("questions").select("question").eq("lesson_id", les[0]["id"]).execute().data}
    rows = [{"user_id": les[0]["user_id"], "course_id": course["id"], "lesson_id": les[0]["id"], "topic": q.get("topic"),
             "question": q["question"], "options": q["options"], "correct": q["correct"], "explanation": q.get("explanation"),
             "difficulty": q.get("difficulty", 2)} for q in data if q["question"] not in have]
    if rows:
        sb.table("questions").insert(rows).execute()
    print(f"::notice title=Quiz::{course['name']} {kind} {number}: +{len(rows)} questions ({len(have) + len(rows)} in all)", flush=True)


def cmd_assignments(match, path):
    """📝 The course's graded assignments with full solutions (his request 16/11/2026, communication systems: 10% of the
    grade). The file comes sealed through the public repo (sealed.py); stored privately as
    <user>/materials/<course>/assignments.json and shown on /courses/<id>/assignments."""
    sb = db()
    course = find_course(sb, match)
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/assignments.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true"})
    print(f"::notice title=Assignments::{course['name']}: {len(data.get('items') or [])} assignments", flush=True)


def cmd_forecast(match, path):
    """🎯 The expected exam of a course (his request 09/11/2026), updated weekly by Claude: chapters/<course>_forecast.json
    -> <user>/materials/<course>/exam_forecast.json, shown on the course's "מבחן צפוי" page."""
    sb = db()
    course = find_course(sb, match)
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/exam_forecast.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true"})
    print(f"::notice title=Exam forecast::{course['name']}: {len(data.get('sections') or [])} sections", flush=True)
    try:  # and the same as a printable mock exam (his request 09/11/2026): questions first, full solutions after
        forecast_pdf(sb, course, data)
    except Exception as e:  # noqa: BLE001 - the page has the forecast anyway
        print(f"::warning title=Exam forecast PDF::{str(e)[:300]}", flush=True)


def forecast_pdf(sb, course, data):
    import sheet_pdf
    if data.get("mock"):  # a full mock exam in the real format (his request 09/11/2026: MCQ stays MCQ, the real count)
        md = mock_md(data)
        n = len(data["mock"])
    else:
        md, n = sections_md(sb, data)
    path = f"{course['user_id']}/materials/{course['id']}/exam_forecast.pdf"
    sb.storage.from_(BUCKET).upload(path, sheet_pdf.render(md, course.get("name") or ""), {"content-type": "application/pdf", "upsert": "true"})
    if not sb.table("materials").select("id").eq("storage_path", path).execute().data:
        sb.table("materials").insert({"user_id": course["user_id"], "course_id": course["id"], "title": "🎯 מבחן צפוי (PDF)",
                                      "kind": "other", "storage_path": path, "mime": "application/pdf"}).execute()
    print(f"::notice title=Exam forecast PDF::{course['name']}: {n} questions", flush=True)


HEB = "אבגדהו"


def mock_md(data):
    q, sol = [], []
    for i, m in enumerate(data["mock"], 1):
        head = " · ".join(x for x in [f"{m['points']} נק׳" if m.get("points") else "", f"סיכוי {m['chance']}%" if m.get("chance") else "",
                                       m.get("source", "")] if x)
        body = f"### שאלה {i}" + (f" – {m['topic']}" if m.get("topic") else "") + f"\n> {head}\n\n{m['question_md']}\n"
        if m.get("options"):
            body += "\n" + "\n".join(f"{HEB[k]}. {o}  " for k, o in enumerate(m["options"])) + "\n"
        q.append(body)
        ans = f" – התשובה: **{HEB[m['answer']]}**" if m.get("options") and m.get("answer") is not None else ""
        sol.append(f"### פתרון שאלה {i}{ans}\n\n{m['solution_md']}\n")
    return (f"<!-- title: 🎯 מבחן צפוי -->\n# מבחן צפוי\n\n**המבנה:** {data.get('format', '')}\n\n"
            f"**לפי:** {data.get('basis', '')} · עודכן {data.get('updated', '')}\n\n"
            f"> מבחן מלא במבנה האמיתי. פותרים לבד, בזמן ובתנאי מבחן; הפתרונות המלאים בחלק ב׳.\n\n## חלק א׳ – המבחן\n\n"
            + "\n".join(q) + "\n\n## חלק ב׳ – פתרונות מלאים\n\n" + "\n".join(sol))


def sections_md(sb, data):
    ids = [x for s in data.get("sections") or [] for x in (s.get("exercise_ids") or [])[:2]]
    ex = {r["id"]: r for r in sb.table("exercises").select("id, title, question_md, solution_md").in_("id", ids).execute().data} if ids else {}
    secs = sorted(data.get("sections") or [], key=lambda s: -s["chance"])
    q, sol, n = [], [], 0
    for s in secs:
        head = f"{s['chance']}% סיכוי" + (f" · {s['points']} נק׳" if s.get("points") else "")
        picks = [ex[x] for x in (s.get("exercise_ids") or [])[:2] if x in ex]
        if not picks:
            q.append(f"### {s['title']}\n> {head} · ⏳ עוד לא נלמד – שאלה תיכנס כשיילמד.\n")
            continue
        for e in picks:
            n += 1
            q.append(f"### שאלה {n} – {s['title']}\n> {head} · {s['why']}\n\n{e['question_md']}\n")
            sol.append(f"### פתרון שאלה {n} – {e.get('title') or s['title']}\n\n{e.get('solution_md') or '—'}\n")
    md = (f"<!-- title: 🎯 מבחן צפוי -->\n# מבחן צפוי\n\n**המבנה:** {data.get('format', '')}\n\n"
          f"**לפי:** {data.get('basis', '')} · עודכן {data.get('updated', '')}\n\n"
          f"> פותרים קודם לבד, בזמן ובתנאי מבחן; הפתרונות המלאים בחלק ב׳.\n\n## חלק א׳ – השאלות\n\n" + "\n".join(q)
          + "\n\n## חלק ב׳ – פתרונות מלאים\n\n" + "\n".join(sol))
    return md, n


def cmd_course_set(match, path):
    """Course facts he told Claude (e.g. 09/11/2026: communication assignments = 10% מגן, not uploaded yet). JSON
    {grade_weights: [{name, weight}], facts: [{category, text}]} - weights replace the old ones, facts are added once."""
    sb = db()
    course = find_course(sb, match)
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("grade_weights"):
        sb.table("courses").update({"grade_weights": data["grade_weights"]}).eq("id", course["id"]).execute()
    if data.get("exam_type") in ("mcq", "open", "mixed", "none"):  # his word on the exam's format (27/11/2026: micro)
        sb.table("courses").update({"exam_type": data["exam_type"]}).eq("id", course["id"]).execute()
    have = {f["text"] for f in sb.table("course_facts").select("text").eq("course_id", course["id"]).execute().data}
    for f in data.get("facts") or []:
        if f["text"] not in have:
            sb.table("course_facts").insert({"user_id": course["user_id"], "course_id": course["id"],
                                             "category": f.get("category", "other"), "text": f["text"]}).execute()
    print(f"::notice title=Course updated::{course['name']}: {data}", flush=True)


def cmd_task(match, title, due_local):
    """A task (deadline) in the course, e.g. a reminder he asked for; due_local 'YYYY-MM-DDTHH:MM' Israel time."""
    from zoneinfo import ZoneInfo
    from datetime import datetime as dt
    sb = db()
    course = find_course(sb, match)
    due = dt.fromisoformat(due_local).replace(tzinfo=ZoneInfo("Asia/Jerusalem")).isoformat()
    sb.table("deadlines").insert({"user_id": course["user_id"], "course_id": course["id"], "kind": "other", "title": title,
                                  "due_at": due, "done": False, "notes": "תזכורת שביקשת מ-Claude"}).execute()
    print(f"::notice title=Task added::{title} ({due_local})", flush=True)


def cmd_drive(match, path):
    """Course files that live in a public Drive folder (e.g. the students' past-exam folder): a materials row per file
    (storage_path "drive:<id>", as the app's "add from Drive" does), once each. JSON list of {id, title, kind}."""
    sb = db()
    course = find_course(sb, match)
    have = {m["storage_path"] for m in sb.table("materials").select("storage_path").eq("course_id", course["id"]).execute().data}
    for f in json.loads(Path(path).read_text(encoding="utf-8")):
        sp = f"drive:{f['id']}"
        if sp in have:
            print(f"already there: {f['title']}", flush=True)
            continue
        sb.table("materials").insert({"user_id": course["user_id"], "course_id": course["id"], "title": f["title"],
                                      "kind": f.get("kind", "other"), "storage_path": sp, "mime": "application/pdf"}).execute()
        print(f"::notice title=Drive file added::{f['title']}", flush=True)


def cmd_studio_retry():
    """Every podcast / video that ended in an error goes again (after a TTS fix)."""
    sb = db()
    names = {c["id"]: c["name"] or "" for c in sb.table("courses").select("id, name").execute().data}
    for m in sb.table("lesson_media").select("id, kind, course_id").eq("status", "error").execute().data:
        if not AUTO_STUDIO.search(names.get(m["course_id"], "")) or m["kind"] not in AUTO_KINDS:
            continue  # only the course he asked for (waves)
        sb.table("lesson_media").update({"status": "queued", "error": None}).eq("id", m["id"]).execute()
        print(f"::notice title=Studio retry::{m['kind']} {m['id'][:8]}: {course_site.dispatch_inputs('media.yml', {'media_id': m['id']})}", flush=True)


def cmd_studio_list(drop=""):
    """Every podcast / video with its course, status and length; ids in `drop` (comma list) are removed (row + file)."""
    sb = db()
    names = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").execute().data}
    nums = {l["id"]: f"{l['kind'][:3]}{l.get('number')}" for l in sb.table("lessons").select("id, kind, number").execute().data}
    for m in sb.table("lesson_media").select("id, course_id, kind, status, duration_sec, storage_path, error, created_at, lesson_ids").order("created_at").execute().data:
        if drop and (m["id"][:8] in drop.split(",") or (drop == "podcasts" and m["kind"] == "podcast")):
            if m.get("storage_path"):
                sb.storage.from_(BUCKET).remove([m["storage_path"]])
            sb.table("lesson_media").delete().eq("id", m["id"]).execute()
            print(f"::notice title=Studio removed::{m['kind']} {m['id'][:8]} {names.get(m['course_id'])}", flush=True)
            continue
        real = ""
        if m.get("storage_path") and m["status"] == "ready":
            try:
                p = Path(tempfile.mkdtemp()) / Path(m["storage_path"]).name
                p.write_bytes(sb.storage.from_(BUCKET).download(m["storage_path"]))
                import media as _m
                real = f" file={_m.duration(str(p)):.0f}s size={p.stat().st_size // 1024}KB"
            except Exception as e:  # noqa: BLE001
                real = f" file? {str(e)[:80]}"
        print(f"::notice title=Studio {m['id'][:8]}::{m['id']} {','.join(nums.get(x, '?') for x in m.get('lesson_ids') or [])} | "
              f"{names.get(m['course_id'])} | {m['kind']} | {m['status']} | "
              f"db={m.get('duration_sec')}s{real} | {m['created_at'][:16]} | {(m.get('error') or '')[:80]}", flush=True)


def cmd_studio_backfill(match):
    """A podcast and a video for every ready lecture of the course that has none yet (auto_studio for old lectures)."""
    sb = db()
    course = find_course(sb, match)
    rows = [l for l in sb.table("lessons").select("*").eq("course_id", course["id"]).in_("kind", ["lecture", "other"]).eq("status", "ready").execute().data
            if l["kind"] == "lecture" or (l.get("title") or "").startswith("מפגש ")]
    for n, les in enumerate(sorted(rows, key=lambda l: l.get("number") or 0)):
        class J:  # the bits of a process job auto_studio reads
            pass
        j = J()
        j.sb, j.lesson, j.course = sb, les, course
        print(f"lecture {les.get('number')}:", flush=True)
        auto_studio(j, wait=True)  # all wait in the queue: retry_studio makes 2 per run, as the voice quota allows


def cmd_studio_ids(ids):
    """05/12/2026: a video now for each lesson id (comma separated), in that order. The media project is blocked for
    its download quota until 12/12, so studio.store_media falls back to the app's own storage - they play now."""
    sb = db()
    for lid in [x.strip() for x in ids.split(",") if x.strip()]:
        l = sb.table("lessons").select("id, user_id, course_id, status").eq("id", lid).single().execute().data
        if l["status"] != "ready":
            print(f"::warning title=Studio ids::{lid[:8]} not ready - skipped", flush=True)
            continue
        row = sb.table("lesson_media").insert({"user_id": l["user_id"], "course_id": l["course_id"], "kind": "video",
                                               "lesson_ids": [l["id"]]}).execute().data[0]
        print(f"::notice title=Studio ids::{lid[:8]}: {course_site.dispatch_inputs('media.yml', {'media_id': row['id']})}", flush=True)


def cmd_studio_new(match, number, kind):
    """One podcast / video for lecture N of the course, now (a test or his request)."""
    if kind == "podcast" and not os.environ.get("PODCAST_OK"):  # his rule 27/11/2026: no podcasts unless he asks
        print("::warning title=Studio new::podcasts are off (his rule 27/11/2026) - nothing made", flush=True)
        return
    sb = db()
    course = find_course(sb, match)
    les = (sb.table("lessons").select("id, user_id").eq("course_id", course["id"]).eq("kind", "lecture")
           .eq("number", int(number)).eq("status", "ready").execute().data)
    if not les:
        raise SystemExit(f"no ready lecture {number}")
    row = sb.table("lesson_media").insert({"user_id": les[0]["user_id"], "course_id": course["id"], "kind": kind,
                                           "lesson_ids": [les[0]["id"]]}).execute().data[0]
    print(f"::notice title=Studio new::{kind} lecture {number}: {course_site.dispatch_inputs('media.yml', {'media_id': row['id']})}", flush=True)


REDO_MSG = "סרטון מחדש (קול מסונכרן לשקופית; נוסחאות שנחתכו) - " + WAIT_MSG


def cmd_studio_redo(match):
    """A new video for every lecture and study session ("מפגש N") of the course - the formula-clipping fix of 12/11/2026.
    Queued like a backfill (retry_studio makes 2 per queue run, sessions first); the old video stays until the new
    one is ready, then the app shows only the newest."""
    sb = db()
    course = find_course(sb, match)
    les = [l for l in sb.table("lessons").select("id, user_id, kind, number, title").eq("course_id", course["id"]).eq("status", "ready").execute().data
           if l["kind"] == "lecture" or (l.get("title") or "").startswith("מפגש ")]
    les.sort(key=lambda l: (l["kind"] == "lecture", l.get("number") or 0))
    for l in les:
        sb.table("lesson_media").insert({"user_id": l["user_id"], "course_id": course["id"], "kind": "video",
                                         "lesson_ids": [l["id"]], "status": "error", "error": REDO_MSG}).execute()
    print(f"::notice title=Studio redo::{course['name']}: {len(les)} videos queued", flush=True)


def cmd_rewrite(lesson_id):
    """10/12/2026: an existing lecture / practice written again by the segmented pipeline (segwrite) - every frame,
    nothing missing. The recording is taken again so every frame is captured (old lessons were capped at 90); if it
    cannot be downloaded any more, the stored transcript and snapshots are used. The old chapter is kept in storage,
    the exercises stay, an answered quiz stays (his answers are never deleted), a lecture gets a new video."""
    sb = db()
    l = sb.table("lessons").select("id, user_id, course_id, kind, chapter_md, read_at").eq("id", lesson_id).single().execute().data
    if l.get("chapter_md"):
        sb.storage.from_(BUCKET).upload(f"{l['user_id']}/lessons/{l['id']}/chapter_before_segwrite.md", l["chapter_md"].encode(),
                                        {"content-type": "text/markdown; charset=utf-8", "upsert": "true"})
    os.environ.update(KEEP_EXERCISES="1", REWRITE="1", QUIET="1")  # no merge, no "failed" push on the first try
    try:
        os.environ["FRESH_FRAMES"] = "1"
        cmd_process(lesson_id)
    except Exception as e:  # noqa: BLE001 - expired link etc.: the stored transcript + snapshots
        print(f"::warning title=Rewrite::recording not available again ({str(e)[:150]}) - using the stored transcript", flush=True)
        os.environ.pop("FRESH_FRAMES", None)
        cmd_process(lesson_id)
    if l["kind"] == "lecture":
        sb.table("lesson_media").insert({"user_id": l["user_id"], "course_id": l["course_id"], "kind": "video",
                                         "lesson_ids": [l["id"]], "status": "error", "error": REDO_MSG}).execute()


def cmd_studio_count():
    """How many videos / podcasts are still waiting, per course and kind (no file is downloaded)."""
    import collections
    sb = db()
    names = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").execute().data}
    rows = sb.table("lesson_media").select("course_id, kind, status, error, lesson_ids, created_at").execute().data
    ready = [r for r in rows if r["status"] == "ready"]
    left = collections.Counter()
    for r in rows:
        if r["status"] in ("queued", "processing") or (r["status"] == "error" and any(w in (r.get("error") or "") for w in ("מכסה", "עמוסים"))):
            done = any(x["kind"] == r["kind"] and sorted(x["lesson_ids"] or []) == sorted(r["lesson_ids"] or []) and x["created_at"] > r["created_at"] for x in ready)
            if not done:
                left[(names.get(r["course_id"], "?"), r["kind"])] += 1
    for (c, k), n in sorted(left.items()):
        print(f"::notice title=Left::{c} | {k} | {n}", flush=True)
    print(f"::notice title=Left total::{sum(left.values())}", flush=True)


def cmd_media_get(out_dir):
    """The newest ready video and podcast (to check them in a session) -> out_dir."""
    sb = db()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for kind in ("video", "podcast"):
        rows = (sb.table("lesson_media").select("id, storage_path, script, duration_sec").eq("kind", kind).eq("status", "ready")
                .order("created_at", desc=True).limit(1).execute().data)
        if rows and rows[0].get("storage_path"):
            r = rows[0]
            (out / Path(r["storage_path"]).name).write_bytes(sb.storage.from_(BUCKET).download(r["storage_path"]))
            (out / f"{kind}_script.md").write_text(r.get("script") or "", encoding="utf-8")


def cmd_tts():
    """Which Gemini speech (TTS) models exist for our keys now, and does a two-voice Hebrew line work on each."""
    import asyncio
    try:
        import edge_tts as et
        for v, t in [("he-IL-HilaNeural", "שלום, זו בדיקה."), ("he-IL-AvriNeural", "שלום, זו בדיקה."), ("en-US-AriaNeural", "Hello test.")]:
            for rate in (None, "+5%"):
                out = Path(tempfile.mkdtemp()) / "e.mp3"
                try:
                    c = et.Communicate(t, v, rate=rate) if rate else et.Communicate(t, v)
                    asyncio.run(c.save(str(out)))
                    print(f"::notice title=edge {v} {rate}::ok {out.stat().st_size}B", flush=True)
                except Exception as e:  # noqa: BLE001
                    print(f"::warning title=edge {v} {rate}::{str(e)[:200]}", flush=True)
        print(f"::notice title=edge voices::{[x['ShortName'] for x in asyncio.run(et.list_voices()) if x['Locale'].startswith('he')]}", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"::warning title=edge import::{e}", flush=True)
    from google import genai
    import studio
    client = genai.Client(api_key=author._keys()[0])
    img = studio.illustrate("a plane electromagnetic wave traveling along z, E-field arrows along x, H-field arrows along y",
                            Path(tempfile.mkdtemp()) / "probe.png")
    print(f"::notice title=Image probe::{'ok ' + str(img.stat().st_size) + 'B' if img else 'no image'}", flush=True)
    allm = [m.name.split("/")[-1] for m in client.models.list(config={"page_size": 200})]
    print(f"::notice title=All models ({len(allm)})::{', '.join(allm)[:3500]}", flush=True)
    names = [n for n in allm if "tts" in n.lower() or "audio" in n.lower() or "speech" in n.lower()]
    names = names or list(studio.TTS_MODELS)
    import requests
    import google.genai as gg
    print(f"::notice title=SDK::google-genai {getattr(gg, '__version__', '?')}; client has interactions: {hasattr(client, 'interactions')}", flush=True)
    key = author._keys()[0]
    single = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Kore"}}}
    probes = [
        ("v1beta", "gemini-3.8-flash-tts", {"responseModalities": ["AUDIO"], "speechConfig": single}),
        ("v1alpha", "gemini-3.8-flash-tts", {"responseModalities": ["AUDIO"], "speechConfig": single}),
        ("v1beta", "gemini-3.8-flash-tts", {"responseModalities": ["AUDIO"]}),
        ("v1beta", "gemini-omni-flash-preview", {"responseModalities": ["AUDIO"]}),
        ("v1beta", "gemini-omni-flash-preview", {"responseModalities": ["AUDIO"], "speechConfig": single}),
    ]
    for ver, model, gc in probes:
        r = requests.post(f"https://generativelanguage.googleapis.com/{ver}/models/{model}:generateContent?key={key}",
                          json={"contents": [{"parts": [{"text": "אמור בעברית: שלום, זו בדיקה."}]}], "generationConfig": gc}, timeout=120)
        body = r.text
        ok = '"inlineData"' in body
        print(f"::notice title=probe {ver} {model} {list(gc)}::{r.status_code} audio={ok} {body[:300] if not ok else ''}", flush=True)
    for ep in ("v1beta/interactions", "v1alpha/interactions"):
        r = requests.post(f"https://generativelanguage.googleapis.com/{ep}?key={key}",
                          json={"model": "gemini-3.8-flash-tts", "input": "שלום, זו בדיקה.", "response_modalities": ["AUDIO"],
                                "generation_config": {"speech_config": [{"voice": "Kore", "language": "he"}]}}, timeout=120)
        print(f"::notice title=probe {ep}::{r.status_code} {r.text[:400]}", flush=True)
    work = Path(tempfile.mkdtemp())
    for name in names[:8]:
        studio.TTS_MODELS[:] = [name]
        try:
            studio.tts(["נועה: שלום, זו בדיקה.", "דן: מעולה, שומעים אותך."], work, 0)
            print(f"::notice title=TTS ok::{name}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"::warning title=TTS fail {name}::{' '.join(str(e).split())[:600]}", flush=True)


def cmd_sheet(match, path):
    """His course help sheet ("📄 דף נוסחאות" / Java syntax sheet) written by Claude; docs.py later only adds to it."""
    import docs
    sb = db()
    course = find_course(sb, match)
    docs.save(sb, course, Path(path).read_text(encoding="utf-8"), "נכתב ע״י Claude")


def cmd_drivefiles(ids, out_dir):
    """Shared Drive files by id -> out_dir (for a session to read past exams; the session's proxy blocks Google downloads)."""
    import gdown
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for fid in ids.split(","):
        try:
            got = gdown.download(id=fid, output=str(out / fid) + "_", quiet=True)
            print(f"{fid}: {Path(got).name if got else 'failed'}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"{fid}: failed {str(e)[:120]}", flush=True)


def cmd_exam_heads(match, out_dir, title_rx="", every_page=False):
    """Who wrote each past exam of a course (his request 10/12/2026: linear exercises = Prof. Gadi Golan's exam
    questions only): the first page's text + a small picture of it (scanned exams), into out_dir/heads.json."""
    import fitz
    import gdown
    sb = db()
    course = find_course(sb, match)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = sb.table("materials").select("id, title, kind, storage_path").eq("course_id", course["id"]).execute().data
    heads = []
    for m in rows:
        if not re.search(r"מבחן|מועד|exam", m["title"] or "", re.I) or m["kind"] not in ("past_exam", "solution", "other"):
            continue
        if title_rx and not re.search(title_rx, m["title"] or ""):
            continue
        f = out / f"{m['id']}.pdf"
        try:
            sp = m["storage_path"]
            if sp.startswith("drive:"):
                gdown.download(id=sp[6:], output=str(f), quiet=True)
            else:
                f.write_bytes(sb.storage.from_(BUCKET).download(sp))
            doc = fitz.open(f)
            text = doc[0].get_text()[:1500]
            for k in range(len(doc) if every_page else 1):  # every page: the circuit drawings of the questions
                doc[k].get_pixmap(dpi=110 if every_page else 60).save(out / (f"{m['id']}_p{k + 1}.png" if every_page else f"{m['id']}.png"))
            heads.append({"id": m["id"], "title": m["title"], "pages": len(doc), "text": text})
            f.unlink()
        except Exception as e:  # noqa: BLE001
            heads.append({"id": m["id"], "title": m["title"], "error": str(e)[:200]})
    (out / "heads.json").write_text(json.dumps(heads, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(heads)} exams", flush=True)


def cmd_exam_crops(match, spec_path):
    """The question as a picture (his request 10/12/2026: the exam question itself, with its drawing, above clickable
    options): spec [{id, material, page, clip:[x0,y0,x1,y1] page fractions}] -> each exam page rendered at 170 dpi,
    cut, uploaded to <uid>/materials/<cid>/exq/<exercise_id>.png (private; the exercises page signs `study:` images)."""
    import fitz
    import gdown
    sb = db()
    course = find_course(sb, match)
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    ids = {x["id"][:8]: x["id"] for x in sb.table("exercises").select("id").eq("course_id", course["id"]).execute().data}
    mats = {m["id"]: m for m in sb.table("materials").select("id, storage_path").eq("course_id", course["id"]).execute().data}
    docs = {}
    n = 0
    for c in spec:
        ex = ids.get(c["id"][:8])
        m = mats.get(c["material"])
        if not ex or not m:
            print(f"::warning::{c['id']}: exercise or material not in the course", flush=True)
            continue
        if m["id"] not in docs:
            f = Path(f"/tmp/exq_{m['id']}.pdf")
            sp = m["storage_path"]
            if sp.startswith("drive:"):
                gdown.download(id=sp[6:], output=str(f), quiet=True)
            else:
                f.write_bytes(sb.storage.from_(BUCKET).download(sp))
            docs[m["id"]] = fitz.open(f)
        page = docs[m["id"]][c["page"] - 1]
        r = page.rect
        x0, y0, x1, y1 = c["clip"]
        png = page.get_pixmap(dpi=170, clip=fitz.Rect(r.x0 + x0 * r.width, r.y0 + y0 * r.height,
                                                      r.x0 + x1 * r.width, r.y0 + y1 * r.height)).tobytes("png")
        sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/exq/{ex}.png", png,
                                        {"content-type": "image/png", "upsert": "true"})
        n += 1
    print(f"::notice title=Exam crops::{n}/{len(spec)} uploaded", flush=True)


def cmd_exam_crops_check(match):
    """Why a question picture does not show (10/12/2026): the stored files, the image line of each exercise, and a
    signed URL of each fetched like the site does."""
    import urllib.request
    sb = db()
    course = find_course(sb, match)
    pre = f"{course['user_id']}/materials/{course['id']}/exq"
    files = [f["name"] for f in sb.storage.from_(BUCKET).list(pre)]
    print("files:", pre[37:], len(files), files[:3], flush=True)
    rows = sb.table("exercises").select("id, question_md, user_id").eq("course_id", course["id"]).like("question_md", "%study:%").execute().data
    for r in rows:
        m = re.search(r"\]\(study:([^)\s]+)\)", r["question_md"])
        path = m.group(1) if m else None
        st = "-"
        if path:
            try:
                u = sb.storage.from_(BUCKET).create_signed_url(f"{r['user_id']}/{path}", 600)
                u = u.get("signedURL") or u.get("signedUrl")
                st = urllib.request.urlopen(u, timeout=20).status
            except Exception as e:  # noqa: BLE001
                st = str(e)[:120]
        print(r["id"][:8], path and path[:60], "owner==course" if r["user_id"] == course["user_id"] else "OWNER DIFFERS", path and path[-20:], st, flush=True)


def cmd_materials(match, title_rx, out_dir):
    """Downloads a course's files whose title matches (e.g. a practice booklet) into out_dir, with a list."""
    sb = db()
    course = find_course(sb, match)
    rx = re.compile(title_rx, re.I)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = sb.table("materials").select("title, storage_path, created_at").eq("course_id", course["id"]).order("created_at").execute().data
    listing = []
    for m in rows:
        listing.append(f"{m['created_at'][:16]} | {m['title']} | {m['storage_path'][:12]}")
        if rx.search(m["title"] or "") and not m["storage_path"].startswith("drive:"):
            try:
                (out / Path(m["storage_path"]).name).write_bytes(sb.storage.from_(BUCKET).download(m["storage_path"]))
            except Exception as e:  # noqa: BLE001
                listing.append(f"   download failed: {e}")
    lessons = sb.table("lessons").select("id, kind, number, title, status, chapter_md, summary_md").eq("course_id", course["id"]).order("created_at").execute().data
    # Every ready lesson's text and exercises, and the course sheets - for a sheet Claude writes from the whole course.
    (out / "lessons").mkdir(exist_ok=True)
    for l in lessons:
        if l["status"] != "ready":
            continue
        ex = sb.table("exercises").select("title, question_md, solution_md").eq("lesson_id", l["id"]).order("ord").execute().data
        body = (l.get("chapter_md") or "") + ("\n\n# תקציר\n" + l["summary_md"] if l.get("summary_md") and l["summary_md"] != l.get("chapter_md") else "")
        body += "".join(f"\n\n# תרגיל: {x['title']}\n{x['question_md']}\n## פתרון\n{x.get('solution_md') or ''}" for x in ex)
        (out / "lessons" / f"{l['kind']}_{l.get('number') or 0}_{l['id'][:8]}.md").write_text(body, encoding="utf-8")
    for name in ("formula_sheet.md", "formula_notes.json"):
        try:
            (out / name).write_bytes(sb.storage.from_(BUCKET).download(f"{course['user_id']}/materials/{course['id']}/{name}"))
        except Exception:  # noqa: BLE001
            pass
    # Every exercise of the course (from lessons and from files), to check and rewrite (hub.py exercises).
    mats = {m["id"]: m["title"] for m in sb.table("materials").select("id, title").eq("course_id", course["id"]).execute().data}
    by_lesson = {l["id"]: f"{l['kind']} {l.get('number') or 0}" for l in lessons}
    ex_all = (sb.table("exercises").select("id, lesson_id, material_id, source, ord, title, question_md, solution_md, topic, "
                                           "exam_style, uncertain, done_at").eq("course_id", course["id"]).order("ord").execute().data)
    for x in ex_all:
        x["lesson"] = by_lesson.get(x.pop("lesson_id") or "", "")
        x["material"] = mats.get(x.pop("material_id") or "", "")
    (out / "exercises.json").write_text(json.dumps(ex_all, ensure_ascii=False, indent=1), encoding="utf-8")
    for l in lessons:
        l.pop("chapter_md", None), l.pop("summary_md", None)
    (out / "course.json").write_text(json.dumps({"course": course, "files": listing, "lessons": lessons}, ensure_ascii=False,
                                                indent=1, default=str), encoding="utf-8")


def cmd_ping():
    """Is Gemini answering right now? One tiny call per model and key (no retries)."""
    from google import genai
    for k, key in enumerate(author._keys()):
        client = genai.Client(api_key=key)
        for model in author._models():
            t = time.time()
            try:
                r = client.models.generate_content(model=model, contents="ענה במילה אחת: שלום")
                res = f"OK {(r.text or '').strip()[:20]}"
            except Exception as e:  # noqa: BLE001
                res = f"FAIL {str(e)[:160]}"
            print(f"::notice title=Ping key{k + 1} {model}::{res} ({time.time() - t:.1f}s)", flush=True)


def cmd_stuck():
    """Every lesson that is not ready: course, kind/number/title, status, progress, error, last update."""
    sb = db()
    names = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").execute().data}
    rows = (sb.table("lessons").select("id, course_id, kind, number, title, status, progress, error, updated_at, source_url")
            .neq("status", "ready").order("updated_at").execute().data)
    for r in rows[:45]:
        print(f"::notice title=Stuck {r['id'][:8]}::{names.get(r['course_id'], '')} | {r['kind']} {r.get('number') or ''} "
              f"{(r.get('title') or '')[:60]} | {r['status']} | {(r.get('progress') or '')[:80]} | "
              f"{(r.get('error') or '')[:160]} | {r['updated_at'][:16]} | {(r.get('source_url') or '')[:40]}".replace("\n", " "),
              flush=True)


def cmd_archive(match):
    """Hides courses whose name matches (archived = true). Nothing is deleted; un-archive from the courses page."""
    sb = db()
    rx = re.compile(match, re.I)
    hit = [c for c in sb.table("courses").select("id, name").eq("archived", False).execute().data if rx.search(c["name"] or "")]
    for c in hit:
        sb.table("courses").update({"archived": True}).eq("id", c["id"]).execute()
    print(f"::notice title=Archived::{'; '.join(c['name'] for c in hit) or 'nothing matched'}", flush=True)


def cmd_summaries(out_dir):
    """Timetable + each course's grade / exam / formula-sheet summary (facts.py) -> summaries.json, for a picture."""
    sb = db()
    courses = sb.table("courses").select("id, name, user_id, kind, exam_type, grade_weights").eq("archived", False).execute().data
    slots = sb.table("schedule_slots").select("course_id, title, kind, weekday, start_time, end_time").execute().data
    for c in courses:
        try:
            c["summary"] = json.loads(sb.storage.from_(BUCKET).download(
                f"{c['user_id']}/materials/{c['id']}/facts_merged.json").decode()).get("summary") or {}
        except Exception:  # noqa: BLE001
            c["summary"] = {}
        c.pop("user_id", None)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "summaries.json").write_text(json.dumps({"courses": courses, "slots": slots}, ensure_ascii=False, indent=1),
                                                  encoding="utf-8")


def cmd_entry_dump(match, experiment, out_dir):
    """The lab entry-quiz questions of one experiment (questions.source set) -> entry.json (his request 18/11/2026: a list)."""
    sb = db()
    course = find_course(sb, match)
    rows = (sb.table("questions").select("question, options, correct, explanation, source, topic, created_at")
            .eq("course_id", course["id"]).eq("experiment", int(experiment)).not_.is_("source", "null").order("created_at").execute().data)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "entry.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"::notice title=Entry dump::{course['name']} experiment {experiment}: {len(rows)}", flush=True)


def cmd_outline(out_dir):
    """Every lesson of every active course (kind, number, date, title, topics, full chapter) -> outline.json: to check that
    lecture N and practice N really cover the same topics (his question 11/11/2026)."""
    sb = db()
    courses = sb.table("courses").select("id, name").eq("archived", False).execute().data
    out = []
    for c in courses:
        rows = (sb.table("lessons").select("id, kind, number, title, status, topics, chapter_md, summary_md, progress, created_at, read_at, slide_count, transcript")
                .eq("course_id", c["id"]).order("created_at").execute().data)
        for r in rows:  # how much of the lesson reached the chapter (his question 22/11/2026): sizes only, not the transcript
            tr = r.pop("transcript") or ""
            r["transcript_chars"] = len(tr)
            r["transcript_snapshots"] = tr.count("===== שקף")
        out.append({"course": c["name"], "id": c["id"], "lessons": rows})
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "outline.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_prepend(match, kind, number, path):
    """Adds a short note at the top of a lesson's chapter (e.g. "do this practice after lecture N", 11/11/2026). Adds
    only: the chapter itself is not changed, and a note already there (same first line) is not added twice."""
    sb = db()
    course = find_course(sb, match)
    note = Path(path).read_text(encoding="utf-8").strip()
    for les in sb.table("lessons").select("id, chapter_md").eq("course_id", course["id"]).eq("kind", kind) \
            .eq("number", int(number)).execute().data:
        md = les["chapter_md"] or ""
        if note.splitlines()[0] in md:
            print(f"::notice title=Note::{kind} {number}: already there", flush=True)
            continue
        sb.table("lessons").update({"chapter_md": note + "\n\n" + md}).eq("id", les["id"]).execute()
        print(f"::notice title=Note::{kind} {number}: added", flush=True)



SLIDE_REF = re.compile(r"(!\[[^\]]*\]\(slide:)(\d+)\)")


def carry_slides(sb, src, into, md):
    """A merged part's chapter points at ITS OWN snapshots (slide:N); the lesson it joins has other ones under the same
    numbers (his remark 22/11/2026: the board text and the picture did not match). Its snapshots are copied after the
    joining lesson's ones (N -> count + N) and the references follow."""
    used = sorted({int(m.group(2)) for m in SLIDE_REF.finditer(md)})
    if not used:
        return md
    store = sb.storage.from_(BUCKET)
    base = into.get("slide_count") or 0
    for n in used:
        try:
            store.copy(f"{src['user_id']}/lessons/{src['id']}/slide_{n:03d}.webp",
                       f"{into['user_id']}/lessons/{into['id']}/slide_{base + n:03d}.webp")
        except Exception as e:  # noqa: BLE001 - a snapshot already gone: its reference shows nothing either way
            print(f"::warning title=Merge slides::{src['id'][:8]} slide {n}: {str(e)[:120]}", flush=True)
    into["slide_count"] = base + max(used)
    sb.table("lessons").update({"slide_count": into["slide_count"]}).eq("id", into["id"]).execute()
    return SLIDE_REF.sub(lambda m: f"{m.group(1)}{base + int(m.group(2))})", md)


def cmd_merge_repair():
    """Lessons merged before carry_slides existed: each merged part's section in the joined chapter still points at
    the part's own snapshot numbers. Copies them over and renumbers that section (once: a marker file per part)."""
    sb = db()
    parts = sb.table("lessons").select("id, user_id, course_id, title, chapter_md, slide_count").like("title", "📦 (שולב ב%") \
        .execute().data
    for src in parts:
        store = sb.storage.from_(BUCKET)
        mark = f"{src['user_id']}/lessons/{src['id']}/slides_carried"
        if any(f.get("name") == "slides_carried" for f in store.list(f"{src['user_id']}/lessons/{src['id']}", {"limit": 1000})):
            continue
        head = re.sub(r"^.*?·\s*", "", re.sub(r"^📦 \(שולב ב.*?\) ", "", src["title"]))
        tag = f"---\n\n# {head}\n\n"
        rows = sb.table("lessons").select("id, user_id, title, chapter_md, slide_count").eq("course_id", src["course_id"]) \
            .neq("id", src["id"]).execute().data
        into = next((r for r in rows if tag in (r.get("chapter_md") or "")), None)
        if not into:
            print(f"::warning title=Merge repair::{src['title'][:60]}: joined lesson not found", flush=True)
            continue
        md = into["chapter_md"]
        i = md.index(tag) + len(tag)
        j = md.find("\n---\n\n# ", i)
        j = len(md) if j < 0 else j
        part = carry_slides(sb, src, into, md[i:j])
        sb.table("lessons").update({"chapter_md": md[:i] + part + md[j:]}).eq("id", into["id"]).execute()
        store.upload(mark, b"1", {"content-type": "text/plain", "upsert": "true"})
        print(f"::notice title=Merge repair::{into['title'][:50]} <- {head[:40]}: snapshots renumbered", flush=True)



def cmd_drop_lesson(lesson_id):
    if "," in lesson_id:  # several (24/11/2026: duplicates he approved removing in all courses)
        for one in lesson_id.split(","):
            cmd_drop_lesson(one.strip())
        return
    """Removes one duplicate lesson (his approval, e.g. Java "lecture 6" = practice 6 again, 22/11/2026): its questions,
    exercises and the lesson row. Only a lesson whose title / transcript duplicate another lesson of the course."""
    sb = db()
    force = lesson_id.endswith("!")  # he confirmed this one by name (22/11/2026: Java "lecture 6")
    lesson_id = lesson_id.rstrip("!")
    l = sb.table("lessons").select("id, course_id, title, transcript").eq("id", lesson_id).execute().data
    if not l:
        print("::warning title=Drop::no such lesson", flush=True)
        return
    l = l[0]
    twins = [x for x in sb.table("lessons").select("id, transcript").eq("course_id", l["course_id"]).neq("id", l["id"]).execute().data
             if (x.get("transcript") or "")[:3000] == (l.get("transcript") or "")[:3000] and x.get("transcript")]
    if not twins and not force:
        print("::warning title=Drop::not a duplicate - kept", flush=True)
        return
    for t in ("questions", "exercises"):
        sb.table(t).delete().eq("lesson_id", l["id"]).execute()
    sb.table("lessons").delete().eq("id", l["id"]).execute()
    print(f"::notice title=Drop::{(l.get('title') or l['id'][:8])[:60]} removed{(' (duplicate of ' + twins[0]['id'][:8] + ')') if twins else ''}", flush=True)


def cmd_latex_repair():
    """Every chapter, summary, exercise and quiz question: broken LaTeX escapes fixed in place (author.clean_latex;
    his screenshots 22/11/2026). Only rows that change are written."""
    sb = db()
    plan = {"lessons": ("chapter_md", "summary_md"), "exercises": ("question_md", "solution_md"),
            "questions": ("question", "explanation", "options")}
    for table, cols in plan.items():
        fixed, start = 0, 0
        while True:
            rows = sb.table(table).select("id, " + ", ".join(cols)).order("id").range(start, start + 499).execute().data
            for r in rows:
                upd = {c: author.clean_tree(r[c]) for c in cols if r.get(c) and author.clean_tree(r[c]) != r[c]}
                if upd:
                    sb.table(table).update(upd).eq("id", r["id"]).execute()
                    fixed += 1
            if len(rows) < 500:
                break
            start += 500
        print(f"::notice title=LaTeX::{table}: {fixed} rows fixed", flush=True)


def cmd_pack(match, out_dir):
    """Offline copy of one course (Supabase block 12-22/12/2026): every ready lesson in study order with chapter, quiz,
    exercises and video link, the week sets with their exercises, the slides the chapters show and the formula sheet
    -> pack.json + slides/<lesson>/ + sheet files. Read-only."""
    import weekset
    sb = db()
    c = find_course(sb, match)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ls = [l for l in sb.table("lessons").select("id, kind, number, title, status, chapter_md, created_at, source_url")
          .eq("course_id", c["id"]).execute().data
          if l["status"] == "ready" and (l.get("chapter_md") or "").strip() and not (l.get("title") or "").startswith("📦")]
    media = sb.table("lesson_media").select("lesson_ids, storage_path, created_at").eq("course_id", c["id"]) \
        .eq("kind", "video").eq("status", "ready").order("created_at").execute().data
    store = sb.storage.from_(BUCKET)
    for l in ls:
        l["questions"] = sb.table("questions").select("question, options, correct, explanation, created_at") \
            .eq("lesson_id", l["id"]).order("created_at").execute().data
        l["exercises"] = sb.table("exercises").select("id, title, question_md, solution_md").eq("lesson_id", l["id"]).execute().data
        l["videos"] = [m["storage_path"] for m in media if l["id"] in (m.get("lesson_ids") or []) and m.get("storage_path")]
        for n in sorted({int(x) for x in re.findall(r"\(slide:(\d+)\)", l["chapter_md"])}):
            f = out / "slides" / l["id"] / f"slide_{n:03d}.webp"
            f.parent.mkdir(parents=True, exist_ok=True)
            try:
                f.write_bytes(store.download(f"{c['user_id']}/lessons/{l['id']}/slide_{n:03d}.webp"))
            except Exception:  # noqa: BLE001 - a missing frame stays a caption
                pass
    weeks = weekset.load(sb, c).get("weeks", {})
    ids = {i for w in weeks.values() for i in w.get("practice", [])} | {e["id"] for w in weeks.values() for e in w.get("exam", [])}
    ex = {}
    for chunk in [list(ids)[i:i + 100] for i in range(0, len(ids), 100)]:
        for x in sb.table("exercises").select("id, title, question_md, solution_md").in_("id", chunk).execute().data:
            ex[x["id"]] = x
    for name in ("formula_sheet.pdf", "formula_sheet.md"):
        try:
            (out / name).write_bytes(store.download(f"{c['user_id']}/materials/{c['id']}/{name}"))
        except Exception:  # noqa: BLE001 - no sheet for this course
            pass
    sheets = []
    for m in sb.table("materials").select("title, kind, storage_path, mime").eq("course_id", c["id"]).execute().data:
        if "נוסחא" in (m.get("title") or "") and (m.get("mime") or "").endswith("pdf") and not m["storage_path"].startswith("drive:"):
            try:
                fn = f"sheet_{len(sheets) + 1}.pdf"
                (out / fn).write_bytes(store.download(m["storage_path"]))
                sheets.append({"title": m["title"], "file": fn})
            except Exception:  # noqa: BLE001
                pass
    (out / "pack.json").write_text(json.dumps({"course": {"id": c["id"], "name": c["name"]}, "lessons": ls, "weeks": weeks,
                                               "week_exercises": ex, "sheets": sheets}, ensure_ascii=False, default=str), encoding="utf-8")


def cmd_drills_dump(match, out_dir):
    """Completion lessons of a course with their quiz and exercises -> drills.json (for a render check)."""
    sb = db()
    course = find_course(sb, match)
    ls = sb.table("lessons").select("id, title, chapter_md").eq("course_id", course["id"]).like("title", "🔁%").execute().data
    for l in ls:
        l["questions"] = sb.table("questions").select("id, question, options, correct, explanation").eq("lesson_id", l["id"]).execute().data
        l["exercises"] = sb.table("exercises").select("id, question_md, solution_md").eq("lesson_id", l["id"]).execute().data
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "drills.json").write_text(json.dumps(ls, ensure_ascii=False), encoding="utf-8")


def cmd_export(out_dir):
    """One Markdown file per course with every ready chapter in study order (lectures, practices, completions) - for a
    Claude Project he uses to ask about exercises (23/11/2026). Board images become their description (no picture)."""
    sb = db()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rank = {"lecture": 0, "practice": 1, "other": 2, "lab": 3, "web": 4}
    for c in sb.table("courses").select("id, name").eq("archived", False).execute().data:
        ls = [l for l in sb.table("lessons").select("kind, number, title, chapter_md, created_at").eq("course_id", c["id"])
              .eq("status", "ready").execute().data if (l.get("chapter_md") or "").strip() and not (l.get("title") or "").startswith("📦")]
        if not ls:
            continue
        ls.sort(key=lambda l: (l.get("number") or 99, rank.get(l["kind"], 9), l["created_at"]))
        name = {"lecture": "הרצאה", "practice": "תרגול", "lab": "מעבדה"}
        parts = [f"# {c['name']} - כל חומר הלימוד\n"]
        for l in ls:
            head = l["title"] if l["kind"] in ("other", "web") else f"{name.get(l['kind'], '')} {l.get('number') or ''} {l.get('title') or ''}"
            md = re.sub(r"!\[([^\]]*)\]\(slide:\d+\)", r"[תמונה מהלוח: \1]", l["chapter_md"])
            parts.append(f"\n\n# {head.strip()}\n\n{md}")
        safe = re.sub(r"[^\w\u0590-\u05FF -]", "", c["name"]).strip()[:60] or c["id"][:8]
        (out / f"{safe}.md").write_text("".join(parts), encoding="utf-8")


def cmd_course_dump(match, out_dir):
    """Everything about one course for a check: lessons (+ chapter), questions (answered or not), exercises (week, source,
    done) -> course.json."""
    sb = db()
    c = find_course(sb, match)
    ls = sb.table("lessons").select("id, kind, number, title, status, chapter_md, read_at, created_at, source_path, source_url").eq("course_id", c["id"]).execute().data
    qs = sb.table("questions").select("id, lesson_id, question, options, explanation, created_at, source").eq("course_id", c["id"]).execute().data
    ids = [q["id"] for q in qs]
    ans = set()
    for i in range(0, len(ids), 200):
        ans |= {a["question_id"] for a in sb.table("attempts").select("question_id").in_("question_id", ids[i:i + 200]).execute().data}
    for q in qs:
        q["answered"] = q["id"] in ans
    ex = sb.table("exercises").select("*").eq("course_id", c["id"]).execute().data
    mats = sb.table("materials").select("id, title, kind").eq("course_id", c["id"]).execute().data
    try:
        src = sb.storage.from_(BUCKET).list(f"{c['user_id']}/sources/{c['id']}", {"limit": 200})
    except Exception:  # noqa: BLE001
        src = []
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "course.json").write_text(json.dumps({"course": c, "lessons": ls, "questions": qs, "exercises": ex, "materials": mats, "sources": src},
                                                          ensure_ascii=False, default=str), encoding="utf-8")


def cmd_set_fields(path):
    """Writes text fields Claude repaired and checked with the site's own renderer (web/fix-math.mjs):
    JSON [{table, id, field, value}] - lessons chapter/summary, questions text/options/explanation, exercises text."""
    sb = db()
    n = 0
    for f in json.loads(Path(path).read_text(encoding="utf-8")):
        ok = {"lessons": ("chapter_md", "summary_md"), "questions": ("question", "options", "explanation"),
              "exercises": ("question_md", "solution_md", "uncertain")}
        if f["field"] in ok.get(f["table"], ()):
            sb.table(f["table"]).update({f["field"]: f["value"]}).eq("id", f["id"]).execute()
            n += 1
    print(f"::notice title=Set fields::{n} written", flush=True)

def cmd_reorder(match, path):
    """Renumbers lessons so that practice N follows lecture N (his request 11/11/2026). JSON list, run in order:
    {"from": "practice 2", "to": "other 2", "title": "..."} moves a lesson (refused if the target exists);
    {"strip": "practice 1"} removes a "🧭" note added on top of the chapter. Nothing is deleted."""
    sb = db()
    course = find_course(sb, match)

    def one(spec):
        kind, number = spec.split()
        rows = sb.table("lessons").select("id, chapter_md, title").eq("course_id", course["id"]).eq("kind", kind) \
            .eq("number", int(number)).execute().data
        return rows

    for op in json.loads(Path(path).read_text(encoding="utf-8")):
        if op.get("merge"):  # {"merge": [id, id], "into": id, "title": "..."} - parts become ONE lesson (21/11/2026)
            into = sb.table("lessons").select("id, user_id, title, chapter_md, summary_md, slide_count").eq("id", op["into"]).single().execute().data
            md, summ = [into["chapter_md"] or ""], [into.get("summary_md") or ""]
            # a study session's title is "מפגש N · date · topic": its heading is the topic alone (04/12/2026)
            topic = lambda t: re.sub(r"^(מפגש \d+ · [\d/]+ · |.*?·\s*)", "", t or "")
            if op.get("number"):  # sessions joined into a later one: every part, the first too, under its own heading
                md[0] = f"# {topic(into['title'])}\n\n{md[0]}"
            for sid in op["merge"]:
                src = sb.table("lessons").select("id, user_id, title, chapter_md, summary_md, slide_count").eq("id", sid).single().execute().data
                head = topic(src["title"])
                md.append(f"---\n\n# {head}\n\n{carry_slides(sb, src, into, src['chapter_md'] or '')}")
                if src.get("summary_md"):
                    summ.append(f"---\n\n### {head}\n\n{src['summary_md']}")
                sb.table("exercises").update({"lesson_id": into["id"]}).eq("lesson_id", sid).execute()
                sb.table("questions").update({"lesson_id": into["id"]}).eq("lesson_id", sid).execute()
                sb.table("lessons").update({"kind": "other", "number": None,
                                            "title": f"📦 (שולב ב{op.get('title') or into['title']}) {src['title']}"}).eq("id", sid).execute()
            sb.table("lessons").update({"chapter_md": "\n\n".join(md), "summary_md": "\n\n".join(x for x in summ if x),
                                        "title": op.get("title") or into["title"],
                                        **({"number": op["number"]} if op.get("number") else {})}).eq("id", into["id"]).execute()
            if op.get("weeks"):  # {"weeks": [3, 4, 5]}: their exercise lists become week "number" (sessions he moved)
                import weekset
                data = weekset.load(sb, course)
                weeks = data.setdefault("weeks", {})
                joined = {"practice": [], "exam": [], "manual": True}
                for w in op["weeks"]:
                    part = weeks.pop(str(w), None) or {}
                    for k in ("practice", "exam"):
                        joined[k] += [i for i in part.get(k, []) if i not in joined[k]]
                weeks[str(op["number"])] = joined
                sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/week_sets.json",
                                                json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                                {"content-type": "application/json", "upsert": "true", "cache-control": "0"})
                print(f"::notice title=Merge::weeks {op['weeks']} -> {op['number']}: {len(joined['practice'])}+{len(joined['exam'])}", flush=True)
            print(f"::notice title=Merge::{len(op['merge'])} parts -> {op.get('title') or into['title']}", flush=True)
            continue
        if op.get("unmerge"):  # {"unmerge": id, "from": id, "kind", "number", "title"} - undo a wrong merge (01/12/2026)
            src = sb.table("lessons").select("id, title, created_at").eq("id", op["unmerge"]).single().execute().data
            into = sb.table("lessons").select("id, chapter_md, summary_md").eq("id", op["from"]).single().execute().data
            head = re.sub(r"^.*?·\s*", "", re.sub(r"^📦 \(שולב ב.*?\) ", "", src["title"] or ""))
            cut = {}
            for col, mark in (("chapter_md", f"---\n\n# {head}\n\n"), ("summary_md", f"---\n\n### {head}\n\n")):
                t = into.get(col) or ""
                i = t.find(mark)
                if i >= 0:
                    j = t.find("\n\n---\n\n#", i + len(mark))
                    cut[col] = (t[:i] + (t[j + 2:] if j >= 0 else "")).rstrip() + "\n"
            if cut:
                sb.table("lessons").update(cut).eq("id", into["id"]).execute()
            for t in ("exercises", "questions"):
                sb.table(t).update({"lesson_id": src["id"]}).eq("lesson_id", into["id"]).gte("created_at", src["created_at"]).execute()
            sb.table("lessons").update({"kind": op["kind"], "number": op.get("number"), "title": op["title"]}).eq("id", src["id"]).execute()
            print(f"::notice title=Unmerge::{op['title']} is its own lesson again ({', '.join(cut) or 'no text to cut'})", flush=True)
            continue
        if op.get("strip"):
            for r in one(op["strip"]):
                md = r["chapter_md"] or ""
                if md.startswith("> 🧭"):
                    md = md.split("\n\n", 1)[1] if "\n\n" in md else ""
                    sb.table("lessons").update({"chapter_md": md}).eq("id", r["id"]).execute()
                    print(f"::notice title=Reorder::{op['strip']}: note removed", flush=True)
            continue
        src, dst = one(op["from"]), one(op["to"])
        if len(src) != 1 or (dst and not op.get("part")):  # "part": true = another part of the same practice (20/11)
            print(f"::warning title=Reorder::{op['from']} -> {op['to']}: {len(src)} source, {len(dst)} target - skipped", flush=True)
            continue
        kind, number = op["to"].split()
        md = src[0]["chapter_md"] or ""
        if md.startswith("> 🧭") and "\n\n" in md:
            md = md.split("\n\n", 1)[1]
        sb.table("lessons").update({"kind": kind, "number": int(number), "title": op.get("title") or src[0]["title"],
                                    "chapter_md": md}).eq("id", src[0]["id"]).execute()
        print(f"::notice title=Reorder::{op['from']} -> {op['to']}: {op.get('title') or src[0]['title']}", flush=True)


LAB_NOTE = "<!-- lab booklet -->"


def cmd_lab_lessons(match):
    """One lesson per lab experiment (kind lab, number N), written from the experiment booklet in the course files
    (+ his and his partner's summary reports of that experiment): the lab chapter (goal, theory, prelab answers,
    procedure, a 3-5 minute board explanation, examiner questions) and then a video and a podcast (auto_studio).
    His request 11/11/2026. Existing experiment lessons are left as they are; new ones go to the queue."""
    import practical
    sb = db()
    course = find_course(sb, match)
    mats = sb.table("materials").select("title, storage_path, created_at").eq("course_id", course["id"]).order("created_at").execute().data
    booklet, reports = {}, {}
    for m in mats:
        t = m["title"] or ""
        if m["storage_path"].startswith("drive:") or not t.lower().endswith(".docx"):
            continue
        b = re.match(r"ניסוי\s*(\d+)", t)
        r = re.search(r"(?:דוח|ניסוי)\D{0,12}?(\d+)", t) if re.search(r"דוח|יהונתן|שיראל|שלי", t) else None
        if b and not re.search(r"דוח|יהונתן|שיראל|שלי", t):
            n = int(b.group(1))
            better = re.search(r"מתוקן|תיקון|תשפז", t)
            if n not in booklet or better or not re.search(r"מתוקן|תיקון|תשפז", booklet[n]["title"]):
                booklet[n] = m
        elif r:
            reports.setdefault(int(r.group(1)), []).append(m)
    have = {l["number"] for l in sb.table("lessons").select("number").eq("course_id", course["id"]).eq("kind", "lab").execute().data}
    for n in sorted(set(booklet) | set(reports)):
        if n in have:
            print(f"::notice title=Lab::experiment {n}: already a lesson", flush=True)
            continue
        parts = []
        for m in ([booklet[n]] if n in booklet else []) + reports.get(n, []):
            try:
                text = practical.docx_text(sb.storage.from_(BUCKET).download(m["storage_path"]))
            except Exception as e:  # noqa: BLE001
                print(f"::warning title=Lab::{m['title']}: {e}", flush=True)
                continue
            kind = "חוברת הניסוי" if m is booklet.get(n) else "דוח מסכם (של הסטודנט או של השותפה משנה שעברה)"
            parts.append(f"===== {kind}: {m['title']} =====\n{text}")
        if not parts:
            continue
        transcript = LAB_NOTE + "\n" + "\n\n".join(parts)
        sb.table("lessons").insert({"user_id": course["user_id"], "course_id": course["id"], "kind": "lab", "number": n,
                                    "transcript": transcript[:200000], "status": "queued",
                                    "progress": "בתור – פרק ניסוי, ואחריו סרטון ופודקאסט"}).execute()
        print(f"::notice title=Lab::experiment {n}: queued ({', '.join(m['title'] for m in ([booklet[n]] if n in booklet else []) + reports.get(n, []))})", flush=True)


def cmd_requeue(match, kind, number):
    """A failed lesson back to the queue (the same as his "לנסות שוב" button)."""
    sb = db()
    course = find_course(sb, match)
    for l in sb.table("lessons").select("id, status").eq("course_id", course["id"]).eq("kind", kind).eq("number", int(number)).execute().data:
        if l["status"] == "error":
            sb.table("lessons").update({"status": "queued", "error": None, "progress": "חזר לתור"}).eq("id", l["id"]).execute()
            print(f"::notice title=Requeued::{kind} {number} {l['id']}", flush=True)


def cmd_weeksets_dump(out_dir):
    """Every active course's week sets (weekset.py) with the full text of the chosen exercises -> weeksets.json, so
    Claude can check the solutions in a session (the weekly core task). Small: rows and one JSON per course."""
    import weekset
    sb = db()
    out = []
    for c in sb.table("courses").select("id, name, user_id, kind").eq("archived", False).execute().data:
        sets = weekset.load(sb, c).get("weeks", {})
        if not sets:
            continue
        ids = {i for w in sets.values() for i in w.get("practice", [])} | {e["id"] for w in sets.values() for e in w.get("exam", [])}
        ex = {}
        for chunk in [list(ids)[i:i + 100] for i in range(0, len(ids), 100)]:
            for x in sb.table("exercises").select("id, title, question_md, solution_md, material_id, lesson_id").in_("id", chunk).execute().data:
                ex[x["id"]] = x
        out.append({"course": c["name"], "id": c["id"], "weeks": sets, "exercises": ex})
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "weeksets.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


CALC = re.compile(r"\$|\\\(|\\\[|\d+\s*[=×*/^]\s*\d")  # a calculation question (notify.py / web lib/review.ts)


def cmd_course_check(match):
    """Is every lesson of the course ready for the week? Per lecture / practice: status, full chapter + condensed,
    quiz, exercises, video / podcast (lectures). Read-only; nothing downloaded."""
    sb = db()
    course = find_course(sb, match)
    les = sb.table("lessons").select("id, kind, number, title, status, chapter_md, summary_md").eq("course_id", course["id"]).execute().data
    media = sb.table("lesson_media").select("kind, status, lesson_ids").eq("course_id", course["id"]).execute().data
    for l in sorted(les, key=lambda l: (l.get("number") or 99, l["kind"])):
        if l["kind"] not in ("lecture", "practice") and not (l["kind"] == "other" and l.get("number")
                                                          and not (l.get("title") or "").startswith("📦")):
            continue  # lectures, practices and numbered sessions (random signals Thursdays, self-study)
        qrows = sb.table("questions").select("question, options").eq("lesson_id", l["id"]).execute().data
        q = f"{len(qrows)}(הבנה {sum(not any(CALC.search(t or '') for t in [r['question'], *(r.get('options') or [])]) for r in qrows)})"
        ex = sb.table("exercises").select("id", count="exact").eq("lesson_id", l["id"]).execute().count
        m = {k: sorted({x["status"] for x in media if l["id"] in (x.get("lesson_ids") or []) and x["kind"] == k}) for k in ("video", "podcast")}
        ch, su = l.get("chapter_md") or "", l.get("summary_md") or ""
        print(f"::notice title=Check {l['kind']} {l.get('number')}::{(l.get('title') or '')[:30]} | {l['status']} | full={len(ch) if ch != su else 0} "
              f"condensed={len(su)} | quiz={q} | ex={ex} | video={m['video']} podcast={m['podcast']}", flush=True)


def cmd_flat():  # noqa: D401
    """Every ready lesson whose chapter is squashed onto a few lines (author.is_flat) - to write again."""
    sb = db()
    names = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").execute().data}
    rows = sb.table("lessons").select("id, course_id, kind, number, chapter_md").eq("status", "ready").execute().data
    flat = [r for r in rows if author.is_flat(r.get("chapter_md"))]
    print(f"::notice title=Flat::{len(flat)} squashed chapters: " + "; ".join(
        f"{r['id']} {names.get(r['course_id'], '')} {r['kind']} {r.get('number') or ''}" for r in flat)[:3500], flush=True)


def cmd_inspect(match, kind, number):
    """Diagnostics for a lesson's text (no content printed beyond a short sample): line breaks, odd separators."""
    sb = db()
    course = find_course(sb, match)
    for l in (sb.table("lessons").select("id, title, status, author, chapter_md, summary_md, transcript, error, progress, updated_at, source_url").eq("course_id", course["id"])
              .eq("kind", kind).eq("number", int(number)).execute().data):
        for f in ("chapter_md", "summary_md"):
            t = l.get(f) or ""
            print(f"::notice title=Inspect {l['id']} {f}::len={len(t)} lf={t.count(chr(10))} cr={t.count(chr(13))} "
                  f"u2028={t.count(chr(0x2028))} u2029={t.count(chr(0x2029))} lit_bs_n={t.count(chr(92) + 'n')} "
                  f"author={l.get('author')} status={l['status']} updated={l.get('updated_at')} error={(l.get('error') or '')[:200]!r} "
                  f"progress={(l.get('progress') or '')[:80]!r} transcript={(l.get('transcript') or '')[:60]!r} "
                  f"sample={t[:160]!r} source={l.get('source_url')!r}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("process"); p.add_argument("lesson_id"); p.add_argument("--no-author", action="store_true")
    p = sub.add_parser("rewrite"); p.add_argument("lesson_id")
    sub.add_parser("queued")
    sub.add_parser("merge-repair")
    sub.add_parser("latex-repair")
    sub.add_parser("set-fields").add_argument("path")
    sub.add_parser("drop-lesson").add_argument("lesson_id")
    p = sub.add_parser("fetch"); p.add_argument("lesson_id"); p.add_argument("out_dir")
    p = sub.add_parser("publish"); p.add_argument("lesson_id"); p.add_argument("chapter_json")
    p = sub.add_parser("add"); p.add_argument("course"); p.add_argument("kind"); p.add_argument("number")
    p.add_argument("title"); p.add_argument("chapter_json")
    p = sub.add_parser("sheet"); p.add_argument("course"); p.add_argument("md")
    p = sub.add_parser("exercises"); p.add_argument("course"); p.add_argument("fixes_json")
    p = sub.add_parser("assignments"); p.add_argument("course"); p.add_argument("path")
    p = sub.add_parser("entry-dump"); p.add_argument("course"); p.add_argument("experiment"); p.add_argument("out_dir")
    p = sub.add_parser("quiz-code"); p.add_argument("course"); p.add_argument("--apply", action="store_true")
    p = sub.add_parser("quiz-add"); p.add_argument("course"); p.add_argument("kind"); p.add_argument("number"); p.add_argument("path")
    p = sub.add_parser("drive"); p.add_argument("course"); p.add_argument("files_json")
    p = sub.add_parser("core"); p.add_argument("course"); p.add_argument("core_json")
    p = sub.add_parser("drivefiles"); p.add_argument("ids"); p.add_argument("out_dir")
    p = sub.add_parser("tidy"); p.add_argument("course")
    p = sub.add_parser("tidy-redo"); p.add_argument("course")
    p = sub.add_parser("forecast"); p.add_argument("course"); p.add_argument("json_path")
    p = sub.add_parser("course-set"); p.add_argument("course"); p.add_argument("json_path")
    p = sub.add_parser("where"); p.add_argument("course"); p.add_argument("--again", action="store_true")
    p = sub.add_parser("task"); p.add_argument("course"); p.add_argument("title"); p.add_argument("due")
    sub.add_parser("flat")
    sub.add_parser("stuck")
    sub.add_parser("ping")
    p = sub.add_parser("sync-undo"); p.add_argument("start"); p.add_argument("end")
    sub.add_parser("done-report")
    p = sub.add_parser("sync-done"); p.add_argument("skip", nargs="?", default="")
    p = sub.add_parser("retitle"); p.add_argument("match"); p.add_argument("kind"); p.add_argument("number"); p.add_argument("title")
    sub.add_parser("tts")
    sub.add_parser("studio-retry")
    p = sub.add_parser("media-get"); p.add_argument("out_dir")
    p = sub.add_parser("studio-new"); p.add_argument("course"); p.add_argument("number"); p.add_argument("kind")
    p = sub.add_parser("studio-ids"); p.add_argument("ids")
    p = sub.add_parser("studio-backfill"); p.add_argument("course")
    p = sub.add_parser("studio-redo"); p.add_argument("course")
    sub.add_parser("studio-count")
    p = sub.add_parser("studio-list"); p.add_argument("drop", nargs="?", default="")
    p = sub.add_parser("exam-crops"); p.add_argument("course"); p.add_argument("spec")
    p = sub.add_parser("exam-crops-check"); p.add_argument("course")
    p = sub.add_parser("exam-heads"); p.add_argument("course"); p.add_argument("out_dir"); p.add_argument("--title", default=""); p.add_argument("--pages", action="store_true")
    p = sub.add_parser("materials"); p.add_argument("course"); p.add_argument("title"); p.add_argument("out_dir")
    p = sub.add_parser("archive"); p.add_argument("match")
    p = sub.add_parser("summaries"); p.add_argument("out_dir")
    p = sub.add_parser("outline"); p.add_argument("out_dir")
    p = sub.add_parser("export"); p.add_argument("out_dir")
    p = sub.add_parser("drop-moodle")
    p = sub.add_parser("course-dump"); p.add_argument("match"); p.add_argument("out_dir")
    p = sub.add_parser("media-clean"); p.add_argument("--shrink", type=int, default=0)
    p = sub.add_parser("drills-dump"); p.add_argument("match"); p.add_argument("out_dir")
    p = sub.add_parser("pack"); p.add_argument("match"); p.add_argument("out_dir")
    p = sub.add_parser("course-check"); p.add_argument("course")
    p = sub.add_parser("weeksets-dump"); p.add_argument("out_dir")
    p = sub.add_parser("requeue"); p.add_argument("course"); p.add_argument("kind"); p.add_argument("number")
    p = sub.add_parser("lab-lessons"); p.add_argument("course")
    p = sub.add_parser("reorder"); p.add_argument("course"); p.add_argument("json_path")
    p = sub.add_parser("prepend"); p.add_argument("course"); p.add_argument("kind"); p.add_argument("number"); p.add_argument("md")
    p = sub.add_parser("inspect"); p.add_argument("course"); p.add_argument("kind"); p.add_argument("number")
    a = ap.parse_args()
    if a.cmd == "process":
        cmd_process(a.lesson_id, not a.no_author)
    elif a.cmd == "rewrite":
        cmd_rewrite(a.lesson_id)
    elif a.cmd == "drop-lesson":
        cmd_drop_lesson(a.lesson_id)
    elif a.cmd == "set-fields":
        cmd_set_fields(a.path)
    elif a.cmd == "latex-repair":
        cmd_latex_repair()
    elif a.cmd == "merge-repair":
        cmd_merge_repair()
    elif a.cmd == "queued":
        cmd_queued()
    elif a.cmd == "fetch":
        cmd_fetch(a.lesson_id, a.out_dir)
    elif a.cmd == "add":
        cmd_add(a.course, a.kind, a.number, a.title, a.chapter_json)
    elif a.cmd == "task":
        cmd_task(a.course, a.title, a.due)
    elif a.cmd == "core":
        cmd_core(a.course, a.core_json)
    elif a.cmd == "tidy-redo":  # again from the original texts, with the fixed rules (code untouched)
        import tidy as _t
        sb = db()
        c = find_course(sb, a.course)
        _t.redo(sb, c)
        _t.run(sb, c)
    elif a.cmd == "tidy":  # tidy the layout of every exercise of the course (originals kept in storage)
        import tidy as _t
        sb = db()
        _t.run(sb, find_course(sb, a.course))
    elif a.cmd == "forecast":
        cmd_forecast(a.course, a.json_path)
    elif a.cmd == "course-set":
        cmd_course_set(a.course, a.json_path)
    elif a.cmd == "exam-crops":
        cmd_exam_crops(a.course, a.spec)
    elif a.cmd == "exam-crops-check":
        cmd_exam_crops_check(a.course)
    elif a.cmd == "exam-heads":
        cmd_exam_heads(a.course, a.out_dir, a.title, a.pages)
    elif a.cmd == "drivefiles":
        cmd_drivefiles(a.ids, a.out_dir)
    elif a.cmd == "where":  # the exact page of each exercise (locate.py); --again looks up all of them again
        import locate
        sb = db()
        course = find_course(sb, a.course)
        if a.again:
            locate.save(sb, course, {})
        locate.run(sb, course)
    elif a.cmd == "drive":
        cmd_drive(a.course, a.files_json)
    elif a.cmd == "entry-dump":
        cmd_entry_dump(a.course, a.experiment, a.out_dir)
    elif a.cmd == "quiz-code":
        cmd_quiz_code(a.course, a.apply)
    elif a.cmd == "quiz-add":
        cmd_quiz_add(a.course, a.kind, a.number, a.path)
    elif a.cmd == "assignments":
        cmd_assignments(a.course, a.path)
    elif a.cmd == "exercises":
        cmd_exercises(a.course, a.fixes_json)
    elif a.cmd == "materials":
        cmd_materials(a.course, a.title, a.out_dir)
    elif a.cmd == "studio-list":
        cmd_studio_list(a.drop)
    elif a.cmd == "studio-count":
        cmd_studio_count()
    elif a.cmd == "studio-redo":
        cmd_studio_redo(a.course)
    elif a.cmd == "studio-backfill":
        cmd_studio_backfill(a.course)
    elif a.cmd == "studio-ids":
        cmd_studio_ids(a.ids)
    elif a.cmd == "studio-new":
        cmd_studio_new(a.course, a.number, a.kind)
    elif a.cmd == "media-get":
        cmd_media_get(a.out_dir)
    elif a.cmd == "studio-retry":
        cmd_studio_retry()
    elif a.cmd == "tts":
        cmd_tts()
    elif a.cmd == "retitle":
        cmd_retitle(a.match, a.kind, a.number, a.title)
    elif a.cmd == "sync-done":
        cmd_sync_done(a.skip)
    elif a.cmd == "sync-undo":
        cmd_sync_undo(a.start, a.end)
    elif a.cmd == "done-report":
        cmd_done_report()
    elif a.cmd == "ping":
        cmd_ping()
    elif a.cmd == "stuck":
        cmd_stuck()
    elif a.cmd == "archive":
        cmd_archive(a.match)
    elif a.cmd == "summaries":
        cmd_summaries(a.out_dir)
    elif a.cmd == "prepend":
        cmd_prepend(a.course, a.kind, a.number, a.md)
    elif a.cmd == "reorder":
        cmd_reorder(a.course, a.json_path)
    elif a.cmd == "lab-lessons":
        cmd_lab_lessons(a.course)
    elif a.cmd == "requeue":
        cmd_requeue(a.course, a.kind, a.number)
    elif a.cmd == "weeksets-dump":
        cmd_weeksets_dump(a.out_dir)
    elif a.cmd == "course-check":
        cmd_course_check(a.course)
    elif a.cmd == "course-dump":
        cmd_course_dump(a.match, a.out_dir)
    elif a.cmd == "drop-moodle":  # 23/11/2026: the saved Moodle calendar link is erased (the sync was removed)
        r = db().table("settings").update({"moodle_ics_url": None}).not_.is_("moodle_ics_url", "null").execute().data
        print(f"::notice title=Moodle::{len(r)} saved link(s) erased", flush=True)
    elif a.cmd == "export":
        cmd_export(a.out_dir)
    elif a.cmd == "media-clean":
        import mediastore
        mediastore.clean(db())
        if a.shrink:
            mediastore.shrink(db(), a.shrink)
    elif a.cmd == "pack":
        cmd_pack(a.match, a.out_dir)
    elif a.cmd == "drills-dump":
        cmd_drills_dump(a.match, a.out_dir)
    elif a.cmd == "outline":
        cmd_outline(a.out_dir)
    elif a.cmd == "flat":
        cmd_flat()
    elif a.cmd == "inspect":
        cmd_inspect(a.course, a.kind, a.number)
    elif a.cmd == "sheet":
        cmd_sheet(a.course, a.md)
    else:
        cmd_publish(a.lesson_id, a.chapter_json)
    sys.exit(0)
