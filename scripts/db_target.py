"""Points the app and the worker at one Supabase project: python scripts/db_target.py media|main (04/12/2026).
media = the second project (used while the main one is blocked, 12–22/12/2026). Edits web/src/lib/supabase/target.ts
and the SUPABASE_URL / SUPABASE_SERVICE_KEY lines of every workflow. Commit + push = Vercel and Actions follow."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
to = sys.argv[1]
assert to in ("media", "main")
t = ROOT / "web/src/lib/supabase/target.ts"
t.write_text(re.sub(r'export const DB_TARGET = "\w+"', f'export const DB_TARGET = "{to}"', t.read_text()))
pairs = [("SUPABASE_URL: ${{ secrets.SUPABASE_URL }}", "SUPABASE_URL: https://zpjjrsgosphapghxlbsl.supabase.co"),
         ("SUPABASE_SERVICE_KEY: ${{ secrets.SUPABASE_SERVICE_KEY }}", "SUPABASE_SERVICE_KEY: ${{ secrets.MEDIA_SUPABASE_KEY }}")]
n = 0
for w in (ROOT / ".github/workflows").glob("*.yml"):
    if w.name == "dbmove.yml":
        continue
    s = w.read_text()
    for a, b in pairs:
        s2 = s.replace(a, b) if to == "media" else s.replace(b, a)
        n += s2 != s
        s = s2
    w.write_text(s)
# 13/12/2026 (his "every button takes ~3 s"): the Vercel functions run next to the database - main is eu-west-1
# (Dublin, dub1), media is ap-south-1 (Mumbai, bom1); Dublin <-> Mumbai on every query made each page slow.
v = ROOT / "web/vercel.json"
v.write_text(re.sub(r'"regions": \["\w+"\]', f'"regions": ["{"bom1" if to == "media" else "dub1"}"]', v.read_text()))
print(f"target = {to}; {n} workflow line groups changed; vercel region {'bom1' if to == 'media' else 'dub1'}")
