"""Dlaczego bot Instagrama nie dodał postów (tylko odczyt)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for t in ("events", "deals"):
    for k in ("clawbbqrak", "rixosalmairid"):
        for r in db.get(t, {"select": "*", "source_name": f"ilike.*{k}*"}): print("WHY|", t, k, r["status"], r["title"], r.get("start_date"), r.get("official_url"), str(r.get("evidence"))[:200], str(r.get("created_at"))[:16])
for c in ("DhAX1A1CLZ_", "DhVZ_Ock4u7", "DgxVq_jzg0n"):
    for t in ("events", "deals"):
        print("WHYC|", c, t, [(r["title"], r["status"]) for r in db.get(t, {"select": "title,status", "official_url": f"ilike.*{c}*"})])
    print("WHYP|", c, db.get("bot_pages", {"select": "url,last_status,last_fetched_at", "url": f"ilike.*{c}*"}))
for k in ("clawbbqrak", "rixosalmairid"): print("WHYP|", k, db.get("bot_pages", {"select": "url,last_status,last_fetched_at", "url": f"ilike.*{k}*"})[:6])
print("WHY-KONIEC")
