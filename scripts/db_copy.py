"""Copies the study-hub database (every public table of the main project) into the second project, with the Supabase
management API (a personal access token saved as a network secret of the cloud environment "study-hub", host
api.supabase.com - run from a Claude session there). 04/12/2026, docs/HANDOFF.md.

  python scripts/db_copy.py            copy what is missing (resumes by primary key), then compare every table (md5)
  python scripts/db_copy.py --fresh    empty ONLY these tables in the media project first, then copy + compare
                                       (the switch on 12/12: main is the source until then)
  python scripts/db_copy.py --check    compare only
  --to-main                            the other way, media -> main (24/12/2026: media over its storage quota; main's
                                       tables were first copied to schema backup_main_2412 in main)
The table list always comes from main, so the other tables of the media project (his finance app, inv_*) are never
touched; without --to-main nothing is written to main.
"""
import json, os, subprocess, sys, tempfile
M, D = "yreemrahsvdhdmlxxlpq", "zpjjrsgosphapghxlbsl"
def q(sql, ref):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"query": sql}, f, ensure_ascii=False)
    out = subprocess.run(["curl", "-sS", "-m", "600", "-X", "POST", f"https://api.supabase.com/v1/projects/{ref}/database/query",
                          "-H", "content-type: application/json", "--data-binary", "@" + f.name], capture_output=True, text=True).stdout
    os.unlink(f.name)
    try:
        d = json.loads(out)
    except Exception:
        sys.exit(f"BAD {out[:300]}")
    if isinstance(d, dict):
        sys.exit(f"ERR {str(d)[:400]}")
    return d
flags = [a for a in sys.argv[1:] if a.startswith("--")]
MAIN = M  # the study tables are the public tables of main (media also holds his finance app)
if "--to-main" in flags:
    M, D = D, M  # M = source, D = target from here on
only = [a for a in sys.argv[1:] if not a.startswith("--")]
tables = [r["t"] for r in q("select relname t from pg_class c join pg_namespace n on n.oid=c.relnamespace where nspname='public' and relkind='r'", MAIN)]
deps = {t: set() for t in tables}
for r in q("""select c.relname t, f.relname r from pg_constraint k join pg_class c on c.oid=k.conrelid join pg_class f on f.oid=k.confrelid
              join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and k.contype='f' and f.relnamespace=n.oid""", MAIN):
    if r["r"] != r["t"]:
        deps[r["t"]].add(r["r"])
order, left = [], set(tables)
while left:
    ready = sorted(t for t in left if not (deps[t] & left))
    if not ready:
        sys.exit(f"cycle {left}")
    order += ready
    left -= set(ready)
cols = {}
for r in q("select table_name t, string_agg(quote_ident(column_name), ',' order by ordinal_position) c from information_schema.columns where table_schema='public' and is_generated='NEVER' group by 1", MAIN):
    cols[r["t"]] = r["c"]
pk = {r["t"]: r["c"] for r in q("""select c.relname t, string_agg(quote_ident(a.attname), ',') c from pg_constraint k join pg_class c on c.oid=k.conrelid
     join pg_namespace n on n.oid=c.relnamespace join pg_attribute a on a.attrelid=c.oid and a.attnum = any(k.conkey)
     where n.nspname='public' and k.contype='p' group by 1""", MAIN)}
if "--fresh" in flags:  # only the study-hub tables, all in one statement
    q("truncate " + ", ".join(f'public."{t}"' for t in tables), D)  # no cascade: nothing outside these tables is ever touched
    print("target: study tables emptied", flush=True)
for t in ([] if "--check" in flags else order):
    if only and t not in only:
        continue
    st = q(f'select count(*) n, coalesce(sum(octet_length(x::text)),0) b from public."{t}" x', M)[0]
    n, b = st["n"], st["b"]
    have = q(f'select count(*) n from public."{t}"', D)[0]["n"]
    per = max(1, int(n * 600_000 / b)) if b else n or 1
    done = have  # resume: rows are copied in primary-key order
    while done < n:
        rows = q(f'select coalesce(json_agg(x), \'[]\') j from (select * from public."{t}" order by {pk.get(t, "ctid")} limit {per} offset {done}) x', M)[0]["j"]
        lit = json.dumps(rows, ensure_ascii=False).replace("'", "''")
        if len(lit.encode()) > 900_000 and len(rows) > 1:  # too big for one request: half as many rows
            per = max(1, len(rows) // 2)
            continue
        q(f'insert into public."{t}" ({cols[t]}) select {cols[t]} from json_populate_recordset(null::public."{t}", \'{lit}\'::json)', D)
        done += len(rows)
        if not rows:
            break
    got = q(f'select count(*) n from public."{t}"', D)[0]["n"]
    print(f"{t}: source {n} -> target {got} {'OK' if got == n else 'MISMATCH'} ({b // 1024} KB, {per}/chunk)", flush=True)
bad = 0
for t in sorted(pk):
    s = f'select md5(coalesce(string_agg(md5(x::text), \'\' order by {pk[t]}), \'\')) h, count(*) n from public."{t}" x'
    a, b = q(s, M)[0], q(s, D)[0]
    bad += a["h"] != b["h"]
    print(f"check {t}: {a['n']} / {b['n']} rows, {'same' if a['h'] == b['h'] else 'DIFFERENT'}", flush=True)
print(f"tables different: {bad}")
sys.exit(1 if bad else 0)
