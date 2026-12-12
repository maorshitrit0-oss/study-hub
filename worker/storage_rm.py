"""Removes files he approved (12/12/2026: "כן, תמחק") from the project the app uses now, from a JSON spec:
  {"videos": [{"bucket": "...", "path": "..."}],            files no row points at (checked before)
   "dup_materials": [{"drop": "<material id>", "keep": "<material id>"}]}  same file uploaded twice: exercises /
                                                              entry reports move to "keep", then the duplicate row + file go
  python storage_rm.py <spec.json>
"""
import json
import os
import sys

import requests
from supabase import create_client

URL, KEY = os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"]
H = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "content-type": "application/json"}


def rm(bucket, paths):
    r = requests.delete(f"{URL}/storage/v1/object/{bucket}", json={"prefixes": paths}, headers=H, timeout=60)
    r.raise_for_status()
    return len(r.json())


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    sb = create_client(URL, KEY)
    n = 0
    for v in spec.get("videos", []):
        used = sb.table("lesson_media").select("id").in_("storage_path", [v["path"], "m:" + v["path"]]).execute().data
        if used:
            print(f"KEPT (in use) {v['path']}")
            continue
        n += rm(v["bucket"], [v["path"]])
    for d in spec.get("dup_materials", []):
        a = sb.table("materials").select("id, storage_path").eq("id", d["drop"]).execute().data
        b = sb.table("materials").select("id, storage_path").eq("id", d["keep"]).execute().data
        if not a or not b or a[0]["storage_path"] == b[0]["storage_path"]:
            print(f"SKIP {d}")
            continue
        for t in ("exercises", "entry_reports"):
            sb.table(t).update({"material_id": d["keep"]}).eq("material_id", d["drop"]).execute()
        sb.table("materials").delete().eq("id", d["drop"]).execute()
        n += rm("study", [a[0]["storage_path"]])
    print(f"::notice title=Removed::{n} files", flush=True)


if __name__ == "__main__":
    main()
