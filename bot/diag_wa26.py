"""Szuka posta po kodzie w kontach z RAK i czyta wybrane posty (Graph API). Tylko odczyt, bez AI."""
import json, os, re, sys, time, requests
sys.path.insert(0, os.path.dirname(__file__))
from instagram import G, ig_user_id  # noqa: E402
CODE = "DhX5fP9ozuk"
tok = os.environ["IG_ACCESS_TOKEN"]; ig = ig_user_id(tok)
A = [a["username"] for a in json.load(open("sources/instagram.json", encoding="utf-8"))["accounts"] if a.get("city") == "Ras Al Khaimah"]
A += [x for x in ("rakexhibitioncenter", "raknightmarket", "rakchamber", "rakta_ae", "raktransport", "ras_al_khaimah_events", "raktourism", "rakcamelracing") if x not in A]
KEY = {"clawbbqrak": r"new year|nye|2027", "rixosalmairid": r"new year|inna", "rak_guide_tour": r".", "rak.expo": r"market", "raknightmarket": r".", "rak_zoo": r"^$"}
for h in A:
    f = f"business_discovery.username({h}){{media.limit(30){{caption,timestamp,permalink}}}}"
    try:
        r = requests.get(f"{G}/{ig}", params={"fields": f, "access_token": tok}, timeout=40).json()
    except Exception as e:
        print("W26|", h, type(e).__name__); continue
    if "error" in r:
        print(f"W26|{h}|NO|{r['error'].get('message','')[:70]}"); continue
    for m in (r["business_discovery"].get("media") or {}).get("data", []):
        c = (m.get("caption") or "").replace("\n", " ")
        if CODE in m["permalink"]:
            print(f"W26|TRAFIONY|{h}|{m['timestamp']}|{m['permalink']}|{c[:2000]}")
        elif h in KEY and m["timestamp"] > "2026-12-05" and re.search(KEY[h], c, re.I):
            print(f"W26|{h}|{m['timestamp'][:10]}|{m['permalink']}|{c[:900]}")
    time.sleep(0.6)
print("W26-KONIEC")
