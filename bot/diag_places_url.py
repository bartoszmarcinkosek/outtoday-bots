"""Tylko odczyt: dlaczego miejsca nie mają znaczka Verified – ile ma link, ile link społecznościowy, ile sprawdzono w ostatnich 7 dniach."""
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
pl = db.get("places", {"select": "id,name,city,category,official_url,verified_at", "status": "eq.approved", "limit": "5000"})
st = json.load(open(os.path.join(os.path.dirname(__file__), "..", "audit", "source_checked.json")))
SOC = ("instagram.com", "facebook.com", "tiktok.com", "wa.me", "linkedin.com", "x.com", "twitter.com", "youtube.com")
c = collections.Counter()
for p in pl:
    u = p.get("official_url") or ""
    kind = "brak linku" if not u.startswith("http") else ("social" if any(s in u for s in SOC) else "strona")
    c[(kind, "verified" if p.get("verified_at") else "nie", "sprawdzane" if p["id"] in st else "nigdy")] += 1
for k, v in sorted(c.items()):
    print("PU|" + "|".join(k) + f"|{v}")
dom = collections.Counter((p.get("official_url") or "").split("/")[2] if (p.get("official_url") or "").startswith("http") else "-" for p in pl if not p.get("verified_at"))
print("PU|domeny niezweryfikowanych: " + ", ".join(f"{d}={n}" for d, n in dom.most_common(25)))
