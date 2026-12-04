"""Expanded solutions (his request 30/11/2026): "the solution is not expanded enough ... where did 13.3 come from? ...
don't shorten the solutions, even if the lecturer wrote it short". Every exercise of the week sets that he has not
marked solved is rewritten once: the question with each part (א/ב/ג...) on its own line, the solution part by part with
every step and the origin of every number. Answers never change - a rewrite that drops a number, a final answer or
length is thrown away and the old text stays.

  python expand.py [--dry] [course regex]      (the queue runs step() a few exercises at a time)
"""
import json
import re
import sys
import time

import author
from tidy import tidy

BUCKET = "study"
BATCH = 3

PROMPT = """לפניך תרגילים (JSON) עם הפתרונות שלהם. הפתרונות כבר נבדקו - התשובות נכונות. התפקיד שלך: לכתוב כל תרגיל מחדש כך
שסטודנט שלא היה בהרצאה יבין כל שורה ויוכל לפתור תרגיל דומה לבד במבחן. עברית בלבד.

question_md - אותו תוכן בדיוק (כל מילה, נתון ומספר), רק מסודר:
- קודם גוף השאלה והנתונים; אם יש כמה נתונים - רשימה "**נתונים:**" עם נתון בכל שורה (עם יחידות).
- כל סעיף בפסקה משלו, שמתחילה בשורה חדשה ב-**א.** / **ב.** / **ג.** ... (או **1.** / **2.** כמו במקור). אף פעם לא כמה
  סעיפים באותה שורה.
- אל תוסיף ואל תוריד שום דבר מהשאלה, ואל תרמוז על הפתרון.

solution_md - מורחב, אף פעם לא מקוצר:
- כל סעיף תחת כותרת משלו בשורה נפרדת: "### סעיף א" (וכן הלאה), באותו סדר כמו בשאלה.
- **מאיפה כל מספר**: כל מספר שמופיע בפתרון מגיע עם המקור שלו - "נתון בשאלה", "התוצאה של סעיף א", "חישוב ביניים"
  (וכותבים את החישוב לפני שמשתמשים בו), או קבוע ידוע עם ערכו. אף מספר לא מופיע פתאום: לפני ביטוי כמו $10^{-13.3/10}$
  כותבים קודם, מתוך הנתונים, איך קיבלנו 13.3, ואז את ההמרה מ-dB ללינארי שלב אחר שלב.
- אסור להמציא: מקור של מספר שאי אפשר לגזור מהנתונים ומהפתרון - כותבים לידו "> ⚠️ לא ברור מהנתונים מאיפה המספר הזה"
  במקום לנחש.
- כל המרה (dB ↔ לינארי, יחידות, קידומות כמו m/µ/k, רדיאנים/מעלות) כתובה בשלב משלה, וגם קבוע של המרה מוסבר (למשל
  ה-30 במעבר dBW → dBm: $1\\,\\text{W}=1000\\,\\text{mW}$ ולכן $10\\log_{10}(1000)=30$).
- כל שלב: שורת הסבר "למה עושים את זה", ואז **נוסחה:** $$...$$ / **הצבה:** $$...$$ / **תוצאה:** $$...$$; התשובה הסופית של כל
  סעיף עם ✅. בהוכחה / שאלה מילולית - שלבים ממוספרים, כל אחד עם הנימוק שלו.
- גם אם המרצה (או הפתרון הקיים) דילג על צעד - כאן כותבים אותו.
- שאלת קוד (כלל שלו 04/12/2026): מעקב אחרי הקוד עם הערכים של השאלה (טבלת מעקב ללולאה: סיבוב | המשתנים | מה הודפס), ואז
  **▶️ מה מופיע על המסך:** ובלוק ```text חדש עם בדיוק מה שיודפס, שורה אחרי שורה. בלוקי הקוד הקיימים נשארים כמו שהם.
""" + author.EXPLAIN_RULE + """
- תרגיל אמריקאי (הפתרון מתחיל ב"התשובה:"): האפשרויות א-ד הן לא סעיפים - בלי כותרות "סעיף"; מרחיבים את החישוב / ההסבר
  שמוביל לתשובה, ואת "למה לא האחרות" - לכל אפשרות שגויה איזו טעות בדיוק נותנת אותה.
- שמור בדיוק: כל תשובה סופית וכל מספר שבפתרון הקיים, כל הערה שמתחילה ב-⚠️ / 🔎 / 📘, וכל בלוק קוד (``` ... ```) כמו שהוא.
- כל ביטוי מתמטי בתוך $...$ או $$...$$, בלי \\text סביב סימנים, בלי שורות מוזחות.
החזר את כל הפריטים לפי id."""

SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "integer"}, "question_md": {"type": "string"}, "solution_md": {"type": "string"}},
    "required": ["id", "question_md", "solution_md"]}}}, "required": ["items"]}

NUM = re.compile(r"\d+(?:\.\d+)?")
_TARGETS = {}


def _nums(md):
    return set(NUM.findall(md or ""))


def _finals(md):
    return {n for line in (md or "").splitlines() if "✅" in line for n in NUM.findall(line)}


def ok(old_q, new_q, old_s, new_s):
    """The rewrite may only add: every number of the question and of the solution, every final answer, every code
    block and warning stays, and nothing gets shorter."""
    if not new_q.strip() or not new_s.strip():
        return "empty"
    if len(new_q) < 0.9 * len(old_q) or not _nums(old_q) <= _nums(new_q):
        return f"question lost content {sorted(_nums(old_q) - _nums(new_q))[:8]}"
    if len(new_s) < len(old_s):
        return f"solution shorter ({len(new_s)} < {len(old_s)})"
    lost = {n for n in _nums(old_s) - _nums(new_s) if len(n) > 1}  # a lone digit is usually a step number
    if lost:
        return f"solution lost numbers {sorted(lost)[:8]}"
    if not _finals(old_s) <= _nums(new_s):
        return "final answer changed"
    for mark in ("```", "⚠️", "🔎"):
        if old_s.count(mark) > new_s.count(mark):
            return f"lost {mark}"
    for old, new in ((old_q, new_q), (old_s, new_s)):  # code (blocks and `inline`) word for word
        if not set(CODE.findall(old)) <= set(CODE.findall(new)):
            return "code changed"
        bad = {ch for ch in new if not _allowed(ch)} - set(old)
        if bad:
            return f"foreign letters {''.join(sorted(bad))[:10]!r}"
    if (old_s.lstrip().startswith("התשובה") or "**ד.**" in old_q) and "### סעיף" in new_s:
        return "multiple choice options made into parts"
    return ""


CODE = re.compile(r"```.*?```|`[^`\n]+`", re.S)


def _allowed(ch):
    """Hebrew, Latin, Greek, digits, punctuation, math symbols, arrows, emoji - never Arabic, Burmese, CJK..."""
    o = ord(ch)
    return (o < 0x250 or 0x370 <= o <= 0x3FF or 0x590 <= o <= 0x5FF or 0x2000 <= o <= 0x2BFF or 0x1F000 <= o <= 0x1FAFF
            or o in (0xFE0F, 0x200D, 0xFB1D) or 0x1D400 <= o <= 0x1D7FF)


def _done_path(c):
    return f"{c['user_id']}/materials/{c['id']}/expanded2.json"  # 2: the 30/11 pass was restored (01/12)


def _done(sb, c):
    try:
        return set(json.loads(sb.storage.from_(BUCKET).download(_done_path(c)).decode()))
    except Exception:  # noqa: BLE001 - none yet
        return set()


def _save_done(sb, c, ids):
    sb.storage.from_(BUCKET).upload(_done_path(c), json.dumps(sorted(ids)).encode(),
                                    {"content-type": "application/json", "upsert": "true", "cache-control": "0"})


def targets(sb, match=None):
    """Week-set exercises he has not marked solved and that were not expanded yet: course by course (the course of his
    next exam first), week by week. Cached for the process - the lists change rarely."""
    if match is None and "list" in _TARGETS and time.time() - _TARGETS["at"] < 3600:
        return _TARGETS["list"]
    import weekset
    import coverage
    courses = [c for c in sb.table("courses").select("id, name, user_id, kind").eq("archived", False).execute().data
               if c.get("kind") not in ("lab", "self")]
    if match:
        courses = [c for c in courses if re.search(match, c["name"] or "")]
    order = [n for n, _ in getattr(coverage, "SCHEDULE", [])]
    courses.sort(key=lambda c: min([i for i, n in enumerate(order) if coverage.same_course(n, c["name"])] or [99]))
    out = []
    for c in courses:
        weeks = weekset.load(sb, c).get("weeks") or {}
        ids = [i for k in sorted((k for k in weeks if k.isdigit()), key=int)
               for i in weeks[k].get("practice", []) + [e["id"] for e in weeks[k].get("exam", [])]]
        ids = list(dict.fromkeys(ids))
        if not ids:
            continue
        done = _done(sb, c)
        open_ = {r["id"] for k in range(0, len(ids), 100) for r in sb.table("exercises").select("id")
                 .in_("id", ids[k:k + 100]).is_("done_at", "null").execute().data}
        out += [(c, i) for i in ids if i in open_ and i not in done]
    if match is None:
        _TARGETS.update(list=out, at=time.time())
    return out


def expand(sb, c, ids, dry=False):
    from google.genai import types
    rows = {r["id"]: r for r in sb.table("exercises").select("id, title, question_md, solution_md").in_("id", ids).execute().data}
    batch = [rows[i] for i in ids if i in rows and (rows[i].get("solution_md") or "").strip()]
    if not batch:
        return list(ids)
    listing = json.dumps([{"id": j, "title": r.get("title"), "question_md": r["question_md"], "solution_md": r["solution_md"]}
                          for j, r in enumerate(batch)], ensure_ascii=False)
    author.STRICT = True  # Gemini only: the backups corrupted the text on 30/11
    try:
        items = author._generate_json([types.Part.from_text(text=listing)], PROMPT, SCHEMA, "MEDIUM").get("items") or []
    finally:
        author.STRICT = False
    finished = [i for i in ids if i not in rows or not (rows[i].get("solution_md") or "").strip()]
    changed = 0
    for it in items:
        if not 0 <= it.get("id", -1) < len(batch):
            continue
        r = batch[it["id"]]
        q, s = tidy(it.get("question_md") or ""), tidy(it.get("solution_md") or "")
        why = ok(r["question_md"], q, r["solution_md"], s)
        if why:
            print(f"::notice title=Expand {c['name']}::kept {r['id'][:8]} as it was ({why})", flush=True)
        elif dry:
            print(f"===== {r['id']}\n----- Q OLD\n{r['question_md']}\n----- Q NEW\n{q}\n----- S OLD\n{r['solution_md']}\n----- S NEW\n{s}", flush=True)
            changed += 1
        else:
            sb.table("exercises").update({"question_md": q, "solution_md": s}).eq("id", r["id"]).execute()
            changed += 1
        finished.append(r["id"])
    print(f"::notice title=Expand {c['name']}::{changed} of {len(ids)} exercises expanded{' (dry)' if dry else ''}", flush=True)
    return finished


def step(sb, batches=2):
    """A few exercises per queue round (Gemini is shared with new lectures, which always come first)."""
    todo = targets(sb)
    did = 0
    while todo and did < batches:
        c = todo[0][0]
        ids = [i for cc, i in todo if cc["id"] == c["id"]][:BATCH]
        finished = expand(sb, c, ids)
        _save_done(sb, c, _done(sb, c) | set(finished))
        todo[:] = [(cc, i) for cc, i in todo if i not in finished]
        if not finished:  # the model returned nothing usable: try the next course next time
            todo[:] = [(cc, i) for cc, i in todo if cc["id"] != c["id"]]
        did += 1
    return did


if __name__ == "__main__":
    import hub
    sb = hub.db()
    args = [a for a in sys.argv[1:] if a not in ("--dry", "--show")]
    if "--show" in sys.argv:  # the exercises already expanded, as they are now (a check)
        for c in sb.table("courses").select("id, name, user_id").eq("archived", False).execute().data:
            ids = sorted(_done(sb, c))
            for k in range(0, len(ids), 50):
                for r in sb.table("exercises").select("id, title, question_md, solution_md").in_("id", ids[k:k + 50]).execute().data:
                    print(f"===== {c['name']} | {r['id']} | {r.get('title')}\n----- Q\n{r['question_md']}\n----- S\n{r['solution_md']}", flush=True)
        sys.exit(0)
    t = targets(sb, args[0] if args else ".")
    print(f"::notice title=Expand::{len(t)} exercises to expand", flush=True)
    if "--dry" in sys.argv and t:
        c = t[0][0]
        expand(sb, c, [i for cc, i in t if cc["id"] == c["id"]][:BATCH], dry=True)
