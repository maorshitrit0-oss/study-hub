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

BUDGET_GB = 3.0   # the worker's share of the 5 GB (estimate: 16 recordings a week ≈ 1–1.5 GB/month, x2 margin;
                  # checked against the meter after the first week). His reading + videos ≈ 0.3–1 GB/month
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


def warn(sb):
    """One push at 80% and one at 100% of the budget per cycle (his request 10/12: "tell me, so I understand why"),
    with what used the most. Returns the level reached: 0, 80 (saving mode) or 100 (background work stops)."""
    store = sb.storage.from_("study")
    data = _load(store)
    cur = data.get(cycle_key(), {})
    used = cur.get("total", 0) / 1e9
    level = 100 if used >= BUDGET_GB else 80 if used >= 0.8 * BUDGET_GB else 0
    if level and not cur.get(f"pushed{level}"):
        top = sorted(cur.get("paths", {}).items(), key=lambda x: -x[1])[:3]
        what = "; ".join(f"{p.rsplit('/', 2)[-2] if p.count('/') > 2 else p} {n / 1e6:.0f}MB" for p, n in top)
        body = (f"הרובוט הוריד {used:.1f} מתוך {BUDGET_GB:.0f} GB החודש. הכי הרבה: {what}. "
                + ("בדיקות הרקע עוצרות עד תחילת החודש הבא; הקלטות חדשות ממשיכות להיות מעובדות, והאתר עובד כרגיל."
                   if level == 100 else "עברתי למצב חיסכון: רק הקלטות חדשות מעובדות, בדיקות הרקע ממתינות. "
                   "אתה לא צריך לעשות כלום, והאתר עובד כרגיל."))
        try:
            import notify
            uid = sb.table("courses").select("user_id").limit(1).execute().data[0]["user_id"]
            notify.send(sb, uid, f"📶 תקציב ההורדות {level}%", body)
        except Exception as e:  # noqa: BLE001
            print(f"::warning title=Downloads::push failed: {str(e)[:150]}", flush=True)
        cur[f"pushed{level}"] = True
        data[cycle_key()] = cur
        store.upload(PATH, json.dumps(data).encode(), {"content-type": "application/json", "upsert": "true"})
    return level
