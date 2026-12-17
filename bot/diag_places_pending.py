"""Lista miejsc czekających (pending) – także spoza bota wycieczek. Tylko odczyt, bez AI (17.12.2026, kontrola czwartkowa).
PP|id|dodane|miasto|kategoria|nazwa|obszar|pinezka|link|źródło|opis"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rows = db.get("places", {"select": "id,created_at,city,category,name,area,lat,lng,official_url,source_name,description", "status": "eq.pending", "order": "created_at", "limit": "1000"})
c = lambda v: str(v if v is not None else "").replace("|", "/").replace("\n", " ")
for r in rows:
    print("|".join(["PP", r["id"], (r.get("created_at") or "")[:10], c(r["city"]), c(r["category"]), c(r["name"]), c(r.get("area")),
                    f"{r['lat']},{r['lng']}" if r.get("lat") is not None else "-", c(r.get("official_url")), c(r.get("source_name")), c(r.get("description"))[:200]]))
print(f"PP|SUMMARY|{len(rows)}")
