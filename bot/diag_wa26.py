"""Podgląd nowych kart i pinezek (tylko odczyt)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for r in db.get("events", {"select": "*", "created_at": "gte.2026-12-26T08:25:00Z"}): r.pop("evidence", None); print("ROW|e|" + json.dumps(r, ensure_ascii=False))
for r in db.get("places", {"select": "*", "created_at": "gte.2026-12-26T08:25:00Z"}): print("ROW|p|" + json.dumps(r, ensure_ascii=False))
for r in db.get("events", {"select": "*", "title": "ilike.RAK Night Market*", "start_date": "gte.2027-01-25"}): r.pop("evidence", None); print("ROW|n|" + json.dumps(r, ensure_ascii=False))
print("ROW-KONIEC")
