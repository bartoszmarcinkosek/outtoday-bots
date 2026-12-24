"""Tylko odczyt, bez AI (24.12.2026, Bartosz: jedna lista ofert wszystkich partnerów wg ceny). Publiczne dane Platinumlist (API) i Ticket Fairy (publiczne API).
Linie: SP|sprzedawca|atrakcja/wydarzenie|miasto|nazwa|typ|cena|link"""
import os, sys, json, requests
sys.path.insert(0, os.path.dirname(__file__))
import platinumlist_api as P
c = lambda s: str(s or "").replace("|", "/").replace("\n", " ").strip()
try:
    n = 0
    for e in P.fetch_all(os.environ["PLATINUMLIST_API_KEY"].strip()):
        if not P.city_of(e): continue
        ty = ", ".join(t.get("name", "") for t in (e.get("event_types") or {}).get("data", []))
        print("SP|Platinumlist|" + ("A" if e.get("is_attraction") else "E") + f"|{P.city_of(e)}|{c(e.get('name'))[:110]}|{c(ty)[:50]}|{c(P.price_of(e)[0])}|{c(e.get('status'))}|{e.get('url')}"); n += 1
    print("SPN|Platinumlist|", n)
except Exception as ex:
    print("SPN|Platinumlist|blad", type(ex).__name__, str(ex)[:120])
n = 0
for pg in range(1, 12):
    try:
        r = requests.get("https://www.ticketfairy.com/api/v1/events/listing", params={"country": "AE", "section_type": "upcoming", "size": 100, "page": pg}, timeout=60, headers={"User-Agent": "Mozilla/5.0 (OutToday; outtodayapp.uae@gmail.com)"})
        d = r.json()
    except Exception as ex:
        print("SPN|TF|blad", pg, type(ex).__name__); break
    L = d.get("data") or d.get("events") or d.get("items") or []
    if isinstance(L, dict): L = L.get("events") or L.get("data") or L.get("items") or []
    if pg == 1 and L: print("TFK|", c(json.dumps(L[0], ensure_ascii=False))[:1500])
    if not L: break
    for e in L:
        a = e.get("attributes") or e
        pr = a.get("price") or a.get("minPrice") or a.get("min_price") or a.get("lowestPrice") or a.get("priceRange") or ""
        v = a.get("venue") or {}
        print(f"SP|Ticket Fairy|A|{c((v.get('city') if isinstance(v, dict) else '') or a.get('city'))}|{c(a.get('title') or a.get('name') or a.get('eventName'))[:110]}||{c(pr)[:60]}||{c(a.get('url') or a.get('eventUrl') or a.get('slug'))}"); n += 1
print("SPN|TF|", n)
