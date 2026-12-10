"""Download meter (10/12/2026, his request: "never blocked again").

Supabase's free plan allows 5 GB of downloads (egress) a month per organization; above it every request of the app
returns 402 until the next billing cycle. The app itself (his reading) uses little; the worker is what downloads. So
every worker process counts the bytes it receives from Supabase (an httpx hook installed on import) and adds them to
system/egress_meter.json when it exits. queue_runner stops its background work for the rest of the cycle when the
worker passed BUDGET_GB - the app keeps working because the organization never reaches its quota.
"""
import atexit
import json
import os
import re
from collections import Counter
from datetime import date

import httpx

BUDGET_GB = 2.0                      # the worker's share of the 5 GB; his reading + videos stay far below the rest
CYCLE_DAY = {"zpjjrsgosphapghxlbsl": 12, "yreemrahsvdhdmlxxlpq": 22}   # day of month each organization's cycle starts
PATH = "system/egress_meter.json"
_seen = Counter()


def _ref():
    m = re.search(r"https://([a-z0-9]+)\.supabase\.co", os.environ.get("SUPABASE_URL", ""))
    return m.group(1) if m else "unknown"


def cycle_key(today=None):
    today = today or date.today()
    day = CYCLE_DAY.get(_ref(), 1)
    y, mo = today.year, today.month
    if today.day < day:
        y, mo = (y - 1, 12) if mo == 1 else (y, mo - 1)
    return f"{_ref()}:{y:04d}-{mo:02d}-{day:02d}"


def _hook(orig):
    def send(self, request, *a, **kw):
        r = orig(self, request, *a, **kw)
        if request.url.host.endswith(".supabase.co") and not kw.get("stream"):
            path = re.sub(r"[0-9a-f-]{36}|slide_\d+|\d{6,}", ":x", request.url.path)
            _seen[path] += r.num_bytes_downloaded
        return r
    return send


if not getattr(httpx.Client.send, "_metered", False):
    httpx.Client.send = _hook(httpx.Client.send)
    httpx.Client.send._metered = True


def _load(store):
    try:
        return json.loads(store.download(PATH).decode())
    except Exception:  # noqa: BLE001 - first run
        return {}


def used_gb(sb):
    return _load(sb.storage.from_("study")).get(cycle_key(), {}).get("total", 0) / 1e9 + sum(_seen.values()) / 1e9


def over_budget(sb):
    return used_gb(sb) >= BUDGET_GB


@atexit.register
def flush():
    total = sum(_seen.values())
    if not total or not os.environ.get("SUPABASE_SERVICE_KEY"):
        return
    try:
        from supabase import create_client
        store = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"]).storage.from_("study")
        data = _load(store)
        cur = data.setdefault(cycle_key(), {"total": 0, "paths": {}})
        cur["total"] += total
        for p, n in _seen.items():
            cur["paths"][p] = cur["paths"].get(p, 0) + n
        cur["paths"] = dict(sorted(cur["paths"].items(), key=lambda x: -x[1])[:40])
        for k in sorted(data)[:-3]:   # keep the last three cycles
            data.pop(k)
        _seen.clear()
        store.upload(PATH, json.dumps(data).encode(), {"content-type": "application/json", "upsert": "true"})
        print(f"::notice title=Downloads::{total / 1e6:.1f} MB this run, {cur['total'] / 1e9:.2f} GB this cycle "
              f"(budget {BUDGET_GB} GB)", flush=True)
    except Exception as e:  # noqa: BLE001 - never fail a job over the meter
        print(f"::warning title=Downloads meter::{str(e)[:200]}", flush=True)
