"""Bot „lista wskazówek” (decyzja właściciela 29.11.2026): bierze pozycje z audit/hints.txt (zrzuty z kont z okazjami – to tylko
wskazówka), szuka OFICJALNEJ strony lokalu/organizatora, czyta z niej datę, godziny i cenę i zapisuje tylko potwierdzone
do manual/hints-<data>.json (stosuje je manual-add.yml z bramką QA). Pewne -> approved, wątpliwe -> pending, brak strony -> nic.
Stan: audit/hints_done.json. Użycie: python3 bot/hints_bot.py  (MAX_HINTS=200)"""
import datetime as dt
import json
import os
import re
import sys
from urllib.parse import urlparse

import requests
import anthropic

sys.path.insert(0, os.path.dirname(__file__))
import cachefix  # noqa: F401,E402
import run as R  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
MAX_HINTS = int(os.environ.get("MAX_HINTS") or 200)
STATE = os.path.join(ROOT, "audit/hints_done.json")
TODAY = (dt.datetime.utcnow() + dt.timedelta(hours=4)).date().isoformat()
BLOCKED = ["timeoutdubai.com", "timeout.com", "whatson.ae", "lovin.co", "curlytales.com", "dubaidailydeals.com", "cobone.com", "groupon.ae",
           "theentertainerme.com", "tripadvisor.com", "zomato.com", "facebook.com", "instagram.com", "tiktok.com", "visitdubai.com",
           "khaleejtimes.com", "gulfnews.com", "thenationalnews.com", "factmagazines.com", "bbcgoodfoodme.com", "hotelandrest.com",
           "dubaitravelblog.com", "insydo.com", "eatapp.co", "secretbrunch.co", "mybrunch.ae", "brunchdubai.com", "reddit.com", "youtube.com"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36", "Accept-Language": "en"}
FEST = re.compile(r"christmas|festive|boxing day|santa|xmas|panto|winter|tree light|noel|natale", re.I)

RULES = f"""You research one festive listing for OutToday, an app with events in the UAE. Today is {TODAY}.
The hint comes from a deals aggregator and is NOT a source. Use web search to find the OFFICIAL page of the venue, hotel, organiser or its official ticket seller
(for example the hotel's or restaurant's own site, sevenrooms, platinumlist) that confirms THIS offer for the 2026 festive season. Never use listicles, news, blogs or aggregators.
Take every fact (date, times, prices, what is included) from the official page only. If the official page shows a different price or time than the hint, the page wins.
If you cannot find an official page that confirms this exact offer for December 2026 (not last year's), answer found=false. Do not guess.
Reply with JSON only:
{{"found": true|false, "official_url": "<exact page url>", "title": "<short natural English title, e.g. 'Christmas Day Brunch at Mowsem'>", "venue": "<venue, hotel>",
"start_date": "YYYY-MM-DD", "end_date": "YYYY-MM-DD or null", "start_time": "HH:MM or null", "end_time": "HH:MM or null",
"price_text": "<prices exactly as the page states them, short, or null>", "is_free": true|false, "kid_friendly": true|false,
"description": "<2-3 plain sentences for app users describing the experience itself (food, entertainment, setting). NEVER mention the page, the website, the source, the hint, a listing, or what is missing or unknown>",
"proof": "<short exact quote from the official page with the date or price>", "confidence": "high|medium|low"}}"""


# 17.12.2026: miasto było wpisane na stałe „Dubai” (karta ANZU z Ras Al Khaimah weszła jako Dubaj) – teraz z pola „gdzie” wskazówki
CITIES = [("Ras Al Khaimah", r"ras al[ -]khaimah|\bRAK\b|marjan|al hamra"), ("Abu Dhabi", r"abu dhabi|yas island|saadiyat"), ("Al Ain", r"\bal ain\b"),
          ("Sharjah", r"sharjah|khorfakkan|kalba"), ("Ajman", r"ajman"), ("Umm Al Quwain", r"umm al quwain|\bUAQ\b"), ("Fujairah", r"fujairah|dibba")]


def hint_city(h):
    t = f"{h.get('where') or ''} {h.get('venue') or ''}"
    for city, pat in CITIES:
        if re.search(pat, t, re.I):
            return city
    return "Dubai"


META = re.compile(r"\b(pages?|hint|snippet|listing|listed|lists|official|aggregator|brochure|website|I could|I checked|null|does not (state|say|mention|list|confirm))\b", re.I)


def clean(desc, fallback):
    parts = [x.strip() for x in re.split(r"(?<=[.!?])\s+", str(desc or "")) if x.strip()]
    keep = [x for x in parts if not META.search(x)]
    return " ".join(keep) or fallback


def page_text(u):
    try:
        r = requests.get(u, headers=UA, timeout=25)
        if r.status_code != 200:
            return None
        t = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", r.text)
        return re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", t))
    except Exception:
        return None


def main():
    hints = []
    for l in open(os.path.join(ROOT, "audit/hints.txt"), encoding="utf-8"):
        p = [x.strip() for x in l.split("|")]
        if len(p) >= 7 and not l.startswith("#"):
            hints.append(dict(zip(("what", "venue", "where", "date", "time", "price", "category"), p), raw=l.strip()))
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    ev = db.get("events", {"select": "title,venue,start_date,end_date,status", "end_date": "gte." + TODAY, "limit": "20000"})
    ev += db.get("events", {"select": "title,venue,start_date,end_date,status", "end_date": "is.null", "start_date": "gte." + TODAY, "limit": "20000"})
    client = anthropic.Anthropic()
    out, n = [], 0
    for h in hints:
        if h["raw"] in state or n >= MAX_HINTS:
            continue
        d1, _, d2 = h["date"].partition(">")
        d2 = d2 or d1
        key = R.norm(re.sub(r"\(.*?\)", "", h["venue"]))
        first = R.norm(h["where"].split(",")[0])
        have = [e for e in ev if e["status"] != "rejected" and e["start_date"] <= d2 and (e.get("end_date") or e["start_date"]) >= d1
                and re.search(r"\b" + re.escape(key) + r"\b", R.norm((e.get("title") or "") + " " + (e.get("venue") or "")))
                and (len(key) > 6 or not first or first in R.norm((e.get("title") or "") + " " + (e.get("venue") or "")) or d1 != d2)
                and (d1 != d2 or re.search(r"brunch|lunch|roast|dinner|santa|tree|christmas|boxing", e.get("title") or "", re.I))]
        if have:
            state[h["raw"]] = "have"
            print(f"HX|HAVE|{h['what']}|{h['venue']}|{have[0]['title'][:60]}")
            continue
        n += 1
        try:
            r = client.messages.create(model=MODEL, max_tokens=2000, system=RULES,
                                       tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 2, "blocked_domains": BLOCKED}],
                                       messages=[{"role": "user", "content": f"Hint: {h['what']} at {h['venue']} ({h['where']}), Dubai, date {h['date']}, time {h['time'] or 'unknown'}, price hint {h['price'] or 'unknown'}."}])
            txt = "".join(getattr(b, "text", "") or "" for b in r.content if getattr(b, "type", "") == "text")
            i = txt.rfind('{"found"')
            x = json.JSONDecoder().raw_decode(txt[i:])[0] if i >= 0 else {"found": False}
        except SystemExit:
            raise
        except Exception as e:
            print(f"HX|ERR|{h['venue']}|{type(e).__name__}: {str(e)[:120]}")
            continue
        url = str(x.get("official_url") or "")
        host = urlparse(url).netloc.lower().replace("www.", "")
        if not x.get("found") or not url.startswith("http") or any(host == b or host.endswith("." + b) for b in BLOCKED) or not re.match(r"2026-1[12]-\d\d|2027-01", str(x.get("start_date") or "")):
            state[h["raw"]] = "notfound"
            print(f"HX|NOTFOUND|{h['what']}|{h['venue']}|{url[:80]}")
            continue
        if not (d1 <= x["start_date"] <= d2) and d1 == d2:
            state[h["raw"]] = "otherdate"
            print(f"HX|OTHERDATE|{h['what']}|{h['venue']}|{x['start_date']}|{url[:80]}")
            continue
        t = page_text(url)
        nums = re.findall(r"\d{2,5}", (x.get("price_text") or "").replace(",", ""))
        ok = bool(t) and bool(FEST.search(t)) and x.get("confidence") == "high" and (not nums or any(n_ in t.replace(",", "") for n_ in nums))
        e = {"title": str(x.get("title") or f"{h['what']} at {h['venue']}")[:110], "category": h["category"], "start_date": x["start_date"], "city": hint_city(h),
             "venue": x.get("venue") or f"{h['venue']}, {h['where']}", "official_url": url, "kid_friendly": bool(x.get("kid_friendly")), "is_free": bool(x.get("is_free")),
             "description": clean(x.get("description"), f"{h['what']} at {h['venue']}, {h['where']}."), "status": "approved" if ok else "pending", "source_name": host,
             "note": f"wskazówka z konta z okazjami; dowód ze strony: {str(x.get('proof') or '')[:160]}"}
        if not re.search(r"\b" + re.escape(key.split(" (")[0].split(" / ")[0]) + r"\b", R.norm(e["title"])):
            e["title"] = (e["title"] + " at " + h["venue"])[:110]
        for k in ("end_date", "start_time", "end_time", "price_text"):
            v = x.get(k)
            if k == "price_text" and v:
                v = re.sub(r"\s*\((per|as per|according)[^)]*\)", "", str(v)).strip()
            if v and str(v).lower() != "null" and (k not in ("start_time", "end_time") or re.match(r"^\d\d:\d\d$", str(v))):
                e[k] = v
        if e.get("end_date") == e["start_date"]:
            e.pop("end_date")
        out.append(e)
        state[h["raw"]] = e["status"]
        print(f"HX|{'ADD' if ok else 'PENDING'}|{e['title']}|{e['start_date']}|{e.get('start_time', '')}|{e.get('price_text', '')[:50]}|{url[:90]}|page:{'ok' if t else 'blocked'}")
    # UWAGA: bramka QA w manual-add.yml zatwierdza KAŻDĄ pozycję „pending” z pliku manual (30.11.2026: niepewne karty trafiły tak do apki).
    # Dlatego do pliku manual idą tylko pewne (approved); niepewne czekają w audit/hints_pending.json na ręczne sprawdzenie strony.
    pend = [e for e in out if e["status"] != "approved"]
    out = [e for e in out if e["status"] == "approved"]
    if pend:
        pf = os.path.join(ROOT, "audit/hints_pending.json")
        old = json.load(open(pf, encoding="utf-8")) if os.path.exists(pf) else []
        json.dump(old + pend, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if out:
        f = os.path.join(ROOT, f"manual/hints-{TODAY}-{dt.datetime.utcnow().strftime('%H%M')}.json")
        json.dump({"events": out}, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("HX|FILE|manual/" + os.path.basename(f))
    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    c = {}
    for v in state.values():
        c[v] = c.get(v, 0) + 1
    print(f"HX|SUMMARY|searched {n}|{c}")


main()
