"""Tylko odczyt: id kart po fragmencie nazwy (zmienna FIND, oddzielone |)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for q in os.environ.get("FIND", "Rush Racing|Game Over|Escape Room").split("|"):
    for t, nm in (("places", "name"), ("events", "title"), ("deals", "title")):
        for r in db.get(t, {"select": f"id,{nm},city,is_indoor,status" if t != "deals" else f"id,{nm},city,status", nm: f"ilike.*{q}*", "limit": "20"}):
            print(f"FD|{t}|{r['id']}|{r.get(nm)}|{r.get('city')}|indoor={r.get('is_indoor')}|{r.get('status')}")
