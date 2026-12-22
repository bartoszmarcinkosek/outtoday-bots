"""Tylko odczyt: ile kart w apce prowadzi do Platinumlist."""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = dt.date.today().isoformat()
for t, extra in (("events", {"start_date": f"gte.{today}"}), ("deals", {}), ("places", {})):
    for st in ("approved", "pending"):
        rows = db.get(t, {"select": "id", "status": f"eq.{st}", "or": "(url.ilike.*platinumlist*,official_url.ilike.*platinumlist*)", **extra, "limit": "10000"})
        allr = db.get(t, {"select": "id", "status": f"eq.{st}", **extra, "limit": "20000"})
        print(f"PC|{t}|{st}|platinumlist {len(rows)}|wszystkie {len(allr)}")
