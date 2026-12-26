"""Szczegóły występów z oficjalnej strony Cultural Foundation. Tylko odczyt, bez AI."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import run as R
S = "composed-in-the-uae journey-of-emirati-music neyra zaman-al-wasl al-malid-night kaori-and-por-sorte tiger-who-came-to-tea don-quixote-ballet khaleeji-jazz-by-boom-diwan my-first-ballet european-film-festival-2027 el-marmas the-women-in-my-voice".split()
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    for s in S:
        try:
            r = pg.goto("https://culturalfoundation.ae/en/event/" + s, timeout=45000); pg.wait_for_timeout(3500)
            t = re.sub(r"\s*\n\s*", " / ", pg.inner_text("body"))
            i = t.find("PLAN YOUR VISIT"); t = t[i+15:] if i >= 0 else t
            print("CFD|", s, r.status, "|", t[:2300])
            for h in pg.eval_on_selector_all("a", "e=>e.map(a=>a.href)"):
                if re.search("platinumlist|ticketmaster|virginmega|eventbrite", h): print("CFL|", s, h)
        except Exception as e: print("CFD|", s, type(e).__name__)
    pg.goto("https://culturalfoundation.ae/en/calendar", timeout=45000); pg.wait_for_timeout(5000)
    t = pg.inner_text("body"); print("CFN|", len(t), "MAX_TEXT", R.MAX_TEXT, "pozycja La Esmeralda", t.lower().find("esmeralda"), "Neyra", t.lower().find("neyra"))
    for u in ("https://racearabian.com/en/calendar/", "https://clawbbq.com/ras-al-khaimah/", "https://www.instagram.com/p/DhVZ_Ock4u7/embed/captioned/"):
        try:
            r = pg.goto(u, timeout=45000); pg.wait_for_timeout(4000); print("OTH|", u, r.status, re.sub(r"\s*\n\s*", " / ", pg.inner_text("body"))[:1800])
        except Exception as e: print("OTH|", u, type(e).__name__)
    b.close()
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for r in db.get("events", {"select": "id,title,start_date,status,source_name,created_at", "venue": "ilike.*Cultural Foundation*", "start_date": "gte.2027-01-01"}): print("CFB|", r)
print("CF-KONIEC3")
