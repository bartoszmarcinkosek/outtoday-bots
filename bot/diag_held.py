"""Tylko odczyt: pełne dane wydarzeń o id z audit/held_ids.txt (HE|kolumna=wartość ...)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
ids = [l.split()[0] for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "held_ids.txt")) if l.strip() and not l.startswith("#")]
for i in range(0, len(ids), 40):
    for r in db.get("events", {"select": "*", "id": f"in.({','.join(ids[i:i+40])})"}):
        r = {k: v for k, v in r.items() if v not in (None, "", [], False) and k not in ("created_at", "updated_at")}
        print("HE|" + json.dumps(r, ensure_ascii=False))
