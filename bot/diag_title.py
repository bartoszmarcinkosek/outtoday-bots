"""Tylko odczyt: wydarzenia/oferty/miejsca, których tytuł zawiera frazy z audit/find_title.txt (FT|tabela|json)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for q in [l.strip() for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "find_title.txt")) if l.strip() and not l.startswith("#")]:
    for t, col in (("events", "title"), ("deals", "title"), ("places", "name")):
        for r in db.get(t, {"select": "*", col: f"ilike.*{q}*", "limit": "20"}):
            r = {k: v for k, v in r.items() if v not in (None, "", [], False) and k not in ("created_at", "updated_at")}
            print(f"FT|{t}|" + json.dumps(r, ensure_ascii=False)[:1500])
