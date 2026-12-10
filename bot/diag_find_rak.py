"""Tylko odczyt: RAK Night Market i Al Marjan – wpisy od grudnia."""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
ev = db.get("events", {"select": "id,title,venue,start_date,end_date,start_time,status",
                       "or": "(end_date.gte.2026-12-10,start_date.gte.2026-12-10)", "limit": "9000"})
rx = re.compile(r"night market|marjan", re.I)
for e in ev:
    if rx.search((e["title"] or "") + " " + (e.get("venue") or "")) and "khaimah" in json.dumps(e).lower() + "rak exhibition marjan":
        print("F|" + json.dumps(e, ensure_ascii=False))
