"""Tylko odczyt, bez AI: status, daty i pinezka kart o id z audit/status_ids.txt (także pending i rejected) – dla nocnej kontroli treści.
Linie: ST|tabela|id|status|start_date|end_date|start_time|end_time|lat|lng|city|area|venue|tytuł|official_url"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
ids = [l.split()[0] for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "status_ids.txt")) if l.strip() and not l.startswith("#")]
for t in ("events", "deals", "places"):
    for i in range(0, len(ids), 60):
        for r in db.get(t, {"select": "*", "id": f"in.({','.join(ids[i:i+60])})"}):
            f = lambda k: str(r.get(k) if r.get(k) is not None else "").replace("|", "/")[:160]
            print("ST|" + "|".join([t, r["id"], f("status"), f("start_date"), f("end_date"), f("start_time"), f("end_time"), f("lat"), f("lng"), f("city"), f("area"),
                                    f("venue"), r.get("title") or r.get("name") or "", f("official_url")]))
