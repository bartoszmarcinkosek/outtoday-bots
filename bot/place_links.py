"""Miejsca bez strony (brak linku albo tylko Instagram): szuka OFICJALNEJ strony o tym miejscu (urząd turystyki, gmina,
departament kultury/dziedzictwa, własna strona miejsca), sprawdza, że strona działa i wymienia to miejsce, i zapisuje
manual/place-links-<data>.json (update_place_ids official_url + verified_place_ids). Zgoda Bartosza 1.12.2026 (ok. 1,3 USD).
Użycie: python3 bot/place_links.py   (ANTHROPIC_API_KEY, SUPABASE_URL, SUPABASE_SECRET_KEY; LIMIT=100)"""
import datetime as dt, json, os, re, sys
import anthropic, requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R

MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
LIMIT = int(os.environ.get("LIMIT") or 100)
TODAY = R.today_uae().isoformat()
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SOCIAL = ("instagram.com", "facebook.com", "tiktok.com", "wa.me", "linkedin.com", "x.com", "twitter.com", "youtube.com")
BAD = SOCIAL + ("tripadvisor", "timeout", "whatson", "yalla", "wikipedia", "wikiwand", "google.", "booking.com", "expedia", "klook",
                "getyourguide", "viator", "platinumlist", "feverup", "cobone", "groupon", "lovin", "blog", "medium.com", "reddit",
                "gulfnews", "khaleejtimes", "thenationalnews", "gulftoday", "wam.ae", "zawya", "propertyfinder", "bayut", "dubizzle",
                "holidify", "wanderlog", "trip.com", "agoda", "yelp", "foursquare", "mapcarta", "waze", "wego", "rentalcars", "visitdubai.com")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36", "Accept-Language": "en"}
RULES = """You find the OFFICIAL web page about one specific public place in the United Arab Emirates (a beach, souk, fort, museum, park,
dam, wadi, mosque, cafe, studio...). Use web search. Acceptable pages, in this order: the place's own website; the page about this
place on an official government site of its emirate (tourism authority such as visitsharjah.com, visitrasalkhaimah.com, visit-ajman.ae,
visitabudhabi.ae, visitfujairah / fujairah tourism, Umm Al Quwain tourism; municipality; culture/heritage/museums authority such as
sharjahmuseums.ae, dct.gov.ae; national park or environment authority). NOT acceptable: travel blogs, news sites, Tripadvisor, Wikipedia,
booking/tour sellers, maps, social media, Visit Dubai (it blocks robots), generic home pages or lists that do not describe this place.
The page must clearly be about THIS place in THIS emirate. If no acceptable page exists, answer url null.
Reply with JSON only: {"url": "<page>" | null, "why": "<max 12 words>"}"""


def words(name):
    stop = {"the", "and", "al", "el", "of", "at", "park", "beach", "souk", "souq", "market", "fort", "museum", "lake", "dam", "garden",
            "gardens", "centre", "center", "village", "tower", "area", "rest", "public", "old", "open", "city", "house", "cafe"}
    return [w for w in re.findall(r"[a-z]{4,}", name.lower()) if w not in stop]


def page_text(u):
    try:
        r = requests.get(u, headers=UA, timeout=25)
        if r.status_code != 200:
            return ""
        t = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", r.text)
        return re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", t))
    except Exception:
        return ""


def main():
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    pl = db.get("places", {"select": "id,name,area,city,category,official_url,verified_at", "status": "eq.approved", "limit": "5000"})
    todo = [p for p in pl if not p.get("verified_at") and (not (p.get("official_url") or "").startswith("http") or any(s in p["official_url"] for s in SOCIAL))][:LIMIT]
    print(f"PLK|do znalezienia {len(todo)}")
    client = anthropic.Anthropic()
    upd, ver, usage = [], [], {"in": 0, "out": 0, "search": 0}
    br = None
    for p in todo:
        q = f"Place: {p['name']}\nArea: {p.get('area') or ''}\nEmirate/city: {p['city']}\nKind: {p.get('category')}"
        try:
            m = client.messages.create(model=MODEL, max_tokens=1500, system=RULES, messages=[{"role": "user", "content": q}],
                                       tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 3, "user_location": {"type": "approximate", "country": "AE"}}])
            usage["in"] += m.usage.input_tokens; usage["out"] += m.usage.output_tokens
            usage["search"] += getattr(getattr(m.usage, "server_tool_use", None), "web_search_requests", 0) or 0
            t = "".join(getattr(b, "text", "") or "" for b in m.content if getattr(b, "type", "") == "text")
            res = json.JSONDecoder().raw_decode(t[t.index("{"):])[0]
        except Exception as e:
            print(f"PLK|ERR|{p['id']}|{p['name']}|{type(e).__name__}")
            continue
        u = (res.get("url") or "").strip()
        if not u.startswith("http") or any(b in u.lower() for b in BAD):
            print(f"PLK|NONE|{p['id']}|{p['city']}|{p['name']}|{u}|{res.get('why', '')}")
            continue
        txt = page_text(u)
        if len(txt) < 400:
            try:
                if br is None:
                    br = R.Browser().__enter__()
                if R.robots_allows(u)[0]:
                    pg = br.fetch(u)
                    if (pg.get("status") or 0) < 400:
                        txt = re.sub(r"\s+", " ", pg.get("full_text") or pg.get("text") or "")
            except Exception:
                pass
        w = words(p["name"])
        low = txt.lower()
        hit = [x for x in w if x in low]
        if len(txt) < 400 or (w and len(hit) < max(1, len(w) // 2)):
            print(f"PLK|NOCONF|{p['id']}|{p['city']}|{p['name']}|{u}|tekst {len(txt)}, słowa {hit}/{w}")
            continue
        print(f"PLK|OK|{p['id']}|{p['city']}|{p['name']}|{u}")
        upd.append({"id": p["id"], "set": {"official_url": u}})
        ver.append({"id": p["id"], "date": TODAY})
    if br is not None:
        br.__exit__(None, None, None)
    cost = usage["in"] * 1e-6 + usage["out"] * 5e-6 + usage["search"] * 0.01
    print(f"PLK|SUMMARY|ok {len(upd)} z {len(todo)}|tokeny in {usage['in']} out {usage['out']}|wyszukiwania {usage['search']}|ok. {cost:.2f} USD")
    if upd:
        fn = f"manual/place-links-{TODAY}.json"
        json.dump({"note": "Oficjalne strony dla miejsc bez linku (bot place_links, 1.12.2026) – strona sprawdzona: działa i wymienia miejsce",
                   "update_place_ids": upd, "verified_place_ids": ver}, open(os.path.join(ROOT, fn), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"PLK|FILE|{fn}")


main()
