"""Sylwester w RAK: wszystkie statusy (tylko odczyt)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for r in db.get("events", {"select": "id,title,venue,status,start_time,price_text,official_url,source_name,created_at,updated_at,gaps", "city": "eq.Ras Al Khaimah", "start_date": "eq.2026-12-31", "status": "neq.approved"}): print("NYE|", r)
print("NYE|razem", {s: len(db.get("events", {"select": "id", "start_date": "gte.2026-12-26", "status": f"eq.{s}", "limit": "5000"})) for s in ("pending", "rejected", "approved")})
print("NYE-KONIEC")
