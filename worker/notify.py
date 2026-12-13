"""Push notifications to the user's phone (Web Push, sent from GitHub Actions).

  python notify.py setup            create the VAPID signing keys if they don't exist yet
  python notify.py daily            morning digest: deadlines today/tomorrow, exams this week, unread chapters
  python notify.py evening          after classes: which of today's lectures/practices still need their recording
  python notify.py test <user_id>   send a test notification

Also imported by hub.py to announce a finished lesson. Never raises: a failed
notification must not fail the job that sent it.
"""
import base64
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from supabase import create_client

TZ = ZoneInfo("Asia/Jerusalem")
CONTACT = "mailto:study-hub@users.noreply.github.com"


def db():
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])


def ensure_keys(sb):
    rows = sb.table("push_config").select("public_key, private_key").eq("id", 1).execute().data
    if rows:
        return rows[0]
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP256R1())
    b64 = lambda raw: base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
    row = {
        "id": 1,
        "private_key": b64(key.private_numbers().private_value.to_bytes(32, "big")),
        "public_key": b64(key.public_key().public_bytes(serialization.Encoding.X962,
                                                        serialization.PublicFormat.UncompressedPoint)),
    }
    sb.table("push_config").insert(row).execute()
    print("created VAPID keys")
    return row


def send(sb, user_id, title, body, url="/"):
    """Send to every device the user enabled; drop subscriptions the browser revoked."""
    if "מעבדה" in f"{title} {body}":  # his rule: no messages about the lab (24/11/2026) - checked here, once, for all
        return
    try:
        from pywebpush import WebPushException, webpush

        keys = ensure_keys(sb)
        subs = sb.table("push_subscriptions").select("*").eq("user_id", user_id).execute().data
        payload = json.dumps({"title": title, "body": body, "url": url}, ensure_ascii=False)
        for s in subs:
            try:
                webpush({"endpoint": s["endpoint"], "keys": {"p256dh": s["p256dh"], "auth": s["auth"]}},
                        payload, vapid_private_key=keys["private_key"], vapid_claims={"sub": CONTACT}, ttl=12 * 3600)
            except WebPushException as e:
                if e.response is not None and e.response.status_code in (404, 410):
                    sb.table("push_subscriptions").delete().eq("id", s["id"]).execute()
                else:
                    print(f"push failed: {e}")
        return len(subs)
    except Exception as e:  # noqa: BLE001 - notifications are best-effort
        print(f"notify error: {e}")
        return 0


def local(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(TZ)


KIND = {"assignment": "מטלה", "exam": "מבחן", "quiz": "בוחן", "lab_report": "דוח", "other": ""}


def daily():
    sb = db()
    ensure_keys(sb)
    users = {r["user_id"] for r in sb.table("push_subscriptions").select("user_id").execute().data}
    now = datetime.now(TZ)
    today, tomorrow = now.date(), now.date() + timedelta(days=1)
    horizon = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()

    for uid in users:
        courses = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").eq("user_id", uid).execute().data}
        deadlines = (sb.table("deadlines").select("*").eq("user_id", uid)
                     .eq("done", False).gte("due_at", datetime.now(timezone.utc).isoformat())
                     .lte("due_at", horizon).order("due_at").execute().data)
        # Chapters of last year's material from a course site are reference, not reading to catch up on.
        unread = (sb.table("lessons").select("id", count="exact").eq("user_id", uid)
                  .eq("status", "ready").is_("read_at", "null").or_("source_url.is.null,source_url.not.like.*notion*").execute().count or 0)

        study, study_url = study_day_lines(sb, uid, courses, now)
        lines = study + entry_quiz_lines(sb, uid, (now.weekday() + 1) % 7, "היום")
        if now.weekday() == 4:  # Friday morning
            lines += self_study_line(sb, uid, "היום")
        # homework heard in old recordings of a course he does not attend (random signals retake) is not his - 16/11/2026
        in_class = {x["course_id"] for x in sb.table("schedule_slots").select("course_id, kind").execute().data
                    if x["kind"] in ("lecture", "practice")}
        for d in deadlines:
            if d.get("check_due"):
                continue
            if (d.get("external_uid") or "").startswith("hw:") and d.get("course_id") not in in_class:
                continue
            when = local(d["due_at"])
            name = f"{KIND.get(d['kind'], '')} {d['title']}".strip()
            course = f" ({courses[d['course_id']]})" if d.get("course_id") in courses else ""
            if when.date() == today:
                lines.append(f"⏰ היום {when:%H:%M}: {name}{course}")
            elif when.date() == tomorrow:
                lines.append(f"📌 מחר: {name}{course}")
            elif d["kind"] in ("exam", "quiz"):
                lines.append(f"📚 {when:%d/%m}: {name}{course}")
        if unread:
            lines.append(f"📖 {unread} פרקים מחכים לקריאה")
        try:  # videos / podcasts made since yesterday morning: one line instead of a push each (his remark 13/11/2026)
            since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
            made = sb.table("lesson_media").select("kind").eq("user_id", uid).eq("status", "ready").gte("created_at", since).execute().data
            v, p = sum(m["kind"] == "video" for m in made), sum(m["kind"] == "podcast" for m in made)
            if v or p:
                lines.append(f"🎬 מוכנים מאתמול: {v} סרטונים ו-{p} פודקאסטים")
        except Exception as e:  # noqa: BLE001
            print(f"studio count failed: {e}")
        lines += week_lines(sb, uid, courses, now)
        # (the daily review line is gone: a weekly review on Saturday night instead - his request 17/11/2026)
        if now.weekday() in (6, 2):  # Sunday and Wednesday: tasks with no submission date yet
            for d in unknown_due(sb, uid):
                course = f" ({courses[d['course_id']]})" if d.get("course_id") in courses else ""
                lines.append(f"🔎 לבדוק מתי מגישים: {d['title']}{course}")
        if not lines:
            continue
        title = "בוקר טוב! מה על הפרק היום" if any("היום" in l or "מחר" in l for l in lines) else "בוקר טוב"
        n = send(sb, uid, title, "\n".join(lines[:6]), study_url)
        print(f"{uid}: {len(lines)} items -> {n} devices")


def self_study_line(sb, uid, when):
    """Friday morning / Saturday night (web/src/lib/selfPlan.ts): the next self-study topic, or the catch-ups first."""
    try:
        tracks = (sb.table("courses").select("id, name").eq("user_id", uid).eq("kind", "self").eq("archived", False)
                  .order("created_at").execute().data)
        track = next((t for t in tracks if "vlsi" in t["name"].lower()), tracks[0] if tracks else None)
        if not track:
            return []
        pending = (sb.table("deadlines").select("id", count="exact").eq("user_id", uid).eq("done", False)
                   .lt("due_at", datetime.now(timezone.utc).isoformat())
                   .or_("external_uid.like.upload:*,external_uid.like.prep:*,external_uid.like.ex:*,external_uid.like.labrep:*")
                   .execute().count or 0)
        if pending:
            return [f"🎓 {when} לימוד עצמי - אבל קודם {pending} השלמות מהשבוע"]
        # The next session of the 12-week program (web/src/lib/vlsiProgram.ts; one task per session, vlsi:<week>-<n>).
        nxt = (sb.table("deadlines").select("title").eq("user_id", uid).like("external_uid", "vlsi:%").eq("done", False)
               .order("due_at").limit(1).execute().data)
        return [f"🎓 {when} לימוד VLSI: {nxt[0]['title'].replace('🎓 VLSI ', '')}"] if nxt else []
    except Exception as e:  # noqa: BLE001
        print(f"self-study line failed: {e}")
        return []


def entry_quiz_lines(sb, uid, weekday, when):
    """Lab day: practise the entry quiz of the coming experiment (questions classmates reported)."""
    out = []
    try:
        labs = {s["course_id"] for s in sb.table("schedule_slots").select("course_id").eq("user_id", uid)
                .eq("weekday", weekday).eq("kind", "lab").execute().data if s.get("course_id")}
        for cid in labs:
            nums = [l["number"] for l in sb.table("lessons").select("number").eq("course_id", cid).eq("kind", "lab")
                    .not_.is_("number", "null").execute().data]
            if not nums:
                continue
            n = max(nums)
            count = (sb.table("questions").select("id", count="exact").eq("course_id", cid).eq("experiment", n)
                     .not_.is_("source", "null").execute().count or 0)
            out.append(f"🎯 {when} מעבדה - בוחן כניסה ניסוי {n}: {count} שאלות לתרגול" if count
                       else f"🎯 {when} מעבדה - לשאול בקבוצה מה שאלו בבוחן הכניסה של ניסוי {n} ולהוסיף לאפליקציה")
    except Exception as e:  # noqa: BLE001 - database without the entry-quiz columns yet
        print(f"entry quiz line failed: {e}")
    return out


SEMESTER_START = date.fromisoformat(os.environ.get("SEMESTER_START", "2026-10-18"))  # a Sunday; as web/src/lib/recordings.ts
STUDY_LAG = 1  # he studies one week behind the semester on purpose (recordings take time to come out) - web/src/lib/week.ts


def semester_week(d):
    return (d - SEMESTER_START).days // 7 + 1


# His study day per course (13/12/2026, same as web/src/lib/studyTrack.ts METHODS): one day a week for each course,
# Friday = catching up on debts. Matched by course name.
STUDY_DAYS = [(r"גלים", 6), (r"תקשורת", 0), (r"ספרתיים", 1), (r"Java|ג'אווה", 2), (r"מיקרו", 2), (r"ליניאר|לינאר", 3)]  # python weekday


def study_day_lines(sb, uid, courses, now):
    """Today's course(s) to study, and on Friday the courses with debts (chapters of earlier weeks not read)."""
    import re
    out, url = [], "/"
    try:
        tracked = {cid: name for cid, name in courses.items() if any(re.search(rx, name) for rx, _ in STUDY_DAYS)}
        today = [cid for cid, name in tracked.items() if any(re.search(rx, name) and d == now.weekday() for rx, d in STUDY_DAYS)]
        for cid in today:
            out.append(f"🧭 היום לומדים: {tracked[cid]} – לפתוח את הקורס ← ▶ הצעד הבא")
        if len(today) == 1:
            url = f"/courses/{today[0]}"
        if now.weekday() == 4:  # Friday: debts
            ls = (sb.table("lessons").select("course_id, number, read_at, title, status").eq("user_id", uid)
                  .in_("kind", ["lecture", "practice"]).not_.is_("number", "null").execute().data)
            cleared = {(c["course_id"], c["key"]) for c in sb.table("study_checks").select("course_id, key").eq("user_id", uid).execute().data}
            debts = []
            for cid, name in tracked.items():
                mine = [l for l in ls if l["course_id"] == cid and not (l.get("title") or "").startswith("📦")]
                if not mine:
                    continue
                last = max(l["number"] for l in mine)
                left = [l for l in mine if l["number"] < last and l["status"] == "ready" and not l["read_at"]
                        and (cid, f"w{l['number']}:all") not in cleared]
                if left:
                    debts.append(f"{name} ({len(left)})")
            if debts:
                out.append("🔴 שישי = השלמת חובות: " + ", ".join(debts))
    except Exception as e:  # noqa: BLE001
        print(f"study day lines failed: {e}")
    return out, url


def week_lines(sb, uid, courses, now):
    """Recordings to upload, assignments that need material beyond his study week, new site chapters."""
    out = []
    try:
        uploads = (sb.table("deadlines").select("id", count="exact").eq("user_id", uid).eq("done", False)
                   .like("external_uid", "upload:%").execute().count or 0)
        if uploads:
            out.append(f"📹 {uploads} שיעורים מחכים שתעלה את ההקלטה")
        study = semester_week(now.date()) - STUDY_LAG
        soon = (datetime.now(timezone.utc) + timedelta(days=14)).isoformat()
        for d in (sb.table("deadlines").select("title, due_at, course_id").eq("user_id", uid).eq("done", False)
                  .in_("kind", ["assignment", "lab_report"]).eq("check_due", False)
                  .gte("due_at", datetime.now(timezone.utc).isoformat()).lte("due_at", soon).execute().data):
            need = semester_week(local(d["due_at"]).date()) - 1
            if need > study and d.get("course_id") in courses:
                out.append(f"⚡ להגביר קצב: {courses[d['course_id']]} - \"{d['title']}\" ב-{local(d['due_at']):%d/%m} דורש עד שבוע {need} (אתה בשבוע {study})")
        since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        site = (sb.table("lessons").select("id", count="exact").eq("user_id", uid).eq("status", "ready")
                .like("source_url", "%notion%").gte("updated_at", since).execute().count or 0)
        if site:
            out.append(f"📼 נוספו {site} פרקים מאתרי הקורסים (חומר משנה שעברה)")
    except Exception as e:  # noqa: BLE001
        print(f"week lines failed: {e}")
    return out


REVIEW_DAYS = [1, 3, 7, 14, 30, 60]  # same schedule as web/src/lib/review.ts


def reviews_due(sb, uid):
    """How many answered questions are due for spaced review today."""
    state, start = {}, 0
    while True:
        rows = (sb.table("attempts").select("question_id, is_correct, created_at").eq("user_id", uid)
                .order("created_at").range(start, start + 999).execute().data)
        for a in rows:
            streak = state.get(a["question_id"], (0, None))[0]
            state[a["question_id"]] = (streak + 1 if a["is_correct"] else 0, datetime.fromisoformat(a["created_at"]))
        if len(rows) < 1000:
            break
        start += 1000
    now = datetime.now(timezone.utc)
    return sum(1 for streak, last in state.values()
               if last + timedelta(days=REVIEW_DAYS[min(streak, len(REVIEW_DAYS) - 1)]) <= now)


def unknown_due(sb, uid):
    try:
        return (sb.table("deadlines").select("title, course_id").eq("user_id", uid).eq("done", False)
                .eq("check_due", True).execute().data)
    except Exception:  # noqa: BLE001 - database without the check_due column yet
        return []


SLOT_KIND = {"lecture": "הרצאה", "practice": "תרגול"}


CALC = re.compile(r"\$|\\\(|\\\[|\d+\s*[=×*/^]\s*\d")  # same test as web lib/review.ts conceptual()


def weekly_review_push(sb, uid, courses):
    """Saturday night: understanding questions (no formulas) from the lessons he marked read in the last 7 days."""
    since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    ls = sb.table("lessons").select("id, course_id").eq("user_id", uid).gte("read_at", since).execute().data
    if not ls:
        return
    qs = [q for q in sb.table("questions").select("question, options, source").in_("lesson_id", [l["id"] for l in ls]).execute().data
          if not q.get("source") and not any(CALC.search(t or "") for t in [q["question"], *(q.get("options") or [])])]
    if not qs:
        return
    names = sorted({courses.get(l["course_id"], "") for l in ls} - {""})
    body = f"{min(len(qs), 30)} שאלות הבנה, בלי נוסחאות – רק ממה שלמדת השבוע: {', '.join(names)} ({len(ls)} שיעורים)"
    n = send(sb, uid, "🔁 חזרה שבועית", body, "/review")
    print(f"{uid}: weekly review {len(qs)} questions -> {n} devices")


def evening():
    """Evening (Sun-Thu, Sat): recordings of today's classes still to upload, and a preview of tomorrow."""
    sb = db()
    users = {r["user_id"] for r in sb.table("push_subscriptions").select("user_id").execute().data}
    now = datetime.now(TZ)
    today = now.date().isoformat()
    weekday = (now.weekday() + 1) % 7  # Python Monday=0 -> Sunday=0
    tomorrow = now.date() + timedelta(days=1)
    start_of_day = datetime.combine(now.date(), datetime.min.time(), TZ).astimezone(timezone.utc).isoformat()
    t0 = datetime.combine(tomorrow, datetime.min.time(), TZ).astimezone(timezone.utc).isoformat()
    t1 = datetime.combine(tomorrow + timedelta(days=1), datetime.min.time(), TZ).astimezone(timezone.utc).isoformat()
    for uid in users:
        courses = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").eq("user_id", uid).execute().data}
        lines = []
        try:  # class meetings he marked cancelled (web lib/cancelled.ts): no upload reminder, not in "tomorrow"
            off = set(json.loads(sb.storage.from_("study").download(f"{uid}/cancelled_meetings.json").decode()))
        except Exception:  # noqa: BLE001 - none cancelled
            off = set()
        slots = (sb.table("schedule_slots").select("id, course_id, kind, title, end_time").eq("user_id", uid)
                 .eq("weekday", weekday).in_("kind", ["lecture", "practice"]).execute().data)
        if slots:
            marked = {m["slot_id"] for m in sb.table("recording_marks").select("slot_id").eq("user_id", uid)
                      .eq("class_date", today).execute().data}
            added = {(l["course_id"], l["kind"]) for l in sb.table("lessons").select("course_id, kind").eq("user_id", uid)
                     .gte("created_at", start_of_day).execute().data}
            lines += [f"📹 להעלות: {SLOT_KIND[s['kind']]} · {courses.get(s['course_id'], s['title'])}" for s in slots
                      if s["id"] not in marked and f"{s['id']}|{today}" not in off and (s["course_id"], s["kind"]) not in added
                      and s["end_time"][:5] <= now.strftime("%H:%M")]
        # Tomorrow: classes, then what is due (learning a lesson before class, assignments, exams).
        tmr = [s for s in sb.table("schedule_slots").select("id, course_id, kind, title, start_time").eq("user_id", uid)
               .eq("weekday", (weekday + 1) % 7).order("start_time").execute().data if f"{s['id']}|{tomorrow.isoformat()}" not in off]
        lines += entry_quiz_lines(sb, uid, (weekday + 1) % 7, "מחר")
        if weekday == 6:  # Saturday night: the session starts right after
            lines = self_study_line(sb, uid, "הערב") + lines
            try:  # the weekly review gets its own notification (his request 17/11/2026)
                weekly_review_push(sb, uid, courses)
            except Exception as e:  # noqa: BLE001
                print(f"weekly review failed: {e}")
        if tmr:
            lines.append("🗓️ מחר: " + ", ".join(f"{s['start_time'][:5]} {courses.get(s['course_id'], s['title'])}" for s in tmr))
        due = (sb.table("deadlines").select("title, kind, course_id").eq("user_id", uid).eq("done", False)
               .gte("due_at", t0).lt("due_at", t1).order("due_at").execute().data)
        lines += [f"📌 {d['title']}" + (f" ({courses[d['course_id']]})" if d.get("course_id") in courses else "") for d in due]
        if not lines:
            continue
        n = send(sb, uid, "ערב טוב - מה נשאר להיום ומה מחר", "\n".join(lines[:7]), "/")
        print(f"{uid}: {len(lines)} items -> {n} devices")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "daily"
    if cmd == "setup":
        ensure_keys(db())
    elif cmd == "evening":
        evening()
    elif cmd == "test":
        print("devices:", send(db(), sys.argv[2], "Study Hub 🎉", "ההתראות עובדות! מעכשיו תקבל כאן תזכורות על משימות ופרקים חדשים.", "/"))
    else:
        daily()
