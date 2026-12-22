"""Tylko odczyt: publiczne oferty z apki (tytuł, lokal, typ, dni, godzina, cena) do porównania duplikatów."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for r in db.get("deals", {"select": "title,venue,city,deal_type,days_of_week,start_time,price_text,status", "status": "in.(approved,pending)", "limit": "10000"}):
    print("DL|" + "|".join(str(r.get(k) or "") for k in ("title", "venue", "city", "deal_type", "days_of_week", "start_time", "price_text", "status")))
