"""Podgląd nowych kart (tylko odczyt)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
ids = "436dd32a 2c5bec8c 37361863 97b8c72b ae9378d3 d6ae84ea 6e664b75 42f7a872 9447ae97 c97c383a a9226ff2 0085c99f c9f4d2a1 cc1ade41 509b6e58".split()
for r in db.get("events", {"select": "*", "start_date": "gte.2026-12-31", "and": "(start_date.lte.2027-01-01)", "status": "in.(pending,approved)", "limit": "1000"}):
    if r["id"][:8] in ids or r["created_at"] > "2026-12-26T10:00": r.pop("evidence", None); print("ROW|e|" + json.dumps(r, ensure_ascii=False))
print("ROW-KONIEC")
