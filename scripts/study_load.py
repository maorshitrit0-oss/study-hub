"""Load a course's study track (his plan 06/12/2026) from chapters/study_<name>/ into the database.

  python scripts/study_load.py chapters/study_waves <course_id> <user_id> [--dry]

Files (all optional):
  NN_*.md   documents: "key: / lecture: / ord: / title:" lines, "---", the markdown. Several per file split by a "===" line.
  30_types.md  "## TYPE <lecture> | <name>" + the recipe card. Types are numbered T1, T2, ... in file order.
  40_bank.md   "## EX <id-prefix> | <level> | T<n> [| <lecture|practice>N]" (an existing exercise: data table, hints,
               sanity check are added; the lesson moves if given) or "## NEW <lecture|practice>N | <level> | T<n> | <title>"
               (a new exercise with "### שאלה" and "### פתרון"). Sections: נתונים, רמז 1-3, בדיקה.
Runs through the Supabase Management API (the token is added by this environment's proxy). Idempotent: running it
again replaces what it added before, keeps his statuses and "done" marks.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

# The database the app uses now (12-22/12/2026 the app runs from the media project - web/src/lib/supabase/target.ts).
_TARGET = (Path(__file__).resolve().parent.parent / "web/src/lib/supabase/target.ts").read_text(encoding="utf-8")
REF = "zpjjrsgosphapghxlbsl" if re.search(r'DB_TARGET = "media"', _TARGET) else "yreemrahsvdhdmlxxlpq"
LEVEL = {1: "🟢 רמה 1 · ", 2: "🔵 רמה 2 · ", 3: "🟣 רמה 3 · ", 4: "🔴 רמה 4 · "}
DATA = "\n\n**📋 נתונים:**\n\n"
SANITY = "\n\n### 🔎 בדיקת שפיות\n\n"
TAG = "$zq7w$"


def q(sql: str):
    body = json.dumps({"query": sql}, ensure_ascii=False).encode()
    out = subprocess.run(["curl", "-sS", "-m", "600", "-X", "POST", f"https://api.supabase.com/v1/projects/{REF}/database/query",
                          "-H", "content-type: application/json", "--data-binary", "@-"], input=body, capture_output=True, check=True)
    res = json.loads(out.stdout or b"null")
    if isinstance(res, dict) and res.get("message"):
        raise SystemExit(res["message"])
    return res


def lit(s):
    if s is None:
        return "null"
    assert TAG not in s
    return f"{TAG}{s}{TAG}"


def sections(block: str) -> dict:
    out, cur, name = {}, [], None
    for line in block.split("\n"):
        m = re.match(r"^### (.+)$", line)
        if m:
            if name:
                out[name] = "\n".join(cur).strip()
            name, cur = m.group(1).strip(), []
        else:
            cur.append(line)
    if name:
        out[name] = "\n".join(cur).strip()
    return out


def main():
    folder, course, user = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    dry = "--dry" in sys.argv
    sql = []
    # documents
    for f in sorted(folder.glob("*.md")):
        if f.name.startswith(("30_", "40_")):
            continue
        for part in f.read_text(encoding="utf-8").split("\n===\n"):
            head, md = part.split("\n---\n", 1)
            meta = dict(re.findall(r"^(\w+):[ \t]*(.*)$", head, re.M))
            lec = meta.get("lecture", "").strip()
            sql.append(f"""insert into study_docs (user_id, course_id, key, lecture, title, md, ord)
  values ('{user}', '{course}', {lit(meta['key'].strip())}, {lec or 'null'}, {lit(meta['title'].strip())}, {lit(md.strip())}, {int(meta.get('ord') or 0)})
  on conflict (course_id, key) do update set lecture = excluded.lecture, title = excluded.title, md = excluded.md, ord = excluded.ord;""")
    # question types
    types = []
    tf = folder / "30_types.md"
    if tf.exists():
        for k, blk in enumerate(re.split(r"^## TYPE ", tf.read_text(encoding="utf-8"), flags=re.M)[1:]):
            first, recipe = blk.split("\n", 1)
            lec, name = [x.strip() for x in first.split("|", 1)]
            types.append(name)
            sql.append(f"""insert into study_types (user_id, course_id, lecture, name, recipe_md, ord)
  values ('{user}', '{course}', {int(lec)}, {lit(name)}, {lit(recipe.strip())}, {k})
  on conflict (course_id, name) do update set lecture = excluded.lecture, recipe_md = excluded.recipe_md, ord = excluded.ord;""")
    # exercise bank
    bf = folder / "40_bank.md"
    if bf.exists():
        lessons = {f"{r['kind']}{r['number']}": r["id"] for r in q(
            f"select id, kind, number from lessons where course_id = '{course}' and kind in ('lecture', 'practice')")}
        for blk in re.split(r"^## ", bf.read_text(encoding="utf-8"), flags=re.M)[1:]:
            first, rest = blk.split("\n", 1)
            head = [x.strip() for x in first.split("|")]
            s = sections(rest)
            hints = "\n\n".join(f"💡 רמז {n}: {s[f'רמז {n}']}" for n in (1, 2, 3) if s.get(f"רמז {n}"))
            topic = types[int(head[2].lstrip("T")) - 1]
            level = int(head[1])
            if head[0].startswith("EX "):
                pre = head[0][3:].strip()
                row = q(f"select id, title, question_md, solution_md from exercises where course_id = '{course}' and id::text like '{pre}%'")
                assert len(row) == 1, (pre, len(row))
                row = row[0]
                title = LEVEL[level] + re.sub(r"^(🟢|🔵|🟣|🔴) רמה \d · ", "", row["title"] or "תרגיל")
                question = row["question_md"].split(DATA)[0] + (DATA + s["נתונים"] if s.get("נתונים") else "")
                sol = row["solution_md"] or ""
                sol = sol.split(SANITY)[0]
                sol = "\n\n".join(b for b in re.split(r"\n{2,}", sol) if not re.match(r"^💡 רמז \d", b))
                sol = "\n\n".join(x for x in (hints, sol.strip()) if x) + (SANITY + s["בדיקה"] if s.get("בדיקה") else "")
                move = f", lesson_id = '{lessons[head[3]]}'" if len(head) > 3 and head[3] else ""
                sql.append(f"""update exercises set title = {lit(title)}, topic = {lit(topic)}, question_md = {lit(question)},
  solution_md = {lit(sol)}{move} where id = '{row['id']}';""")
            else:
                lesson = lessons[head[0][4:].strip()]
                title = LEVEL[level] + head[3]
                question = s["שאלה"] + (DATA + s["נתונים"] if s.get("נתונים") else "")
                sol = "\n\n".join(x for x in (hints, s["פתרון"]) if x) + (SANITY + s["בדיקה"] if s.get("בדיקה") else "")
                sql.append(f"""with u as (update exercises set topic = {lit(topic)}, question_md = {lit(question)}, solution_md = {lit(sol)}
    where course_id = '{course}' and title = {lit(title)} returning id)
  insert into exercises (user_id, course_id, lesson_id, source, ord, title, question_md, solution_md, topic)
  select '{user}', '{course}', '{lesson}', 'lesson', 50, {lit(title)}, {lit(question)}, {lit(sol)}, {lit(topic)}
  where not exists (select 1 from u);""")
    print(f"{len(sql)} statements", flush=True)
    if dry:
        print("\n".join(sql)[:3000])
        return
    for k in range(0, len(sql), 8):
        q("begin;\n" + "\n".join(sql[k:k + 8]) + "\ncommit;")
    print("loaded", flush=True)


if __name__ == "__main__":
    main()
