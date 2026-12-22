"""Tylko odczyt: wszystkie miejsca (także odrzucone) do porównania duplikatów."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rows = []
for off in range(0, 20000, 1000):
    r = db.get("places", {"select": "*", "limit": "1000", "offset": str(off), "order": "id"})
    rows += r
    if len(r) < 1000:
        break
if rows:
    print("PLK|" + ",".join(sorted(rows[0])))
for r in rows:
    print("PLX|" + json.dumps({k: r.get(k) for k in ("id", "name", "category", "area", "city", "status", "official_url", "price_text", "hours_text", "source_name")}, ensure_ascii=False))
