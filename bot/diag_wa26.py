"""Podpisy postów sylwestrowych (Graph API, tylko odczyt)."""
import os, re, sys, time, requests
sys.path.insert(0, os.path.dirname(__file__))
from instagram import G, ig_user_id  # noqa: E402
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for r in db.get("events", {"select": "id,title,venue,city,status", "start_date": "eq.2026-12-31", "status": "in.(approved,pending)", "limit": "1000"}):
    if re.search(r"els club|hutong|mya|yalumba|malibu|marcella|yas bay|ras al khaimah hotel", f"{r['title']} {r['venue']}", re.I) or not r["venue"]: print("CAP|DB|", r)
tok = os.environ["IG_ACCESS_TOKEN"]; ig = ig_user_id(tok)
for h in "rafflesdubai centroalmanhal sandybeachresort bentleykitchen coyadubai visit.hatta marcella.abudhabi rasalkhaimahhotel elitebybloshotel the_els_club_dubai hutongdubai mya.dubai yalumbadubai paramountmidtownhotel pjoreillysabudhabi clawbbqrak yasbayuae".split():
    r = requests.get(f"{G}/{ig}", params={"fields": f"business_discovery.username({h}){{media.limit(25){{caption,timestamp,permalink}}}}", "access_token": tok}, timeout=40).json()
    if "error" in r: print("CAP|", h, r["error"].get("message")); continue
    for m in (r["business_discovery"].get("media") or {}).get("data", []):
        c = (m.get("caption") or "").replace("\n", " / ")
        if re.search(r"new year|nye|31 ?(st)? dec|dec(ember)? 31|jubilee", c, re.I): print(f"CAP|{h}|{m['timestamp'][:10]}|{m['permalink']}|{c[:900]}")
    time.sleep(1)
print("CAP-KONIEC")
