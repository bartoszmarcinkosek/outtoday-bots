"""Porównanie kart ze stroną źródłową – wydarzenia, miejsca i (od 30.11.2026, zamiast nocnej kontroli 2) oferty. Decyzja właściciela 30.11.2026.
Karty (wydarzenia, miejsca, oferty) z czytelną stroną i bez sprzeczności dostają znaczek „Verified with the organiser” (manual/verified-<data>.json, verified_deal_ids).
Każda karta raz na 7 dni (stan: audit/source_checked.json), do MAX_ITEMS na noc, najdłużej niesprawdzane najpierw.
Niczego nie zmienia: sprzeczności dopisuje do audit/content_issues.txt jako `open` (pole „src:<pole>”), nocna kontrola potwierdza je i poprawia."""
import concurrent.futures as cf
import datetime as dt
import json
import os
import re

import requests
import anthropic

import cachefix  # noqa: F401
from full_audit import excerpt  # noqa: E402 – 23.12.2026: długa strona = początek + okolice nazwy (wcześniej tylko pierwsze 8000 znaków)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
MAX_ITEMS = int(os.environ.get("MAX_ITEMS") or 300)
KINDS = set((os.environ.get("KINDS") or "event,place,deal").split(","))  # 1.12.2026: przebieg tylko dla miejsc (nadrabianie zaległości)
STATE = os.path.join(ROOT, "audit/source_checked.json")
ISSUES = os.path.join(ROOT, "audit/content_issues.txt")
NOW = dt.datetime.utcnow() + dt.timedelta(hours=4)
TODAY = NOW.date().isoformat()
URL, KEY = os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36", "Accept-Language": "en"}
SOCIAL = ("instagram.com", "facebook.com", "tiktok.com", "wa.me", "linkedin.com", "x.com", "twitter.com", "youtube.com")

RULES = f"""You compare one card of OutToday (an app with events and places in the UAE) with the text of its official source page. Today is {TODAY}.
Report ONLY contradictions that the page text PROVES, with a short exact quote:
- the event is cancelled, postponed or sold out for good; the place is closed (permanently, or "until further notice", or for renovation);
- the page gives a different date, start time, price or venue than the card;
- the page is clearly about a different event/place, or about a past edition (an earlier year) only;
- for a DEAL (days_of_week: 0 = Sunday … 6 = Saturday): the page is the venue's offers page and clearly no longer shows this offer, or it was replaced;
  the page gives other days, hours or price for this offer; the page shows that the offer has ended.
- a fact the card lacks although the page clearly states it for THIS item: start time, price, weekdays (field "missing", with the value in "problem");
- opening hours of a place that differ from the page; a place shown as paid that the page calls free; "sold out", "fully booked" or "ended" for a one-day event;
- a page saying families or children are welcome (kids' price, kids' area) when the card has kid_friendly false.
- a card price that equals the page's CHILD ticket price while the page lists a higher adult price (field price; quote both prices).
Do NOT report: price differences under 8%; a USD amount on the page when the card's AED amount is that amount x 3.67 (within 5%) - BUT DO report a card whose AED number is the same number as the page's USD amount (USD written as AED); a card start time equal to the page's "Doors" time when the page also lists a later or different "Start" time (doors time is accepted); a date range on a shop/mall listing that is only the listing or ticket-sale period for a one-day event (e.g. "26 Nov—31 Dec" for a New Year's Eve event); a year in a page title or meta tag that differs from the event year when the page dates and weekdays match the card; a card start date in the past when the page shows the next dates of the same recurring series; vendor/stall fees (the card price is for visitors); sold-out dates; details the page simply does not mention, pages that are empty/blocked/generic home pages, small wording differences,
a price on the card that is one of several prices on the page, times that fit inside the page's times, missing year on the page.
Also say whether the page CONFIRMS the card: confirmed=true only when the page clearly shows this same event/place/offer and its key facts
(for an event its date; for a deal its days or price; for a place that it is open) agree with the card. A home page, a list without dates or a page
that does not mention the item = confirmed false.
Reply with JSON only: {{"confirmed": true|false, "issues": [{{"field": "date|time|price|venue|status|hours|kids|missing|other", "problem": "<max 22 words>", "quote": "<exact words from the page, max 15 words>"}}]}} — empty list when nothing is proven."""


def sb(table, params):
    out, off = [], 0
    while True:
        r = requests.get(f"{URL}/rest/v1/{table}", headers={"apikey": KEY, "Authorization": f"Bearer {KEY}"}, timeout=60, params={**params, "limit": "1000", "offset": str(off)})
        r.raise_for_status()
        rows = r.json()
        out += rows
        if len(rows) < 1000:
            return out
        off += 1000


def page(u):
    try:
        r = requests.get(u, headers=UA, timeout=25)
        if r.status_code != 200:
            return ""
        t = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", r.text)
        ld = " ".join(re.findall(r'(?is)<script[^>]+ld\+json[^>]*>(.*?)</script>', r.text))[:2000]  # 23.12.2026: dane strukturalne (data, cena, wyprzedane)
        return re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", t))[:60000] + (f" [structured data] {ld}" if ld else "")
    except Exception:
        return ""


def main():
    ev = sb("events", {"select": "id,title,venue,city,start_date,end_date,start_time,end_time,price_text,is_free,kid_friendly,official_url", "status": "eq.approved",
                       "or": f"(end_date.gte.{TODAY},and(end_date.is.null,start_date.gte.{TODAY}))"})
    pl = sb("places", {"select": "id,name,area,city,price_text,is_free,kid_friendly,hours_text,official_url,verified_at", "status": "eq.approved"})
    dl = sb("deals", {"select": "id,title,venue,area,city,deal_type,days_of_week,start_time,end_time,price_text,valid_until,kid_friendly,official_url", "status": "eq.approved"})
    items = [("event", x) for x in ev] + [("place", x) for x in pl] + [("deal", x) for x in dl]
    items = [(k, x) for k, x in items if k in KINDS and str(x.get("official_url") or "").startswith("http") and not any(s in x["official_url"] for s in SOCIAL)]
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    week = (NOW.date() - dt.timedelta(days=7)).isoformat()
    if os.environ.get("UNVERIFIED"):  # 1.12.2026: nadrabianie – tylko karty bez znaczka, niezależnie od daty ostatniego sprawdzenia
        todo = [(k, x) for k, x in items if not x.get("verified_at")][:MAX_ITEMS]
    else:
        todo = sorted([(k, x) for k, x in items if state.get(x["id"], "") < week], key=lambda t: state.get(t[1]["id"], ""))[:MAX_ITEMS]
    for _, x in todo:
        x.pop("verified_at", None)
    print(f"SV|cards with page {len(items)} | to check tonight {len(todo)}")
    with cf.ThreadPoolExecutor(8) as ex:
        pages = list(ex.map(lambda t: page(t[1]["official_url"]), todo))
    if os.environ.get("BROWSER"):  # strony, których zwykłe pobranie nie przeczytało (JS) – prawdziwa przeglądarka botów
        import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import run as R
        with R.Browser() as br:
            for i, ((k, x), t) in enumerate(zip(todo, pages)):
                if len(t) >= 400:
                    continue
                u = x["official_url"]
                try:
                    if R.robots_allows(u)[0]:
                        p = br.fetch(u)
                        if (p.get("status") or 0) < 400:
                            pages[i] = re.sub(r"\s+", " ", p.get("full_text") or p.get("text") or "")[:8000]
                except Exception:
                    pass
    client = anthropic.Anthropic()
    found = n = 0
    verified = []
    for (kind, x), txt in zip(todo, pages):
        state[x["id"]] = TODAY
        if len(txt) < 400:
            continue  # strona pusta/zablokowana – martwe linki łapie kontrola linków
        n += 1
        card = {k: v for k, v in x.items() if v not in (None, "", []) and k != "id"}
        try:
            r = client.messages.create(model=MODEL, max_tokens=1200, system=RULES, messages=[{"role": "user", "content":
                f"KIND: {kind}\nCARD: {json.dumps(card, ensure_ascii=False)}\n\nPAGE TEXT:\n{excerpt(txt, card, 14000)}"}])
            t = "".join(getattr(b, "text", "") or "" for b in r.content if getattr(b, "type", "") == "text")
            res = json.JSONDecoder().raw_decode(t[t.index("{"):])[0]
            iss = res.get("issues") or []
        except SystemExit:
            raise
        except Exception as e:
            print(f"SV|ERR|{x['id']}|{type(e).__name__}")
            continue
        title = str(x.get("title") or x.get("name") or "").replace("|", "/")
        if not iss and res.get("confirmed") is True:
            verified.append((kind, {"id": x["id"], "date": TODAY}))
        for it in iss:
            q = str(it.get("quote") or "")
            if len(q) < 6 or q.lower()[:25] not in txt.lower():
                continue  # cytat musi naprawdę być na stronie
            found += 1
            line = f"{TODAY} | {kind} | {x['id']} | {title} | src:{it.get('field', '')} | {str(it.get('problem', '')).replace('|', '/')} [strona: „{q.replace('|', '/')}”] | open"
            print("SV|ISSUE|" + line[:300])
            with open(ISSUES, "a", encoding="utf-8") as f:
                f.write(line + "\n")
    json.dump(state, open(STATE, "w", encoding="utf-8"), indent=0, sort_keys=True)
    if verified:
        fn = f"manual/verified-{TODAY}.json"
        json.dump({"note": "Karty porównane ze stroną źródłową przez bot (bez sprzeczności) – znaczek Verified with the organiser",
                   "verified_deal_ids": [v for k, v in verified if k == "deal"], "verified_place_ids": [v for k, v in verified if k == "place"],
                   "verified_event_ids": [v for k, v in verified if k == "event"]},
                  open(os.path.join(ROOT, fn), "w", encoding="utf-8"), indent=0)
        print(f"SV|FILE|{fn}")
    print(f"SV|SUMMARY|read {n} pages|issues {found}|verified {len(verified)}")


main()
