"""Godziny startu dla wydarzeń bez godziny (zgoda Bartosza 1.12.2026: jednorazowo ok. 5 USD, potem co noc tylko nowe).
Dla każdego wydarzenia (najbliższe najpierw) model z wyszukiwaniem szuka godziny startu TEGO wydarzenia w TYM dniu na stronie
organizatora, miejsca albo sprzedawcy biletów. Godzinę wpisuje tylko, gdy strona naprawdę zawiera podany cytat z godziną
(sprawdzone pobraniem strony). Wynik: manual/times-<data>.json (update_event_ids) + audit/notime_checked.txt.
Użycie: python3 bot/time_finder.py   (ANTHROPIC_API_KEY, SUPABASE_*, ALLOW_SEARCH=1; LIMIT=200, DAYS=45)"""
import datetime as dt, json, os, re, sys
import anthropic, requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R

MODEL = os.environ.get("BOT_MODEL") or R.MODEL
LIMIT = int(os.environ.get("LIMIT") or 200)
DAYS = int(os.environ.get("DAYS") or 45)
FROM = int(os.environ.get("FROM_DAYS") or 0)
CATS = set(filter(None, (os.environ.get("CATS") or "").split(",")))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TODAY = R.today_uae()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36", "Accept-Language": "en"}
BAD = ("timeout", "whatson", "yalla", "wikipedia", "tripadvisor", "lovin", "blog", "reddit", "facebook.com", "tiktok.com", "allevents", "koobit", "cobone", "groupon")
RULES = f"""You find the START TIME of one event in the United Arab Emirates. Today is {TODAY.isoformat()}. Use web search.
Use only the organiser's, the venue's or an official ticket seller's page (Platinumlist, Ticketmaster, Eventbrite, Virgin Megastore, the venue site,
the organiser site). The time must be for THIS event on THIS date (or the doors/gates time, e.g. "Doors 21:00", "Gates open 16:00").
Opening hours of the venue, times of another date, or a time you infer are NOT acceptable. If unsure, answer null.
Reply with JSON only: {{"start_time": "HH:MM" | null, "end_time": "HH:MM" | null, "url": "<page where it is stated>", "quote": "<exact words from that page containing the time, max 15 words>"}}"""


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


def time_forms(hm):
    h, m = int(hm[:2]), int(hm[3:5])
    h12 = h % 12 or 12
    ap = "pm" if h >= 12 else "am"
    f = {f"{h:02d}:{m:02d}", f"{h}:{m:02d}", f"{h12}:{m:02d}{ap}", f"{h12}:{m:02d} {ap}", f"{h12}.{m:02d}{ap}", f"{h12}.{m:02d} {ap}", f"{h:02d}.{m:02d}"}
    if m == 0:
        f |= {f"{h12}{ap}", f"{h12} {ap}"}
    return f


def main():
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    end = (TODAY + dt.timedelta(days=DAYS)).isoformat()
    ev = db.get("events", {"select": "id,title,venue,city,category,start_date,end_date,official_url", "status": "eq.approved", "start_time": "is.null",
                           "start_date": f"gte.{TODAY.isoformat()}", "limit": "3000"})
    start = (TODAY + dt.timedelta(days=FROM)).isoformat()
    ev = [e for e in ev if start <= e["start_date"] <= end and (not CATS or e.get("category") in CATS) and (not e.get("end_date") or (dt.date.fromisoformat(e["end_date"]) - dt.date.fromisoformat(e["start_date"])).days <= 3)]
    seen = {}
    p = os.path.join(ROOT, "audit", "notime_checked.txt")
    for l in open(p, encoding="utf-8") if os.path.exists(p) else []:
        q = [x.strip() for x in l.split("|")]
        if len(q) >= 3 and "finder" in l and q[0] >= (TODAY - dt.timedelta(days=7)).isoformat():
            seen[q[1]] = q[2]
    ev = sorted([e for e in ev if e["id"] not in seen], key=lambda e: e["start_date"])[:LIMIT]
    print(f"TF|do sprawdzenia {len(ev)}")
    client = anthropic.Anthropic()
    br = None
    upd, log, usage = [], [], {"in": 0, "out": 0, "search": 0}
    for e in ev:
        q = f"Event: {e['title']}\nVenue: {e.get('venue') or ''}\nCity: {e['city']}\nDate: {e['start_date']}" + (f" to {e['end_date']}" if e.get("end_date") else "") + f"\nKnown link: {e.get('official_url') or '-'}"
        try:
            m = client.messages.create(model=MODEL, max_tokens=1200, system=RULES, messages=[{"role": "user", "content": q}],
                                       tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}])
            usage["in"] += m.usage.input_tokens; usage["out"] += m.usage.output_tokens
            usage["search"] += getattr(getattr(m.usage, "server_tool_use", None), "web_search_requests", 0) or 0
            t = "".join(getattr(b, "text", "") or "" for b in m.content if getattr(b, "type", "") == "text")
            res = json.JSONDecoder().raw_decode(t[t.index("{"):])[0]
        except Exception as ex:
            print(f"TF|ERR|{e['id']}|{type(ex).__name__}: {str(ex)[:150]}")
            continue
        st, u, quote = res.get("start_time"), (res.get("url") or "").strip(), res.get("quote") or ""
        if not st or not re.fullmatch(r"\d{2}:\d{2}", str(st)) or not u.startswith("http") or any(b in u.lower() for b in BAD):
            print(f"TF|NONE|{e['id']}|{e['start_date']}|{e['title'][:60]}|{u}")
            log.append(f"{TODAY.isoformat()} | {e['id']} | not stated (finder)")
            continue
        if br is None:
            br = R.Browser().__enter__()
        txt = norm(page_text(u, br))
        ok = any(norm(f) in txt for f in time_forms(st)) and (not quote or norm(quote)[:30] in txt or len(txt) > 400)
        if not ok:
            print(f"TF|NOCONF|{e['id']}|{e['start_date']}|{e['title'][:60]}|{st}|{u}|{quote[:80]}")
            log.append(f"{TODAY.isoformat()} | {e['id']} | unreadable (finder)")
            continue
        s = {"start_time": st}
        if res.get("end_time") and re.fullmatch(r"\d{2}:\d{2}", str(res["end_time"])):
            s["end_time"] = res["end_time"]
        upd.append({"id": e["id"], "set": s})
        log.append(f"{TODAY.isoformat()} | {e['id']} | set (finder)")
        print(f"TF|OK|{e['id']}|{e['start_date']}|{e['title'][:60]}|{st}|{u}")
    if br is not None:
        br.__exit__(None, None, None)
    cost = usage["in"] * 1e-6 + usage["out"] * 5e-6 + usage["search"] * 0.01
    print(f"TF|SUMMARY|ustawiono {len(upd)} z {len(ev)}|wyszukiwania {usage['search']}|ok. {cost:.2f} USD")
    if log:
        open(p, "a", encoding="utf-8").write("\n".join(log) + "\n")
    if upd:
        fn = f"manual/times-{TODAY.isoformat()}.json"
        json.dump({"note": "Godziny startu znalezione przez bot time_finder (strona organizatora/miejsca/sprzedawcy biletów, godzina sprawdzona na stronie)",
                   "update_event_ids": upd}, open(os.path.join(ROOT, fn), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"TF|FILE|{fn}")


main()
