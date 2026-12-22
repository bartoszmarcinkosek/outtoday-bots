"""Tylko odczyt: karty z Platinumlist (status PL_STATUS, domyślnie pending) – id do pliku dla QA pending."""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
t = dt.date.today().isoformat()
o = "(url.ilike.*platinumlist*,official_url.ilike.*platinumlist*)"
for r in db.get("events", {"select": "id,title,start_date,end_date,status,bot_key,start_time", "status": "eq.pending", "or": o, "limit": "1000"}):
    if (r.get("end_date") or r["start_date"]) >= t:
        print(f"PP|events|{r['id']}|{r['status']}|{r['start_date']}|{r['title']}|{r.get('bot_key')}")
for r in db.get("deals", {"select": "id,title,venue,status", "source_name": "eq.Platinumlist", "limit": "1000"}):
    print(f"PP|deals|{r['id']}|{r['status']}||{r['title']}|{r['venue']}")
print("PP|KONIEC")
