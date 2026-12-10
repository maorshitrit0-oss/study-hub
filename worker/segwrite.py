"""Chapter of a lecture / practice written by Gemini segment by segment (his rule 10/12/2026: nothing missed, in
lecture order, free - no Claude / GPT tokens).

Why: one call over a whole 3-hour lecture came out cut and thin, and the later Gemini "repair" steps pasted the missing
details into the wrong topics (linear L4: slides 17, 18, 30, 15...). Here the CODE fixes the structure:
1. the transcript is cut at its snapshot markers into segments of ~12 snapshots / ~14k characters, in recording order;
2. Gemini writes one segment at a time from that segment's transcript and snapshots only;
3. code checks every segment: each snapshot shown or listed as a duplicate / empty frame, the numbers said in the
   segment appear in the text, the text is not thin, not cut, snapshot references ascending. A failing segment is
   written again with the list of what is missing; still failing -> a visible ⚠️ note in that place and at the top;
4. the segments are joined in order (the order cannot change), then one text-only call writes the quiz (lectures
   10-12, practices none), topics, glossary and course facts from the joined chapter.
"""
import re
from pathlib import Path

import author

MARK = re.compile(r"^===== שקף (\d+) \(צולם ב-([0-9:]+)[^\n]*=====\s*$")
STAMP = re.compile(r"^\[[0-9:]+\]\s*")
MAX_FRAMES, MAX_CHARS = 12, 14000
MIN_RATIO = 0.45     # segment text / spoken text (a full chapter is ~0.7; Gemini's thin chapters were 0.2-0.3)
MIN_NUMBERS = 0.7    # share of the numbers said in the segment that must appear in its text

SEG_SCHEMA = {
    "type": "object",
    "properties": {
        "md": {"type": "string"},
        "skipped": {"type": "array", "items": {"type": "object", "properties": {
            "n": {"type": "integer"}, "why": {"type": "string"}}, "required": ["n", "why"]}},
    },
    "required": ["md", "skipped"],
}

META_SCHEMA = {
    **author.CHAPTER_SCHEMA,
    "properties": {k: v for k, v in {**author.CHAPTER_SCHEMA["properties"],
                                      "verification": author.VERIFY_SCHEMA["properties"]["verification"]}.items()
                   if k != "chapter_md"},
    "required": [k for k in author.CHAPTER_SCHEMA["required"] if k != "chapter_md"] + ["verification"],
}

SEG_TASK = """זה קטע {k} מתוך {total} של {item} (מ-{t0} עד {t1} בהקלטה). כתוב את הקטע הזה בלבד, כחלק מפרק הקריאה המלא.
הסטודנט לא צופה בהקלטה - הקטע מחליף לו את הצפייה ואת הסיכום שהיה כותב במחברת. לכן:
- לפי הסדר שבו הדברים נאמרו. כל הגדרה, מספר, יחידה, נוסחה, הנחה, דגש ("זה למבחן"), סיפור שמסביר, הודעה של המרצה,
  ותרגיל (גם שיעורי בית / "נסו לבד") עם כל הנתונים וכל שלבי הפתרון. מה שלא נשמע - כתוב "(לא ברור בהקלטה)", לא לדלג.
- ההסבר המילולי הוא העיקר: שיבין את החומר מהטקסט לבד.
- כל שקף מצורף: אם יש בו תוכן - ![תיאור קצר](slide:N) במקום שבו מדברים עליו (השקף צולם בסוף מה שהוסבר עליו), לפי סדר
  המספרים, וכתוב במלל את מה שכתוב בו (נוסחאות כנוסחאות). שקף כפול לקודם / ריק / מצלמה בלי תוכן - ב-skipped עם הסיבה.
  תרגיל שנפרש על כמה שקפים - כתוב אותו במלל המלא, עם השקף העיקרי.
- אל תכתוב מבוא, סיכום או "🔁 תזכורת" לקטע. נושא חדש = כותרת ##, תת-נושא = ###. המשך של אותו נושא - בלי כותרת
  חדשה (לא "המשך ..."). {cont}
- אל תוסיף תוכן שלא בהקלטה ולא בשקפים. טעות של המרצה - השאר מה שאמר והוסף > ⚠️ עם הנכון.
- לפני שאתה מחזיר: ודא שכל מספר שנאמר בקטע מופיע, וכל שקף מופיע או נמצא ב-skipped.
{feedback}"""

META_TASK = """לפניך פרק הקריאה המלא של {item}. אל תכתוב אותו מחדש. החזר רק:
- title קצר לשיעור, topics (נושאי הפרק לפי הסדר), glossary, course_facts / exam_type / grade_weights רק ממה שכתוב בפרק,
  syllabus_covered.
- questions: {quiz}
- verification: fixes = [] , uncertain = טענות בפרק שכדאי לוודא מול המרצה (קצר)."""


def spoken(text):
    """The words said in a transcript piece: no snapshot markers, no time stamps."""
    return "\n".join(STAMP.sub("", x) for x in text.splitlines() if x.strip() and not MARK.match(x.strip()))


def split(transcript):
    """[{text, frames, t0, t1}] in recording order; a snapshot marker closes what was explained before it."""
    segs, cur = [], {"text": "", "frames": [], "t0": "00:00", "t1": ""}
    for block in re.split(r"\n\s*\n", transcript or ""):
        b = block.strip()
        if not b:
            continue
        cur["text"] += b + "\n\n"
        m = MARK.match(b)
        if m:
            cur["frames"].append(int(m.group(1)))
            cur["t1"] = m.group(2)
        else:
            st = re.match(r"^\[([0-9:]+)\]", b)
            if st:
                cur["t1"] = st.group(1)
        if len(cur["frames"]) >= MAX_FRAMES or len(cur["text"]) >= MAX_CHARS:
            segs.append(cur)
            cur = {"text": "", "frames": [], "t0": cur["t1"], "t1": cur["t1"]}
    if cur["text"].strip():
        if segs and not cur["frames"] and len(spoken(cur["text"])) < 1500:
            segs[-1]["text"] += cur["text"]  # a short tail joins the last segment
            segs[-1]["t1"] = cur["t1"]
        else:
            segs.append(cur)
    return segs


def numbers(text):
    """Numbers worth checking: 2+ digits or a decimal point (not time stamps)."""
    text = re.sub(r"\b\d{1,2}:\d{2}(:\d{2})?\b", " ", text)
    return {x.replace(",", ".") for x in re.findall(r"\d+(?:[.,]\d+)?", text) if "." in x or "," in x or len(x) >= 2}


def _norm(md):
    return re.sub(r"[{}\\ , ]|\\,", "", md).replace("{,}", ".")


REPEATABLE = re.compile(r"^(דוגמה|תרגיל|פתרון|סיכום)\b")


def _key(h):
    return re.sub(r"\s*\((המשך|חלק \S+)\)\s*$", "", h).strip()


def tidy(md):
    """Joins the segments into one chapter: a "🔁 תזכורת" only at the very start, and a heading that repeats an earlier
    one (or a bare "המשך ...") is dropped - its text simply continues the section (P4 of linear, 10/12/2026)."""
    out, seen, skip = [], set(), False
    for line in md.split("\n"):
        m = re.match(r"^(#{2,3})\s+(.+?)\s*$", line)
        if m:
            h = _key(m.group(2))
            skip = False
            if "🔁" in h and (out and any(x.strip() for x in out)):
                skip = True
                continue
            if h in seen and not REPEATABLE.match(h):
                continue
            seen.add(h)
        if not skip:
            out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def check(seg, md, skipped):
    """What is missing from a written segment ([] = passes)."""
    bad = []
    refs = [int(n) for n in re.findall(r"\(slide:(\d+)\)", md)]
    gone = [n for n in seg["frames"] if n not in refs and n not in {s["n"] for s in skipped}]
    if gone:
        bad.append(f"שקפים שלא הופיעו ולא הוסברו ב-skipped: {gone}")
    if any(b < a for a, b in zip(refs, refs[1:])):
        bad.append(f"השקפים לא לפי הסדר: {refs}")
    said = len(spoken(seg["text"]))
    if said > 800 and len(md) < MIN_RATIO * said:
        bad.append(f"הטקסט קצר מדי ({len(md)} תווים מול {said} שנאמרו) - חסרים פרטים, הסברים או שלבי פתרון")
    nums = numbers(spoken(seg["text"]))
    flat = _norm(md)
    miss = sorted(n for n in nums if n.replace(".", "") not in flat.replace(".", ""))
    if nums and len(miss) > (1 - MIN_NUMBERS) * len(nums):
        bad.append("מספרים שנאמרו ולא מופיעים: " + ", ".join(miss[:25]))
    if author.is_cut(md):
        bad.append("הטקסט נקטע באמצע משפט")
    return bad


def _parts(prompt, seg, slides):
    from google.genai import types
    parts = [types.Part.from_text(text=prompt), types.Part.from_text(text="=== התמלול של הקטע ===\n" + seg["text"])]
    for n in seg["frames"]:
        p = slides.get(n)
        if p and Path(p).exists():
            parts += [types.Part.from_text(text=f"שקף {n}:"),
                      types.Part.from_bytes(data=Path(p).read_bytes(), mime_type="image/webp")]
    return parts


def write(course, lesson, transcript, slides, previous_topics, log=print):
    """slides: [(n, path)]. Returns a chapter dict for hub.save_chapter (chapter_md + quiz + metadata)."""
    slides = dict(slides)
    segs = split(transcript)
    kind = author.KIND_NAME.get(lesson["kind"], "")
    item = f"{kind} {lesson.get('number') or ''} בקורס {course['name']}".strip()
    head = author.build_prompt(course, lesson, "", 0, previous_topics)
    out, failed, last_head = [], [], ""
    for k, seg in enumerate(segs, 1):
        log(f"כותב קטע {k}/{len(segs)} (שקפים {seg['frames'][0] if seg['frames'] else '-'}"
            f"–{seg['frames'][-1] if seg['frames'] else '-'})...")
        cont = (f"הכותרת האחרונה עד עכשיו: \"{last_head}\" - אם הקטע ממשיך את אותו נושא, המשך בלי לחזור עליה."
                if last_head else "זה תחילת הפרק.")
        feedback, best = "", None
        for attempt in range(3):
            prompt = head + "\n\n" + SEG_TASK.format(k=k, total=len(segs), item=item, t0=seg["t0"], t1=seg["t1"],
                                                     cont=cont, feedback=feedback)
            res = author._generate_json(_parts(prompt, seg, slides), author.SYSTEM, SEG_SCHEMA, "MEDIUM")
            md, skipped = (res.get("md") or "").strip(), res.get("skipped") or []
            bad = check(seg, md, skipped)
            if best is None or len(bad) < len(best[2]) or (len(bad) == len(best[2]) and len(md) > len(best[0])):
                best = (md, skipped, bad)
            if not bad:
                break
            log(f"קטע {k}: {'; '.join(bad)[:200]} - כותב שוב")
            feedback = "בטיוטה הקודמת של הקטע הזה חסר: " + " | ".join(bad) + ". כתוב את הקטע כולו מחדש, מלא."
        md, skipped, bad = best
        if bad:
            failed.append((k, seg, bad))
            md += (f"\n\n> ⚠️ **קטע {k} ({seg['t0']}–{seg['t1']} בהקלטה) לא עבר את הבדיקה האוטומטית:** "
                   + "; ".join(bad) + ". כדאי להשלים מההקלטה בדקות האלה.")
        heads = re.findall(r"^#{2,3}\s+(.+)$", md, re.M)
        last_head = heads[-1].strip() if heads else last_head
        out.append(md)
    chapter = tidy("\n\n".join(out))
    if failed:
        chapter = ("> ⚠️ **בדיקת שלמות:** " + "; ".join(f"קטע {k} ({s['t0']}–{s['t1']})" for k, s, _ in failed)
                   + " לא עבר את הבדיקה - הפירוט במקום עצמו בפרק.\n\n" + chapter)
    log("כותב שאלון ונושאים מהפרק המלא...")
    from google.genai import types
    quiz = ("10-12 שאלות אמריקאיות שמכסות את כל ההרצאה, לפי כל כללי השאלון." if lesson["kind"] == "lecture"
            else "רשימה ריקה (בתרגול אין שאלון).")
    meta = author._generate_json([types.Part.from_text(text=head + "\n\n" + META_TASK.format(item=item, quiz=quiz)
                                                       + "\n\n=== הפרק ===\n" + chapter)],
                                 author.SYSTEM, META_SCHEMA, "LOW")
    meta["chapter_md"] = chapter
    meta["questions"] = (meta.get("questions") or [])[:12] if lesson["kind"] == "lecture" else []
    meta["completeness"] = {"segments": len(segs), "failed": [k for k, _, _ in failed]}
    return author.validate(meta)
