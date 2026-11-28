"""Tylko odczyt: ile jest teraz wpisów w bazie (zatwierdzone / oczekujące), eventy przyszłe."""
import os, sys, datetime as dt, collections
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = dt.date.today().isoformat()
ev = db.get("events", {"select": "status,city,start_date,end_date", "limit": "20000"})
fut = [e for e in ev if (e.get("end_date") or e["start_date"]) >= today]
c = collections.Counter(e["status"] for e in fut)
print(f"CNT|eventy (dziś i później): {dict(c)}")
print("CNT|zatwierdzone wg miasta: " + str(collections.Counter(e["city"] for e in fut if e["status"] == "approved").most_common()))
for t in ("places", "deals"):
    r = db.get(t, {"select": "status", "limit": "20000"})
    print(f"CNT|{t}: {dict(collections.Counter(x['status'] for x in r))}")
