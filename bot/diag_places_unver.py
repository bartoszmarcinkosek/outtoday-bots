"""Tylko odczyt: miejsca bez znaczka Verified – PN|id|miasto|kategoria|nazwa|obszar|link."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for p in db.get("places", {"select": "id,name,city,category,area,official_url,verified_at", "status": "eq.approved", "limit": "5000"}):
    if not p.get("verified_at"):
        print("PN|" + "|".join(str(p.get(k) or "").replace("|", "/") for k in ("id", "city", "category", "name", "area", "official_url")))
