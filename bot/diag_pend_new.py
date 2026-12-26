"""Tylko odczyt: karty pending z Tiqets/Fever z ostatniej doby + stare wpisy Giardino. Linie PN|tabela|id|status|nazwa|miejsce|lat|gaps."""
import datetime as dt, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
s = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ")
for t, n in (("events", "title"), ("deals", "title"), ("places", "name")):
    for r in db.get(t, {"select": "*", "created_at": f"gte.{s}", "status": "eq.pending", "limit": "500"}):
        if "iqets" in (r.get("source_name") or "") or "Fever" in (r.get("source_name") or ""):
            print("PN|" + "|".join(str(x) for x in (t, r["id"], r["status"], r[n], r.get("venue") or r.get("area"), r.get("lat"), r.get("gaps"))))
for r in db.get("deals", {"select": "id,status,title,venue,price_text,created_at,official_url", "venue": "ilike.*giardino*"}): print("GI|" + "|".join(str(v) for v in r.values()))
for x in ("*ariana*", "*gastronomy*", "*brewdog*"):
    for r in db.get("deals", {"select": "id,status,title,venue,price_text,created_at,updated_at,valid_until,official_url", "venue": f"ilike.{x}"}): print("GI|" + "|".join(str(v) for v in r.values()))
