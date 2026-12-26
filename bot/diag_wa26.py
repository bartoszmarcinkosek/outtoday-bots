"""Podgląd sylwestrów po ponownym odczycie (tylko odczyt)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
F = "id,title,venue,city,status,start_date,start_time,price_text,official_url,description,lat,lng,created_at"
for r in db.get("events", {"select": "*", "created_at": "gte.2026-12-26T09:30:00Z", "source_name": "like.*Instagram*"}): r.pop("evidence", None); print("NEW|" + json.dumps(r, ensure_ascii=False))
KW = "manhal hutong raffles khaimah*hotel sandy els*club irie hatta barbossa bushra hunter bentley marcella siddharta coral*beach coya attiko reilly doubletree mika paramount byblos mya yalumba umbrella".split()
for k in KW:
    for r in db.get("events", {"select": F, "venue": f"ilike.*{k}*", "and": "(start_date.gte.2026-12-31,start_date.lte.2027-01-01)"}): r["description"] = (r["description"] or "")[:90]; print("OLD|" + k + "|" + json.dumps(r, ensure_ascii=False))
for r in db.get("events", {"select": F, "title": "ilike.*Elite Byblos*"}) + db.get("events", {"select": F, "title": "ilike.*Hatta Sign*"}) + db.get("events", {"select": F, "title": "ilike.*Masquerade*"}): print("OLD|t|" + json.dumps(r, ensure_ascii=False))
print("SYL-KONIEC")
