"""Tylko odczyt: wszystkie przyszłe eventy (approved+pending) w małych emiratach – do sprawdzania duplikatów."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
ti = R.today_uae().isoformat()
ev = db.get("events", {"select": "title,venue,city,start_date,end_date,status", "status": "in.(approved,pending)",
                       "city": "in.(Fujairah,Ajman,Umm Al Quwain)",
                       "or": f"(end_date.gte.{ti},and(end_date.is.null,start_date.gte.{ti}))", "limit": "3000"})
for e in sorted(ev, key=lambda x: (x["city"], x["start_date"])):
    print(f"SE|{e['city']}|{e['start_date']}|{e['status'][0]}|{e['title'][:70]}|{(e.get('venue') or '')[:40]}")
