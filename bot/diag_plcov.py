"""Tylko odczyt: wydarzenia dodane przez board_events.py (source_name 'Platinumlist (coverage bot)')."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for e in db.get("events", {"select": "id,status,start_date,city,category,title", "source_name": "eq.Platinumlist (coverage bot)", "limit": "500"}):
    print(f"PC|{e['id']}|{e['status']}|{e['start_date']}|{e['city']}|{e['category']}|{e['title'][:70]}")
