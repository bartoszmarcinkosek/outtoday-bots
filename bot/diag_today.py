"""Tylko odczyt, bez AI (Bartosz 8.12: cel 1300 kart dziennie). Ile kart apka pokazuje w danym dniu:
wydarzenia trwające tego dnia + oferty ważne tego dnia (dni tygodnia, valid_until) + miejsca. Dziś i 7 kolejnych dni.
Linia: TD|data|wydarzenia|oferty|miejsca|razem; dopisuje dzisiejszy wynik do audit/cards_today.txt."""
import datetime as dt, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
t = R.today_uae()
ev = db.get("events", {"select": "start_date,end_date", "status": "eq.approved", "start_date": f"lte.{t + dt.timedelta(days=7)}",
                       "or": f"(end_date.gte.{t},and(end_date.is.null,start_date.gte.{t}))", "limit": "20000"})
de = db.get("deals", {"select": "days_of_week,valid_until", "status": "eq.approved", "limit": "20000"})
pl = len(db.get("places", {"select": "id", "status": "eq.approved", "limit": "20000"}))
out = []
for i in range(8):
    d = t + dt.timedelta(days=i); ds = d.isoformat(); wd = (d.weekday() + 1) % 7
    e = sum(1 for x in ev if x["start_date"] <= ds <= (x.get("end_date") or x["start_date"]))
    o = sum(1 for x in de if (not x.get("days_of_week") or wd in x["days_of_week"]) and (not x.get("valid_until") or x["valid_until"] >= ds))
    print(f"TD|{ds}|{e}|{o}|{pl}|{e + o + pl}")
    out.append((ds, e, o, e + o + pl))
p = os.path.join(os.path.dirname(__file__), "..", "audit", "cards_today.txt")
with open(p, "a") as f:
    f.write(f"{out[0][0]} | wydarzenia {out[0][1]} | oferty {out[0][2]} | miejsca {pl} | razem {out[0][3]} | cel 1300\n")
