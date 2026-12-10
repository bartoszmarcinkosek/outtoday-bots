"""Ceny dla nadchodzących wydarzeń bez ceny (zgoda Bartosza 10.12.2026: „robić”, próba 20 wydarzeń, potem reszta).
Wzór: bot/time_finder.py. Model z wyszukiwaniem szuka ceny TEGO wydarzenia na stronie organizatora, miejsca albo sprzedawcy biletów.
Cenę wpisujemy tylko, gdy liczba (albo słowo free) naprawdę jest na tej stronie (sprawdzone pobraniem). Waluty NIE przeliczamy.
Wynik: manual/prices-<data>.json (update_event_ids: price_text, price_min_aed, is_free) + audit/noprice_checked.txt.
Użycie: python3 bot/price_finder.py   (LIMIT=20, DAYS=10)"""
import datetime as dt, json, os, re, sys
import anthropic, requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R
import cachefix  # noqa: F401  (limit kosztów AI)

MODEL = os.environ.get("BOT_MODEL") or R.MODEL
LIMIT = int(os.environ.get("LIMIT") or 20)
DAYS = int(os.environ.get("DAYS") or 10)
FROM = int(os.environ.get("FROM_DAYS") or 0)
CATS = set(filter(None, (os.environ.get("CATS") or "").split(",")))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TODAY = R.today_uae()
# 10.12.2026 (Bartosz „włączyć”, ok. 2–3 USD/mies.): tryb nocny PAGE_ONLY=1 – bez wyszukiwania w sieci, tylko strona z karty
# (official_url) + najtańszy model, ok. 0,002 USD za kartę; NEW_DAYS=2 – tylko nowe karty.
PAGE_ONLY = os.environ.get("PAGE_ONLY") == "1"
NEW_DAYS = int(os.environ.get("NEW_DAYS") or 0)
SOCIAL = ("instagram.com", "facebook.com", "tiktok.com", "x.com", "wa.me", "linktr.ee")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36", "Accept-Language": "en"}
BAD = ("timeout", "whatson", "yalla", "wikipedia", "tripadvisor", "lovin", "blog", "reddit", "facebook.com", "tiktok.com", "allevents", "koobit", "cobone", "groupon")
RULES = f"""You find the TICKET PRICE of one event in the United Arab Emirates. Today is {TODAY.isoformat()}. Use web search.
Use only the organiser's, the venue's or an official ticket seller's page (Platinumlist, Ticketmaster, Eventbrite, Virgin Megastore, Fever,
the venue site, the organiser site). The price must be for THIS event (this edition / these dates), not another event or a past year.
If the event is clearly free (free entry, free to attend, complimentary), say so. If several prices, give the LOWEST adult price.
Keep the currency as written on the page (AED, USD...). Never convert currencies. If unsure, answer found=false.
Reply with JSON only: {{"found": true|false, "is_free": true|false, "price_text": "<short, e.g. 'From AED 95' or 'AED 150' or 'Free'>",
"amount": <lowest number or 0 if free>, "currency": "AED", "url": "<page where it is stated>", "quote": "<exact words from that page with the price, max 15 words>"}}"""


def page_text(u, br):
    t = ""
    try:
        r = requests.get(u, headers=UA, timeout=25)
        if r.status_code == 200:
            t = re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", r.text)))
    except Exception:
        pass
    if len(t) < 400 and br is not None:
        try:
            if R.robots_allows(u)[0]:
                p = br.fetch(u)
                if (p.get("status") or 0) < 400:
                    t = re.sub(r"\s+", " ", p.get("full_text") or p.get("text") or "")
        except Exception:
            pass
    return t


def norm(s):
    return re.sub(r"[^a-z0-9:]+", " ", (s or "").lower()).strip()


def num_forms(x):
    x = float(x)
    i = int(x) if x == int(x) else None
    f = {f"{x:g}", f"{x:,.0f}" if i is not None else f"{x:,.2f}", f"{x:.2f}"}
    if i is not None:
        f |= {str(i), f"{i:,}"}
    return {norm(v) for v in f}


def main():
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    end = (TODAY + dt.timedelta(days=DAYS)).isoformat()
    ev = db.get("events", {"select": "id,title,venue,city,category,start_date,end_date,official_url,is_free,created_at", "status": "eq.approved", "price_text": "is.null",
                           "or": f"(end_date.gte.{TODAY.isoformat()},start_date.gte.{TODAY.isoformat()})", "limit": "3000"})
    ev = [e for e in ev if not e.get("is_free")]
    if NEW_DAYS:  # tryb nocny: tylko karty dodane w ostatnich dniach
        cut = (TODAY - dt.timedelta(days=NEW_DAYS)).isoformat()
        ev = [e for e in ev if (e.get("created_at") or "")[:10] >= cut]
    start = (TODAY + dt.timedelta(days=FROM)).isoformat()
    ev = [e for e in ev if e["start_date"] <= end and (e.get("end_date") or e["start_date"]) >= start and (not CATS or e.get("category") in CATS)]
    seen = {}
    p = os.path.join(ROOT, "audit", "noprice_checked.txt")
    for l in open(p, encoding="utf-8") if os.path.exists(p) else []:
        q = [x.strip() for x in l.split("|")]
        if len(q) >= 3 and "finder" in l and q[0] >= (TODAY - dt.timedelta(days=7)).isoformat():
            seen[q[1]] = q[2]
    # najpierw wydarzenia, które dopiero się zaczną (koncerty, mecze, warsztaty), potem trwające wystawy
    ev = sorted([e for e in ev if e["id"] not in seen], key=lambda e: (e["start_date"] < TODAY.isoformat(), e["start_date"]))[:LIMIT]
    print(f"PF|do sprawdzenia {len(ev)}")
    client = anthropic.Anthropic()
    br = None
    upd, log, usage = [], [], {"in": 0, "out": 0, "search": 0}
    for e in ev:
        q = f"Event: {e['title']}\nVenue: {e.get('venue') or ''}\nCity: {e['city']}\nDate: {e['start_date']}" + (f" to {e['end_date']}" if e.get("end_date") else "") + f"\nKnown link: {e.get('official_url') or '-'}"
        kw = {"tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]}
        if PAGE_ONLY:
            u0 = e.get("official_url") or ""
            if not u0.startswith("http") or any(h in u0 for h in SOCIAL):
                continue
            if br is None:
                br = R.Browser().__enter__()
            pt = page_text(u0, br)
            if len(pt) < 400:
                log.append(f"{TODAY.isoformat()} | {e['id']} | unreadable (finder page)")
                continue
            q += f"\n\nDo NOT search. Use only this page ({u0}); put this exact link in url.\nPAGE TEXT:\n{pt[:9000]}"
            kw = {}
        try:
            m = client.messages.create(model=MODEL, max_tokens=1200, system=RULES, messages=[{"role": "user", "content": q}], **kw)
            usage["in"] += m.usage.input_tokens; usage["out"] += m.usage.output_tokens
            usage["search"] += getattr(getattr(m.usage, "server_tool_use", None), "web_search_requests", 0) or 0
            t = "".join(getattr(b, "text", "") or "" for b in m.content if getattr(b, "type", "") == "text")
            res = json.JSONDecoder().raw_decode(t[t.index("{"):])[0]
        except Exception as ex:
            print(f"PF|ERR|{e['id']}|{type(ex).__name__}: {str(ex)[:150]}")
            continue
        u, quote = (res.get("url") or "").strip(), res.get("quote") or ""
        free, amt = bool(res.get("is_free")), res.get("amount")
        if not res.get("found") or not u.startswith("http") or any(b in u.lower() for b in BAD) or (not free and not isinstance(amt, (int, float))):
            print(f"PF|NONE|{e['id']}|{e['start_date']}|{e['title'][:60]}|{u}")
            log.append(f"{TODAY.isoformat()} | {e['id']} | not stated (finder)")
            continue
        if br is None:
            br = R.Browser().__enter__()
        txt = " " + norm(page_text(u, br)) + " "
        if free:
            ok = bool(re.search(r" (free|complimentary|no charge) ", txt))
        else:
            ok = amt > 0 and any(f" {f} " in txt or f" aed{f} " in txt or f" {f}aed " in txt for f in num_forms(amt))
        if not ok:
            print(f"PF|NOCONF|{e['id']}|{e['start_date']}|{e['title'][:60]}|{res.get('price_text')}|{u}|{quote[:80]}")
            log.append(f"{TODAY.isoformat()} | {e['id']} | unreadable (finder)")
            continue
        cur = str(res.get("currency") or "AED").upper()
        if not free and cur != "AED":
            # 10.12.2026: Platinumlist i inne sklepy pokazują botowi (serwer w USA) ceny przeliczone na USD – w ZEA cena jest w AED.
            print(f"PF|NOCONF|{e['id']}|{e['start_date']}|{e['title'][:60]}|waluta {cur} (przeliczona przez sklep)|{u}")
            log.append(f"{TODAY.isoformat()} | {e['id']} | foreign currency (finder)")
            continue
        if free:
            s = {"is_free": True, "price_text": "Free", "price_min_aed": 0}
        else:
            pt = R.clean_price(str(res.get("price_text") or f"{cur} {amt:g}"))[:60]
            s = {"is_free": False, "price_text": pt}
            if cur == "AED":
                s["price_min_aed"] = float(amt)
        upd.append({"id": e["id"], "set": s})
        log.append(f"{TODAY.isoformat()} | {e['id']} | set (finder)")
        print(f"PF|OK|{e['id']}|{e['start_date']}|{e['title'][:60]}|{s['price_text']}|{u}")
    if br is not None:
        br.__exit__(None, None, None)
    cost = usage["in"] * 0.10e-6 + usage["out"] * 0.50e-6 + usage["search"] * 0.01
    print(f"PF|SUMMARY|ustawiono {len(upd)} z {len(ev)}|wyszukiwania {usage['search']}|ok. {cost:.2f} USD")
    if log:
        open(p, "a", encoding="utf-8").write("\n".join(log) + "\n")
    if upd:
        fn = f"manual/prices-{TODAY.isoformat()}{os.environ.get('SUFFIX') or ''}.json"
        json.dump({"note": "Ceny znalezione przez bot price_finder (strona organizatora/miejsca/sprzedawcy biletów, kwota sprawdzona na stronie, bez przeliczania walut)",
                   "update_event_ids": upd}, open(os.path.join(ROOT, fn), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"PF|FILE|{fn}")


main()
