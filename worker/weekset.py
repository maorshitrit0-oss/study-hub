"""The week's exercise set (his request 11/11/2026): week N = lecture N + practice N, 3-6 exercises in one list -
2-4 practice exercises on what lecture N / practice N taught (easy -> harder), then 2 exam exercises on the same
material that can be solved with ONLY what lectures 1..N taught (an exam exercise that needs later material waits for
its week). Chosen by Gemini (free), saved as week_sets.json next to the course files; the exercises tab shows only
this set. Nothing is deleted: the other exercises stay in the database.

  python weekset.py "<course regex>"     (all weeks of the course; run again after a new lecture / file)
"""
import json
import re
import sys
from datetime import datetime, timezone

from google.genai import types

import author
import hub

BUCKET = "study"
SYSTEM = """אתה מתרגל בהנדסת חשמל שבונה לסטודנט סט תרגילים שבועי. שבוע N = הרצאה N + תרגול N.
הסטודנט בונה ידע בהדרגה: הוא יודע רק את מה שנלמד בהרצאות ובתרגולים 1 עד N.
בחר:
- practice: 2 עד 4 תרגילים מתוך "תרגילי השבוע" (מההרצאה והתרגול של שבוע N), מהקל לקשה, שמכסים את הנושאים העיקריים
  של השבוע בלי כפילות: לעולם לא שני תרגילים עם אותם נתונים או אותה שאלה (גרסה מהכיתה וגרסה מהפרק = אותו תרגיל).
  התרגילים שכותרתם מתחילה ב-"📌 מהכיתה" כבר בסט; אל תבחר תרגיל שחוזר על אחד מהם עם מספרים אחרים – רק נושאים שהם לא מכסים. עדיפות לתרגילים מהתרגול.
- exam: עד 2 תרגילים מתוך "תרגילי מבחן ומטלות", שעוסקים בנושאים של שבוע N, ושאפשר לפתור אותם במלואם רק עם החומר
  של הרצאות 1 עד N. אם תרגיל דורש נושא שעוד לא נלמד (מופיע רק בהרצאות מאוחרות או לא מופיע ברשימה) - אל תבחר אותו.
  עדיף פחות תרגילים מאשר תרגיל שהסטודנט לא יכול לפתור.
  רמה: הסטודנט רק עכשיו למד את החומר. תרגיל מבחן מתאים רק אם הוא קצר (עד 3 סעיפים), ישיר (נוסחה ← הצבה ← תוצאה,
  או שאלת הבנה אחת), ולא דורש קפיצות הבנה גדולות או שילוב של הרבה נושאים. שאלה ארוכה עם הרבה סעיפים - לא. why: משפט אחד - על מה התרגיל ולמה הוא מתאים עכשיו.
סה"כ 3 עד 6 תרגילים. רק מזהים (id) מהרשימות. עברית בלבד."""
SCHEMA = {"type": "object", "properties": {
    "practice": {"type": "array", "items": {"type": "string"}},
    "exam": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "string"}, "why": {"type": "string"}},
                                        "required": ["id", "why"]}}},
    "required": ["practice", "exam"]}


def _nums(md):
    """The numbers that identify an exercise's data (values >= 10 or decimals; 0-9 are in every exercise)."""
    return {x for x in re.findall(r"\d+(?:\.\d+)?", md or "") if "." in x or len(x) >= 2}


def same(a, b):
    """The same exercise twice (his report 15/11/2026, waves week 2: exercise 1 = exercise 3) - the class version and a
    practice / chapter version of one board exercise: the same data, or the same C/Java function, or the same text."""
    import difflib
    qa, qb = a.get("question_md") or "", b.get("question_md") or ""
    na, nb = _nums(qa), _nums(qb)
    prose = lambda t: re.sub(r"[\s$\\{}]+", " ", re.sub(r"```.*?```", " ", t, flags=re.S))[:800]  # noqa: E731
    pa, pb = prose(qa), prose(qb)
    ratio = difflib.SequenceMatcher(None, pa, pb).ratio()
    common = len(na & nb)
    if common >= 3 and common / len(na | nb) >= 0.5 or common == 2 and common / len(na | nb) >= 0.8 and ratio >= 0.5:
        return True
    inline = lambda t: " ".join(re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", " ", t, flags=re.S)))  # noqa: E731
    fa, fb = (set(re.findall(r"\b(\w+)\s*\(", inline(q))) for q in (qa, qb))
    if fa & fb - {"main", "println", "print", "printf", "if", "for", "while"}:
        return True
    return min(len(pa), len(pb)) >= 150 and ratio >= 0.7  # short generic prose ("what is printed?") is not enough


def dedupe(ids, by_id):
    """Keeps the first of each repeated exercise (class exercises come first)."""
    out = []
    for i in ids:
        if i in by_id and any(same(by_id[i], by_id[k]) for k in out if k in by_id):
            continue
        out.append(i)
    return out


def short(md, n=500):
    md = re.sub(r"\s+", " ", md or "")
    return md[:n] + ("…" if len(md) > n else "")


# His rule (10/12/2026): in linear circuits the week's exercises are Prof. Gadi Golan's exam questions ONLY - 3 per week
# when there are 3; with fewer, the week's own lecture / practice exercises fill it up to 3. A file counts as his exam
# when its title names him or is one of the exams checked to be his (first page: "פרופ' גדי גולן"). The 2018-2020
# exams of the course are by other lecturers ("אביב גולן" there is someone else).
EXAM_ONLY = {
    r"מעגלים לי?נארי": r"גדי גולן|3\.10\.21|03\.02\.22|08\.02\.22|23\.02\.22|15\.09\.22|11\.09\.22|27\.10\.22|02\.03\.23"
                       r"|2023 מועד א|03\.04\.24|07\.05\.24|8-2-26",
}
EXAM_ONLY_NOTE = """בקורס הזה (בקשת הסטודנט): תרגילי השבוע הם שאלות מבחן בלבד. בחר ב-exam עד 3 שאלות מבחן שעוסקות בנושאי שבוע N
(עדיף שונות זו מזו בנושא). מותר לבחור שאלה ארוכה, וגם שאלה שאחד הסעיפים שלה עוד לא נלמד - אז כתוב ב-why איזה סעיף לדלג.
סדר עדיפות: המבחן הכי חדש קודם (השנה מופיעה בסוגריים בתחילת כל שאלה; הרשימה כבר ממוינת מהחדש לישן) - קודם תשפ"ו /
2026, אחר כך 2024, 2023 וכן הלאה. שאלה ממבחן ישן רק אם אין במבחנים החדשים שאלה מתאימה לנושאי השבוע.
practice: רק אם בחרת פחות מ-3 שאלות מבחן - תרגילי השבוע להשלמה ל-3."""


def exam_date(title):
    """Sort key of an exam file by its date (his rule 10/12/2026: newest exam first - תשפ"ו, then 2024, 2023 ...)."""
    t = title or ""
    m = re.search(r"(\d{1,2})[.\-](\d{1,2})[.\-](\d{2,4})", t)
    if m:
        y = int(m.group(3))
        return (y + 2000 if y < 100 else y, int(m.group(2)), int(m.group(1)))
    heb = {"תשפ\"ז": 2027, "תשפז": 2027, "תשפ\"ו": 2026, "תשפו": 2026, "תשפ\"ה": 2025, "תשפה": 2025, "תשפ\"ד": 2024, "תשפד": 2024}
    for k, y in heb.items():
        if k in t:
            return (y, 2, 1)
    m = re.search(r"20\d\d", t)
    return (int(m.group()), 1, 1) if m else (0, 0, 0)


def exam_only(course):
    return next((rx for c, rx in EXAM_ONLY.items() if re.search(c, course.get("name") or "")), None)


def load(sb, course):
    try:
        return json.loads(sb.storage.from_(BUCKET).download(f"{course['user_id']}/materials/{course['id']}/week_sets.json").decode())
    except Exception:  # noqa: BLE001 - none yet
        return {"weeks": {}}


def run(match, only_missing=False):
    sb = hub.db()
    course = hub.find_course(sb, match)
    old = load(sb, course).get("weeks", {})
    lessons = sb.table("lessons").select("id, kind, number, title, topics, chapter_md").eq("course_id", course["id"]).execute().data
    week = {}
    for l in lessons:
        t = l.get("title") or ""
        if t.startswith("📦") or not l.get("number"):
            continue
        if l["kind"] in ("lecture", "practice") or t.startswith("מפגש "):
            week[l["id"]] = l["number"]
    if not week:
        print(f"::notice title=Week sets::{course['name']}: no numbered lectures", flush=True)
        return
    last = max(week.values())
    ex = sb.table("exercises").select("id, lesson_id, material_id, title, question_md, topic, exam_style, duplicate, done_at") \
        .eq("course_id", course["id"]).execute().data
    files = [x for x in ex if not x.get("lesson_id") and not x.get("duplicate") and not x.get("done_at")]  # solved: not again
    only = exam_only(course)
    if only:  # his lecturer's exam questions only (EXAM_ONLY)
        mats = {m["id"]: m["title"] or "" for m in sb.table("materials").select("id, title").eq("course_id", course["id"]).execute().data}
        files = [x for x in files if re.search(only, mats.get(x.get("material_id") or "", ""))]
        date = {x["id"]: exam_date(mats.get(x.get("material_id") or "", "")) for x in files}
        files.sort(key=lambda x: date[x["id"]], reverse=True)  # newest exam first, in the list Gemini reads too
        for x in files:
            x["title"] = f"[{date[x['id']][0]}] {x['title']}"

    def topics_of(n):
        out = []
        for l in lessons:
            if week.get(l["id"]) == n:
                heads = re.findall(r"^##+ (.+)$", l.get("chapter_md") or "", re.M)
                out.append(f"{author.KIND_NAME.get(l['kind'], '')} {n}: " + "; ".join(
                    [str(t) for t in (l.get("topics") or [])] + [h for h in heads if "בדיקת" not in h and "העולם" not in h])[:900])
        return "\n".join(out)

    sets = dict(old)  # a week whose call fails keeps its earlier set
    for n in range(1, last + 1):
        own_n = [x for x in ex if x.get("lesson_id") and week.get(x["lesson_id"]) == n]
        # 27/11/2026: a week built before its lecture / practice had exercises kept 1 exercise for good (waves, digital,
        # comm, Java weeks 4-6) - a set with fewer than 2 of the week's own exercises, when it has 2+, is built again
        thin = str(n) in old and len(old[str(n)].get("practice") or []) < min(2, len(own_n))
        if only_missing and str(n) in old and not thin:
            continue
        if old.get(str(n), {}).get("manual"):  # built by hand from lecture N + practice N (his request 19/11/2026)
            continue
        own = [x for x in ex if x.get("lesson_id") and week.get(x["lesson_id"]) == n]
        if not own and not files:
            continue
        taught = "\n".join(topics_of(k) for k in range(1, n + 1))
        later = "\n".join(topics_of(k) for k in range(n + 1, last + 1))
        prompt = (f"קורס: {course['name']}\nשבוע {n}.\n\n=== מה נלמד עד עכשיו (הרצאות ותרגולים 1-{n}) ===\n{taught}\n\n"
                  f"=== נושאים של הרצאות מאוחרות (עוד לא נלמדו) ===\n{later or 'אין'}\n\n=== תרגילי השבוע ===\n"
                  + "\n".join(f"[{x['id']}] {x['title']} | {x.get('topic') or ''} | {short(x['question_md'])}" for x in own)
                  + "\n\n=== תרגילי מבחן ומטלות ===\n"
                  + "\n".join(f"[{x['id']}] {x['title']} | {x.get('topic') or ''} | {short(x['question_md'], 400)}" for x in files))
        try:
            got = author._generate_json([types.Part.from_text(text=prompt + ("\n\n" + EXAM_ONLY_NOTE if only else ""))],
                                        SYSTEM, SCHEMA, "LOW")
        except Exception as e:  # noqa: BLE001
            print(f"::warning title=Week sets::{course['name']} week {n}: {str(e)[:200]}", flush=True)
            continue
        ids_own, ids_files = {x["id"] for x in own}, {x["id"] for x in files}
        practice = [i for i in got.get("practice", []) if i in ids_own][:4]
        exam = [e for e in got.get("exam", []) if e.get("id") in ids_files][:2]
        # the exercises solved in class come first, all of them (classex.py; waves: "the exam is built from them")
        cls = [x["id"] for x in own if (x.get("title") or "").startswith("📌 מהכיתה")]
        # ...and the rest only adds new topics: at most 4 in all when class gave few, at least 1 extra (his remark
        # 16/11/2026: 11 exercises in comm week 1, half of them the class ones again with other numbers)
        practice = cls + [i for i in practice if i not in cls][:max(1, 4 - len(cls))]
        if len(practice) < 2:  # never fewer than 2 practice exercises when the week has them
            practice += [x["id"] for x in own if x["id"] not in practice][:2 - len(practice)]
        by_id = {x["id"]: x for x in ex}
        practice = dedupe(practice, by_id)
        seen = {i for k, w in sets.items() if k.isdigit() and int(k) < n for i in w["practice"] + [e["id"] for e in w["exam"]]}
        exam = [e for e in exam if e["id"] not in seen and e["id"] in dedupe(practice + [e["id"]], by_id)]  # once per course
        if only:  # 3 exam questions; fewer -> the week's own exercises fill up to 3
            exam = [e for e in got.get("exam", []) if e.get("id") in ids_files and e["id"] not in seen][:3]
            exam.sort(key=lambda e: date[e["id"]], reverse=True)  # the newest exam's question first
            practice = practice[:max(0, 3 - len(exam))]
        sets[str(n)] = {"practice": practice, "exam": exam}
        print(f"::notice title=Week sets::{course['name']} week {n}: {len(practice)} practice + {len(exam)} exam", flush=True)
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/week_sets.json",
                                    json.dumps({"weeks": sets, "built_at": datetime.now(timezone.utc).isoformat()},
                                               ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true", "cache-control": "0"})


def drop(match, week, ids):
    """Removes exercises from a week's set (Claude checked them: wrong or not taught yet); "all" drops the week so the
    queue builds it again."""
    sb = hub.db()
    course = hub.find_course(sb, match)
    data = load(sb, course)
    w = data.get("weeks", {}).get(str(week))
    if w is None:
        return
    if ids == ["all"]:
        data["weeks"].pop(str(week))
    else:
        w["practice"] = [i for i in w["practice"] if not any(i.startswith(x) for x in ids)]
        w["exam"] = [e for e in w["exam"] if not any(e["id"].startswith(x) for x in ids)]
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/week_sets.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true", "cache-control": "0"})
    print(f"::notice title=Week sets::{course['name']} week {week}: dropped {ids}", flush=True)


def add(sb, course, pending):
    """Puts exercises into week sets ({week: [ids]}, e.g. the weekly open code question of micro, 19/11/2026); once.
    One read and one write per run: two quick writes in a row lost one (the storage read served the older file)."""
    data = load(sb, course)
    done = []
    for week, ids in pending.items():
        w = data.setdefault("weeks", {}).get(str(week))
        for ex_id in ids:
            if w is not None and ex_id not in w.get("practice", []):
                w.setdefault("practice", []).append(ex_id)
                done.append(f"{week}:{ex_id[:8]}")
    if not done:
        return
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/week_sets.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true", "cache-control": "0"})
    print(f"::notice title=Week sets::{course['name']}: added {done}", flush=True)


def set_weeks(match, spec):
    """Several hand-built weeks in ONE read + write: spec "1=id,id;2=id,id" (two runs in a row can lose a write)."""
    for part in filter(None, spec.split(";")):
        week, ids = part.split("=")
        set_week(match, week.strip(), [i.strip() for i in ids.split(",") if i.strip()], _batch)
    _flush(match)


_batch = {}


def _flush(match):
    sb = hub.db()
    course = hub.find_course(sb, match)
    data = load(sb, course)
    data.setdefault("weeks", {}).update(_batch)
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/week_sets.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true", "cache-control": "0"})
    print(f"::notice title=Week sets::{course['name']}: set by hand {sorted(_batch, key=int)}", flush=True)


def set_week(match, week, prefixes, batch=None):
    """Week N = exactly these exercises, in this order (built by hand from lecture N + practice N, his request
    19/11/2026: only what he learned). Marked "manual": run() and clean() never touch it again."""
    sb = hub.db()
    course = hub.find_course(sb, match)
    all_ids = [x["id"] for x in sb.table("exercises").select("id").eq("course_id", course["id"]).execute().data]
    ids = []
    for p in prefixes:
        hit = [i for i in all_ids if i.startswith(p)]
        if len(hit) != 1:
            sys.exit(f"::error title=Week sets::{p}: {len(hit)} matches")
        ids.append(hit[0])
    if batch is not None:
        batch[str(week)] = {"practice": ids, "exam": [], "manual": True}
        return
    data = load(sb, course)
    data.setdefault("weeks", {})[str(week)] = {"practice": ids, "exam": [], "manual": True}
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/week_sets.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true", "cache-control": "0"})
    print(f"::notice title=Week sets::{course['name']} week {week}: set by hand, {len(ids)} exercises", flush=True)


def set_exam_weeks(match, path):
    """Hand-built weeks with exam entries (his linear rule, 10/12/2026): JSON {"4": {"practice": [ids], "exam":
    [{"id", "why"}]}, ...}; marked manual. One read + one write."""
    sb = hub.db()
    course = hub.find_course(sb, match)
    spec = json.loads(open(path, encoding="utf-8").read())
    have = {x["id"] for x in sb.table("exercises").select("id").eq("course_id", course["id"]).execute().data}
    for w in spec.values():
        missing = [i for i in w.get("practice", []) + [e["id"] for e in w.get("exam", [])] if i not in have]
        if missing:
            sys.exit(f"::error title=Week sets::not in the course: {missing}")
    data = load(sb, course)
    for k, w in spec.items():
        data.setdefault("weeks", {})[k] = {"practice": w.get("practice", []), "exam": w.get("exam", []), "manual": True}
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/week_sets.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true", "cache-control": "0"})
    print(f"::notice title=Week sets::{course['name']}: weeks {sorted(spec, key=int)} set by hand (exam)", flush=True)


def clean(match):
    """The stored sets without Gemini: no exercise twice in a week (same()), no exam exercise in two weeks."""
    sb = hub.db()
    course = hub.find_course(sb, match)
    data = load(sb, course)
    by_id = {x["id"]: x for x in sb.table("exercises").select("id, title, question_md").eq("course_id", course["id"]).execute().data}
    seen = set()
    for k in sorted((k for k in data.get("weeks", {}) if k.isdigit()), key=int):
        w = data["weeks"][k]
        if w.get("manual"):  # a hand-built week is kept as it is
            seen |= set(w["practice"]) | {e["id"] for e in w["exam"]}
            continue
        p0, e0 = list(w["practice"]), [e["id"] for e in w["exam"]]
        w["practice"] = dedupe([i for i in w["practice"] if i in by_id], by_id)
        # class exercises + only 1-4 others (his rule 16/11/2026, for the weeks built before it too)
        cls = [i for i in w["practice"] if (by_id[i].get("title") or "").startswith("📌 מהכיתה")]
        if cls:
            w["practice"] = cls + [i for i in w["practice"] if i not in cls][:max(1, 4 - len(cls))]
        keep = dedupe(w["practice"] + [e["id"] for e in w["exam"] if e["id"] in by_id and e["id"] not in seen], by_id)
        w["exam"] = [e for e in w["exam"] if e["id"] in keep]
        seen |= set(w["practice"]) | {e["id"] for e in w["exam"]}
        gone = [i[:8] for i in p0 + e0 if i not in w["practice"] and i not in [e["id"] for e in w["exam"]]]
        if gone:
            print(f"::notice title=Week sets::{course['name']} week {k}: removed repeats {gone}", flush=True)
    sb.storage.from_(BUCKET).upload(f"{course['user_id']}/materials/{course['id']}/week_sets.json",
                                    json.dumps(data, ensure_ascii=False).encode("utf-8"),
                                    {"content-type": "application/json", "upsert": "true", "cache-control": "0"})


def fill_missing(sb):
    """Weeks with no set yet (a Gemini failure, a new lecture) in every active course - run by the queue."""
    for c in sb.table("courses").select("id, name, user_id, kind").eq("archived", False).execute().data:
        if c.get("kind") in ("lab", "self"):
            continue
        nums = [l["number"] for l in sb.table("lessons").select("number, kind, title").eq("course_id", c["id"]).execute().data
                if l.get("number") and l["kind"] in ("lecture", "practice") and not (l.get("title") or "").startswith("📦")]
        have = load(sb, c).get("weeks", {})
        thin = any(len(w.get("practice") or []) < 2 and not w.get("manual") for w in have.values())
        if nums and (thin or any(str(n) not in have for n in range(1, max(nums) + 1))):
            run("^" + re.escape(c["name"]) + "$", only_missing=True)


if __name__ == "__main__":
    if sys.argv[1] == "drop":  # weekset.py drop "<course>" <week> <id-prefix,...|all>
        drop(sys.argv[2], sys.argv[3], sys.argv[4].split(","))
    elif sys.argv[1] == "set":  # weekset.py set "<course>" <week> <id-prefix,...>  |  set "<course>" 0 "1=a,b;2=c"
        if "=" in sys.argv[4]:
            set_weeks(sys.argv[2], sys.argv[4])
        else:
            set_week(sys.argv[2], sys.argv[3], sys.argv[4].split(","))
    elif sys.argv[1] == "setx":  # weekset.py setx "<course>" <spec.json>
        set_exam_weeks(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "clean":  # weekset.py clean "<course>"
        clean(sys.argv[2])
    else:
        run(sys.argv[1])
