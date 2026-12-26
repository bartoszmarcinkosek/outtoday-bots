"""Kalendarz Cultural Foundation (Performances) + szukanie posta po kodzie w kontach z Abu Zabi. Tylko odczyt, bez AI."""
import json, os, re, sys, time, requests
sys.path.insert(0, os.path.dirname(__file__))
from instagram import G, ig_user_id  # noqa: E402
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    for u in ("https://culturalfoundation.ae/calendar?category=Performances", "https://culturalfoundation.ae/en/calendar?category=Performances", "https://www.cobauae.com/", "https://www.instagram.com/p/DhSm56ABuLw/embed/captioned/"):
        try:
            r = pg.goto(u, timeout=45000); pg.wait_for_timeout(6000)
            for _ in range(8):
                pg.mouse.wheel(0, 3000); pg.wait_for_timeout(600)
            print("W26P|", u, r.status, pg.url); print("W26T|", re.sub(r"\s*\n\s*", " / ", pg.inner_text("body"))[:7000])
            for h in pg.eval_on_selector_all("a", "e=>e.map(a=>a.href+' :: '+a.innerText.replace(/\\s+/g,' ').slice(0,120))"):
                if re.search(r"calendar/|event|performance|workshop", h, re.I): print("W26L|", h[:260])
        except Exception as e:
            print("W26P|", u, type(e).__name__, str(e)[:100])
    b.close()
CODE = "DhSm56ABuLw"
tok = os.environ["IG_ACCESS_TOKEN"]; ig = ig_user_id(tok)
A = [a["username"] for a in json.load(open("sources/instagram.json", encoding="utf-8"))["accounts"] if a.get("city") == "Abu Dhabi"]
A = [x for x in ("publicartabudhabi", "culturalfoundation", "louvreabudhabi", "cobauae", "coba.uae", "coba_uae", "craft_by_sidehustle", "uaenationalorchestra", "abudhabievents", "inabudhabi", "visitabudhabi", "zayedfestival")] + A
seen = set(); n = 0
KEY = {"publicartabudhabi": ".", "cobauae": ".", "coba.uae": ".", "coba_uae": ".", "craft_by_sidehustle": "ladies|night", "uaenationalorchestra": ".", "louvreabudhabi": "memory", "culturalfoundation": "performance|january"}
for h in A:
    if h in seen: continue
    seen.add(h); n += 1
    if n > 170: break
    f = f"business_discovery.username({h}){{media.limit(25){{caption,timestamp,permalink}}}}"
    try: r = requests.get(f"{G}/{ig}", params={"fields": f, "access_token": tok}, timeout=40).json()
    except Exception as e: print("W26|", h, type(e).__name__); continue
    if "error" in r:
        print(f"W26|{h}|NO|{r['error'].get('message','')[:70]}")
        if "limit" in r["error"].get("message", ""): break
        continue
    for m in (r["business_discovery"].get("media") or {}).get("data", []):
        c = (m.get("caption") or "").replace("\n", " ")
        if CODE in m["permalink"]: print(f"W26|TRAFIONY|{h}|{m['timestamp']}|{m['permalink']}|{c[:2000]}")
        elif h in KEY and m["timestamp"] > "2026-12-10" and re.search(KEY[h], c, re.I): print(f"W26|{h}|{m['timestamp'][:10]}|{m['permalink']}|{c[:700]}")
print("konta", n); print("W26-KONIEC2")
