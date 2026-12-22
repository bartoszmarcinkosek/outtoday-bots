"""Tylko odczyt: publiczne karty z apki (oferty i wydarzenia) do porównania duplikatów."""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
def out(tag, rows, cols):
    for r in rows:
        print(tag + "|" + "|".join(str(r.get(k) or "").replace("|", "/").replace("\n", " ") for k in cols))
c = ("title", "venue", "city", "deal_type", "days_of_week", "start_time", "price_text", "status", "official_url")
out("DLX", db.get("deals", {"select": ",".join(c), "status": "in.(approved,pending)", "limit": "10000"}), c)
c = ("title", "venue", "city", "start_date", "end_date", "status", "url", "official_url")
t = dt.date.today().isoformat()
out("EVX", db.get("events", {"select": ",".join(c), "status": "in.(approved,pending)", "or": f"(start_date.gte.{t},end_date.gte.{t})", "limit": "10000"}), c)
