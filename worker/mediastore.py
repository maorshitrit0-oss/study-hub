"""The second storage (his own free Supabase organization "study-media", 12/11/2026): explainer videos and podcasts
live there, so they use its own 1 GB storage and 5 GB monthly download quota instead of the app's. Public bucket
"media" (no personal data: only the explainers, at random ids). lesson_media.storage_path = "m:<path>" for files here;
the app builds the public URL (web/src/lib/studio.ts). The key is the GitHub secret MEDIA_SUPABASE_KEY (never in code).
"""
import collections
import os

import requests

URL = "https://zpjjrsgosphapghxlbsl.supabase.co"
BUCKET = "media"
PREFIX = "m:"


def enabled():
    return bool(os.environ.get("MEDIA_SUPABASE_KEY"))


def _headers(ctype=None):
    key = os.environ["MEDIA_SUPABASE_KEY"]
    h = {"apikey": key, "Authorization": f"Bearer {key}", "x-upsert": "true"}
    if ctype:
        h["content-type"] = ctype
    return h


def upload(path, data, ctype):
    """Uploads and returns the storage_path to keep ("m:<path>")."""
    r = requests.post(f"{URL}/storage/v1/object/{BUCKET}/{path}", data=data, headers=_headers(ctype), timeout=600)
    r.raise_for_status()
    return PREFIX + path


def public_url(storage_path):
    return f"{URL}/storage/v1/object/public/{BUCKET}/{storage_path[len(PREFIX):]}"


def ping():
    """A request a day keeps the free project from pausing (paused after 7 idle days)."""
    r = requests.post(f"{URL}/storage/v1/object/list/{BUCKET}", json={"prefix": "", "limit": 1}, headers=_headers("application/json"), timeout=60)
    return r.status_code



def move_all():
    """Copies every ready studio file still in the app's storage to the media project, checks the copy (same size via
    the public URL), and only then points lesson_media.storage_path at it. The original stays (deleted only when he
    says so) - "never delete his study data"."""
    from supabase import create_client
    sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    rows = sb.table("lesson_media").select("id, kind, storage_path").eq("status", "ready").execute().data
    rows = [r for r in rows if r.get("storage_path") and not r["storage_path"].startswith(PREFIX)]
    moved = failed = 0
    for r in rows:
        path = r["storage_path"]
        try:
            data = sb.storage.from_("study").download(path)
            ctype = "audio/mpeg" if path.endswith(".mp3") else "video/mp4" if path.endswith(".mp4") else "application/octet-stream"
            new = upload(path, data, ctype)
            h = requests.head(public_url(new), timeout=60)
            if h.status_code != 200 or int(h.headers.get("content-length", -1)) != len(data):
                raise RuntimeError(f"check failed: {h.status_code} {h.headers.get('content-length')} != {len(data)}")
            sb.table("lesson_media").update({"storage_path": new}).eq("id", r["id"]).execute()
            moved += 1
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"::warning title=Media move::{path}: {str(e)[:200]}", flush=True)
    print(f"::notice title=Media move::{moved} moved and checked, {failed} failed, originals kept", flush=True)



def drop_originals():
    """He checked the moved files play and wrote "למחוק את המקוריים" (12/11/2026): removes the app-storage original of
    every item already served from the media project - each one only after its copy answers again on the public URL."""
    from supabase import create_client
    sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    rows = [m for m in sb.table("lesson_media").select("storage_path").execute().data if (m.get("storage_path") or "").startswith(PREFIX)]
    gone = kept = 0
    for m in rows:
        if requests.head(public_url(m["storage_path"]), timeout=60).status_code != 200:
            kept += 1
            continue
        try:
            sb.storage.from_("study").remove([m["storage_path"][len(PREFIX):]])
            gone += 1
        except Exception as e:  # noqa: BLE001
            kept += 1
            print(f"::warning title=Media originals::{str(e)[:150]}", flush=True)
    print(f"::notice title=Media originals::{gone} removed from the app storage, {kept} kept", flush=True)


def _list(prefix=""):
    out, offset = [], 0
    while True:
        r = requests.post(f"{URL}/storage/v1/object/list/{BUCKET}", json={"prefix": prefix, "limit": 1000, "offset": offset},
                          headers=_headers("application/json"), timeout=60)
        r.raise_for_status()
        items = r.json()
        for it in items:
            p = f"{prefix}/{it['name']}" if prefix else it["name"]
            if it.get("id") is None:
                out += _list(p)
            else:
                out.append((p, int((it.get("metadata") or {}).get("size") or 0), it.get("updated_at") or ""))
        if len(items) < 1000:
            return out
        offset += 1000


def remove(paths):
    for i in range(0, len(paths), 100):
        requests.delete(f"{URL}/storage/v1/object/{BUCKET}", json={"prefixes": paths[i:i + 100]},
                        headers=_headers("application/json"), timeout=60).raise_for_status()


def clean(sb):
    """Files no lesson_media row points at any more (a video made again leaves the old file behind) are removed - he
    approved 23/11/2026 ("סרטון שנוצר מחדש, הקובץ הישן... אפשר למחוק"). Files from the last 3 hours are left alone (a
    video being saved right now)."""
    from datetime import datetime, timedelta, timezone
    used = {m["storage_path"][len(PREFIX):] for m in sb.table("lesson_media").select("storage_path").execute().data
            if (m.get("storage_path") or "").startswith(PREFIX)}
    young = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    gone = [(p, s) for p, s, u in _list() if p not in used and u and u < young]
    if gone:
        remove([p for p, _ in gone])
    print(f"::notice title=Media clean::{len(gone)} old files removed ({sum(s for _, s in gone) // 2**20} MB)", flush=True)


# 23/11/2026: the media project went over its 5 GB monthly download (his mail). Slides with a voice need far less.
SMALL = ["-vf", "fps=5,scale=960:540,setsar=1,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-tune", "stillimage",
         "-crf", "29", "-g", "50", "-c:a", "aac", "-b:a", "40k", "-ar", "24000", "-ac", "1", "-movflags", "+faststart"]


def shrink(sb, limit=60):
    """Every ready video re-encoded with SMALL; it replaces itself only when the new file is at most 70% of the old one
    and plays the same length."""
    import subprocess
    import tempfile
    from pathlib import Path
    import media
    sizes = {p: s for p, s, _ in _list()}
    rows = [m for m in sb.table("lesson_media").select("id, storage_path").eq("status", "ready").execute().data
            if (m.get("storage_path") or "").startswith(PREFIX) and m["storage_path"].endswith(".mp4")]
    rows.sort(key=lambda m: -sizes.get(m["storage_path"][len(PREFIX):], 0))
    saved = done = 0
    for m in rows[:limit]:
        path = m["storage_path"][len(PREFIX):]
        old = sizes.get(path, 0)
        if old < 2 * 2**20:
            continue
        d = Path(tempfile.mkdtemp())
        src, dst = d / "a.mp4", d / "b.mp4"
        try:
            src.write_bytes(requests.get(public_url(m["storage_path"]), timeout=600).content)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), *SMALL, str(dst)], check=True, timeout=1800)
            if dst.stat().st_size <= 0.7 * src.stat().st_size and abs(media.duration(str(dst)) - media.duration(str(src))) < 1.5:
                upload(path, dst.read_bytes(), "video/mp4")
                saved += src.stat().st_size - dst.stat().st_size
                done += 1
        except Exception as e:  # noqa: BLE001
            print(f"::warning title=Media shrink::{path}: {str(e)[:150]}", flush=True)
    print(f"::notice title=Media shrink::{done} videos smaller, {saved // 2**20} MB saved", flush=True)


def sample():
    """Which moved items to open for a check (no download): course, lesson, kind, length."""
    from supabase import create_client
    sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    names = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").execute().data}
    les = {l["id"]: (l["kind"], l.get("number"), l.get("title") or "") for l in sb.table("lessons").select("id, kind, number, title").execute().data}
    for m in sb.table("lesson_media").select("course_id, kind, storage_path, duration_sec, lesson_ids").eq("status", "ready").execute().data:
        if (m.get("storage_path") or "").startswith(PREFIX):
            l = les.get((m.get("lesson_ids") or [""])[0], ("?", None, ""))
            print(f"::notice title=Moved::{names.get(m['course_id'])} | {l[0]} {l[1]} {l[2][:40]} | {m['kind']} | {round((m.get('duration_sec') or 0) / 60)} min", flush=True)


def sizes():
    """Every ready studio item with its file size, by course (his request 30/11/2026, to choose what to delete)."""
    from supabase import create_client
    sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    size = {p: s for p, s, _ in _list()}
    names = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").execute().data}
    les = {l["id"]: l for l in sb.table("lessons").select("id, kind, number, title").execute().data}
    rows = sb.table("lesson_media").select("id, course_id, kind, storage_path, duration_sec, lesson_ids, created_at") \
        .eq("status", "ready").execute().data
    by = {}
    for m in rows:
        sp = m.get("storage_path") or ""
        mb = size.get(sp[len(PREFIX):], 0) / 2**20 if sp.startswith(PREFIX) else 0
        l = les.get((m.get("lesson_ids") or [""])[0], {})
        by.setdefault(names.get(m["course_id"], "?"), []).append((l.get("kind"), l.get("number"), (l.get("title") or "")[:45],
                                                                   m["kind"], round((m.get("duration_sec") or 0) / 60), mb, m["id"]))
    total = 0
    for c, items in sorted(by.items()):
        s = sum(i[5] for i in items)
        total += s
        print(f"=== {c}: {len(items)} items, {s:.0f} MB", flush=True)
        for k, n, t, kind, mins, mb, i in sorted(items, key=lambda x: (str(x[0]), x[1] or 0)):
            print(f"  {k} {n} | {t} | {kind} | {mins} min | {mb:.1f} MB | {i[:8]}", flush=True)
    print(f"=== TOTAL {total:.0f} MB, files in bucket {len(size)} ({sum(size.values()) / 2**20:.0f} MB)", flush=True)


def dedupe(apply=False):
    """His rule 30/11/2026: one video per lecture (each lecture part, each study session "מפגש N") and per lab experiment -
    the newest ready one (the app already shows only the newest). Deleted: older videos of the same lesson, videos of
    practices / merged completions / lessons that no longer exist, every podcast, and waiting items for a lesson that
    already has its video or should not get one. "examples" rows are kept. Files are removed with the rows."""
    from supabase import create_client
    sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    size = {p: s for p, s, _ in _list()}
    names = {c["id"]: c["name"] for c in sb.table("courses").select("id, name").execute().data}
    les = {l["id"]: l for l in sb.table("lessons").select("id, kind, number, title").execute().data}
    rows = sb.table("lesson_media").select("id, course_id, kind, status, storage_path, lesson_ids, created_at").execute().data

    def ok(l):
        return l and (l["kind"] in ("lecture", "lab") or (l.get("title") or "").startswith("מפגש "))

    keep, drop = set(), []
    newest = {}
    for m in rows:
        l = les.get((m.get("lesson_ids") or [""])[0])
        if m["kind"] == "video" and m["status"] == "ready" and ok(l):
            if l["id"] not in newest or m["created_at"] > newest[l["id"]]["created_at"]:
                newest[l["id"]] = m
    keep = {m["id"] for m in newest.values()}
    for m in rows:
        if m["kind"] == "examples" or m["id"] in keep:
            continue
        l = les.get((m.get("lesson_ids") or [""])[0])
        if m["kind"] == "video" and m["status"] != "ready" and ok(l) and l["id"] not in newest:
            continue  # a lecture still waiting for its first video
        drop.append((m, l))
    mb = 0
    by = collections.Counter()
    for m, l in drop:
        sp = m.get("storage_path") or ""
        f = size.get(sp[len(PREFIX):], 0) / 2**20 if sp.startswith(PREFIX) else 0
        mb += f
        by[names.get(m["course_id"], "?")] += 1
        why = "old copy" if l and l["id"] in newest else ("no lesson" if not l else f"{l['kind']} {(l.get('title') or '')[:30]}")
        print(f"  drop {names.get(m['course_id'], '?')[:20]} | {m['kind']} {m['status']} | {why} | {f:.1f} MB | {m['id'][:8]}", flush=True)
    kept = collections.Counter(names.get(m["course_id"], "?") for m in newest.values())
    for c in sorted(set(kept) | set(by)):
        print(f"=== {c}: keep {kept[c]} videos, drop {by[c]}", flush=True)
    print(f"=== {'DELETING' if apply else 'DRY RUN'}: {len(drop)} rows, {mb:.0f} MB", flush=True)
    if apply and drop:
        files = [(m.get("storage_path") or "")[len(PREFIX):] for m, _ in drop if (m.get("storage_path") or "").startswith(PREFIX)]
        ids = [m["id"] for m, _ in drop]
        for i in range(0, len(ids), 100):
            sb.table("lesson_media").delete().in_("id", ids[i:i + 100]).execute()
        if files:
            remove(files)
        print(f"::notice title=Media dedupe::{len(ids)} items deleted, {len(files)} files ({mb:.0f} MB)", flush=True)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["drop-originals"]:
        drop_originals()
    if sys.argv[1:] == ["sample"]:
        sample()
    if sys.argv[1:] == ["probe"]:  # 04/12: do the videos play? (2 bytes of one real video, as a browser asks)
        from supabase import create_client
        sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
        m = sb.table("lesson_media").select("storage_path").eq("status", "ready").like("storage_path", PREFIX + "%").limit(1).execute().data
        r = requests.get(public_url(m[0]["storage_path"]), headers={"Range": "bytes=0-1"}, timeout=60)
        print(f"::notice title=Video probe::{r.status_code} {r.headers.get('content-type')} {r.text[:200] if r.status_code >= 400 else ''}", flush=True)
        a = requests.get(f"{URL}/storage/v1/object/{BUCKET}/{m[0]['storage_path'][len(PREFIX):]}", headers={**_headers(), "Range": "bytes=0-1"}, timeout=60)
        print(f"::notice title=Video probe (service key)::{a.status_code} {a.text[:120] if a.status_code >= 400 else ''}", flush=True)
    if sys.argv[1:] == ["probe-api"]:  # 04/12: is the media project's database / auth reachable during its block?
        for path in ("/rest/v1/", "/auth/v1/admin/users?per_page=1", "/storage/v1/bucket"):
            r = requests.get(URL + path, headers={"apikey": os.environ["MEDIA_SUPABASE_KEY"]}, timeout=60)
            print(f"::notice title=Media API::{path} {r.status_code} {r.text[:160]}", flush=True)
    if sys.argv[1:] == ["sizes"]:
        sizes()
    if sys.argv[1:2] == ["dedupe"]:
        dedupe(sys.argv[2:] == ["apply"])
    if sys.argv[1:] == ["move"]:
        move_all()
    if sys.argv[1:] == ["test"]:
        print("ping", ping())
        p = upload("test/hello.txt", b"hello", "text/plain")
        r = requests.get(public_url(p), timeout=60)
        print("upload", p, "public read", r.status_code, r.text[:20])