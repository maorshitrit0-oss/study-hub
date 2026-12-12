"""Joins several recordings into ONE lesson at his request (12/12/2026, linear practice 6: "תאחד את שלושתם ביחד ...
תוסיף את הקישורים"). Each recording becomes a part ("# חלק א/ב/ג") with its own link; its board pictures are copied
after the kept lesson's ones (hub.carry_slides); exercises, glossary, facts and questions move to the kept lesson; the
other rows are removed. A backup of all rows is saved first: <user>/lessons/<keep>/merge_backup.json.

  python merge_lessons.py <keep_id> <id_part_a>,<id_part_b>,...   (parts in reading order; keep_id among them)
"""
import json
import re
import sys

import hub

HEB = "אבגדהוזחטי"


def main():
    keep_id, order = sys.argv[1], sys.argv[2].split(",")
    assert keep_id in order and len(set(order)) == len(order) > 1
    sb = hub.db()
    rows = {r["id"]: r for r in sb.table("lessons").select("*").in_("id", order).execute().data}
    assert len(rows) == len(order), "lesson missing"
    keep = rows[keep_id]
    assert len({r["course_id"] for r in rows.values()}) == 1
    store = sb.storage.from_(hub.BUCKET)
    store.upload(f"{keep['user_id']}/lessons/{keep_id}/merge_backup.json",
                 json.dumps(list(rows.values()), ensure_ascii=False, default=str).encode(),
                 {"content-type": "application/json", "upsert": "true"})
    have = [int(m.group(1)) for f in store.list(f"{keep['user_id']}/lessons/{keep_id}", {"limit": 1000})
            if (m := re.match(r"slide_(\d+)\.webp$", f.get("name") or ""))]
    keep["slide_count"] = max([keep.get("slide_count") or 0, *have])
    links, parts, trans, topics, summ = [], [], [], [], []
    for k, i in enumerate(order):
        r = rows[i]
        name = f"חלק {HEB[k]} – " + ", ".join((r.get("topics") or [])[:2])
        md = (r.get("chapter_md") or "").strip()
        if i != keep_id:
            md = hub.carry_slides(sb, r, keep, md)
        url = r.get("source_url") or ""
        links.append(f"[{name}]({url})" if url else name)
        parts.append(f"# {name}\n\n" + (f"> 🔗 [ההקלטה של החלק הזה]({url})\n\n" if url else "") + md)
        trans.append(f"===== {name} =====\n{r.get('transcript') or ''}")
        topics += [t for t in (r.get("topics") or []) if t not in topics]
        if r.get("summary_md"):
            summ.append(f"### {name}\n\n{r['summary_md']}")
    head = (f"> 🔗 התרגול הזה נבנה מ-{len(order)} הקלטות (אוחדו לבקשתך, 12/12/2026):\n"
            + "\n".join(f"> - {x}" for x in links) + "\n\n")
    upd = {"chapter_md": head + "\n\n---\n\n".join(parts), "transcript": "\n\n".join(trans), "topics": topics,
           "slide_count": keep["slide_count"], "read_at": keep.get("read_at") or next(
               (rows[i]["read_at"] for i in order if rows[i].get("read_at")), None)}
    if summ:
        upd["summary_md"] = "\n\n".join(summ)
    sb.table("lessons").update(upd).eq("id", keep_id).execute()
    others = [i for i in order if i != keep_id]
    for t, col in (("exercises", "lesson_id"), ("exercises", "fits_lesson_id"), ("glossary", "lesson_id"),
                   ("course_facts", "lesson_id"), ("questions", "lesson_id")):
        sb.table(t).update({col: keep_id}).in_(col, others).execute()
    for m in sb.table("lesson_media").select("id, lesson_ids").execute().data:
        ids = m.get("lesson_ids") or []
        if set(ids) & set(others):
            new = list(dict.fromkeys(keep_id if x in others else x for x in ids))
            sb.table("lesson_media").update({"lesson_ids": new}).eq("id", m["id"]).execute()
    sb.table("lessons").delete().in_("id", others).execute()
    print(f"::notice title=Merged::{len(order)} recordings -> {keep_id[:8]} ({len(upd['chapter_md'])} chars, "
          f"slides {keep['slide_count']})", flush=True)


if __name__ == "__main__":
    main()
