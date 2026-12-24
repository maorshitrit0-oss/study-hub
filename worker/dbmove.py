"""Moving the app to the second Supabase project while the main one is blocked for its download quota (12–22/12/2026).
The database was copied with the management API (docs/HANDOFF.md); this moves the files of the "study" bucket:

  python dbmove.py export <dir>   main -> <dir> (every file except sources/ = original recordings) + manifest.json
  python dbmove.py import <dir>   <dir> -> the media project's "study" bucket (upsert), then checks every file is there
  python dbmove.py back <dir>     24/12/2026, the way back: every file of the media project's "study" bucket that main
                                  lacks (or has with another size) -> main (upsert), then checks every file is there

Nothing is ever deleted, in either project.
"""
import json
import mimetypes
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

MEDIA_URL = "https://zpjjrsgosphapghxlbsl.supabase.co"
BUCKET = "study"
SKIP = ("sources",)  # second path part (<user_id>/sources/...): the original recordings, 88 MB, not needed to study
# import only: course archives under materials/ (not read in the app) - the media project's storage is 1 GB in all
ARCHIVES = (".zip", ".7z", ".pptx")


def _archive(path):
    parts = path.split("/")
    return len(parts) > 2 and parts[1] == "materials" and path.lower().endswith(ARCHIVES)


def _walk(url, key, prefix=""):
    out, offset = [], 0
    h = {"apikey": key, "Authorization": f"Bearer {key}", "content-type": "application/json"}
    while True:
        r = requests.post(f"{url}/storage/v1/object/list/{BUCKET}", headers=h, timeout=120,
                          json={"prefix": prefix, "limit": 1000, "offset": offset, "sortBy": {"column": "name", "order": "asc"}})
        r.raise_for_status()
        items = r.json()
        for it in items:
            path = f"{prefix}/{it['name']}" if prefix else it["name"]
            if it.get("id") is None:
                out += _walk(url, key, path)
            else:
                out.append({"path": path, "size": int((it.get("metadata") or {}).get("size") or 0),
                            "type": (it.get("metadata") or {}).get("mimetype") or ""})
        if len(items) < 1000:
            return out
        offset += 1000


def export(d):
    url, key = os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"]
    d = Path(d)
    files = [f for f in _walk(url, key) if not (len(f["path"].split("/")) > 2 and f["path"].split("/")[1] in SKIP)]
    h = {"apikey": key, "Authorization": f"Bearer {key}"}

    def one(f):
        p = d / "files" / f["path"]
        if p.exists() and p.stat().st_size == f["size"]:
            return 0
        for k in range(8):  # 429 (rate limit) / 5xx: wait and try again
            r = requests.get(f"{url}/storage/v1/object/{BUCKET}/{f['path']}", headers=h, timeout=600)
            if r.status_code < 429 or k == 7:
                break
            time.sleep(2 ** k)
        r.raise_for_status()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(r.content)
        return len(r.content)

    with ThreadPoolExecutor(4) as ex:
        got = sum(ex.map(one, files))
    (d / "manifest.json").write_text(json.dumps(files, ensure_ascii=False))
    print(f"::notice title=Export::{len(files)} files, {sum(f['size'] for f in files) / 1e6:.0f} MB "
          f"({got / 1e6:.0f} MB downloaded now)", flush=True)


def import_(d):
    key = os.environ["MEDIA_SUPABASE_KEY"]
    d = Path(d)
    files = json.loads((d / "manifest.json").read_text())
    left = [f for f in files if _archive(f["path"])]
    files = [f for f in files if not _archive(f["path"])]
    print(f"::notice title=Archives left out::{len(left)} files, {sum(f['size'] for f in left) / 1e6:.0f} MB; "
          f"importing {len(files)} files, {sum(f['size'] for f in files) / 1e6:.0f} MB", flush=True)
    have = {f["path"]: f["size"] for f in _walk(MEDIA_URL, key)}
    todo = [f for f in files if have.get(f["path"]) != f["size"]]
    h = {"apikey": key, "Authorization": f"Bearer {key}", "x-upsert": "true"}

    def one(f):
        data = (d / "files" / f["path"]).read_bytes()
        ctype = f["type"] or mimetypes.guess_type(f["path"])[0] or "application/octet-stream"
        for k in range(8):  # 429 (rate limit) / 5xx: wait and try again
            r = requests.post(f"{MEDIA_URL}/storage/v1/object/{BUCKET}/{f['path']}", data=data,
                              headers={**h, "content-type": ctype}, timeout=600)
            if r.ok:
                return None
            time.sleep(2 ** k)
        return f"{f['path']}: {r.status_code} {r.text[:120]}"

    with ThreadPoolExecutor(4) as ex:
        errors = [e for e in ex.map(one, todo) if e]
    have = {f["path"]: f["size"] for f in _walk(MEDIA_URL, key)}
    missing = [f["path"] for f in files if have.get(f["path"]) != f["size"]]
    print(f"::notice title=Import::{len(todo)} uploaded, {len(errors)} errors, {len(files) - len(missing)}/{len(files)} "
          f"files in place", flush=True)
    for e in errors[:20]:
        print("ERROR", e)
    for m in missing[:20]:
        print("MISSING", m)
    sys.exit(1 if missing else 0)


def back(d):
    url, key, mkey = os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"], os.environ["MEDIA_SUPABASE_KEY"]
    src = _walk(MEDIA_URL, mkey)
    have = {f["path"]: f["size"] for f in _walk(url, key)}
    todo = [f for f in src if have.get(f["path"]) != f["size"]]
    print(f"::notice title=Back::{len(src)} files in media, {len(todo)} to copy ({sum(f['size'] for f in todo) / 1e6:.0f} MB)", flush=True)
    mh = {"apikey": mkey, "Authorization": f"Bearer {mkey}"}
    h = {"apikey": key, "Authorization": f"Bearer {key}", "x-upsert": "true"}

    def one(f):
        for k in range(8):
            r = requests.get(f"{MEDIA_URL}/storage/v1/object/{BUCKET}/{f['path']}", headers=mh, timeout=600)
            if r.ok or (400 <= r.status_code < 500 and r.status_code != 429):  # a refusal: no point waiting
                break
            time.sleep(2 ** k)
        if not r.ok:
            return f"GET {f['path']}: {r.status_code} {r.text[:120]}"
        ctype = f["type"] or mimetypes.guess_type(f["path"])[0] or "application/octet-stream"
        for k in range(8):
            u = requests.post(f"{url}/storage/v1/object/{BUCKET}/{f['path']}", data=r.content,
                              headers={**h, "content-type": ctype}, timeout=600)
            if u.ok:
                return None
            time.sleep(2 ** k)
        return f"PUT {f['path']}: {u.status_code} {u.text[:120]}"

    with ThreadPoolExecutor(4) as ex:
        errors = [e for e in ex.map(one, todo) if e]
    have = {f["path"]: f["size"] for f in _walk(url, key)}
    missing = [f["path"] for f in src if have.get(f["path"]) != f["size"]]
    print(f"::notice title=Back done::{len(todo) - len(errors)} copied, {len(errors)} errors, "
          f"{len(src) - len(missing)}/{len(src)} files in place", flush=True)
    for e in errors[:20]:
        print("ERROR", e)
    for m in missing[:20]:
        print("MISSING", m)
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    {"export": export, "import": import_, "back": back}[sys.argv[1]](sys.argv[2])
