"""Tylko odczyt: ile rzeczy do zrobienia danego dnia (DAY, domyślnie jutro) w każdym mieście + kilka tytułów wydarzeń z wieczoru."""
import datetime as dt, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
day = dt.date.fromisoformat(os.environ.get("DAY") or (R.today_uae() + dt.timedelta(days=1)).isoformat())
ev = db.get("events", {"select": "id,title,city,category,start_date,end_date,start_time,venue,price_text,is_free", "status": "eq.approved", "start_date": f"lte.{day}", "limit": "5000"})
ev = [e for e in ev if (e.get("end_date") or e["start_date"]) >= day.isoformat()]
dl = db.get("deals", {"select": "id,city,days_of_week", "status": "eq.approved", "limit": "5000"})
wd = (day.weekday() + 1) % 7
dl = [d for d in dl if not d.get("days_of_week") or wd in d["days_of_week"]]
pl = db.get("places", {"select": "id,city", "status": "eq.approved", "limit": "5000"})
c = collections.Counter(); 
for e in ev: c[(e["city"], "ev")] += 1
for d in dl: c[(d["city"], "deal")] += 1
for p in pl: c[(p["city"], "pl")] += 1
for city in sorted({k[0] for k in c}):
    print(f"TC|{city}|events {c[(city,'ev')]}|deals {c[(city,'deal')]}|places {c[(city,'pl')]}")
for e in sorted(ev, key=lambda e: (e["city"], e.get("start_time") or "99")):
    if e.get("start_time") and e["start_time"] >= "16:00" and (e.get("end_date") or e["start_date"]) <= (day + dt.timedelta(days=2)).isoformat():
        print(f"TE|{e['city']}|{e['start_time'][:5]}|{e['category']}|{e['title']}|{e.get('venue')}|{e.get('price_text')}|{e['id']}")
