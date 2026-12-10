"""Bot godzin otwarcia (decyzja właściciela 30.11.2026, zamiast nocnego zadania Claude): dla zatwierdzonych miejsc BEZ godzin
szuka aktualnych, zwykłych godzin otwarcia na oficjalnej stronie miejsca (albo oficjalnej stronie turystyki emiratu).
Najpierw czyta official_url karty; gdy strona nic nie daje – web search (bez agregatorów i blogów).
Zapisuje tylko pewne godziny z cytatem ze źródła do manual/hours-bot-<data>.json (update_place_ids: hours_text + hours);
niepewne dopisuje do audit/hours_skip.txt. Użycie: python3 bot/hours_find.py (MAX_PLACES=200)."""
import datetime as dt
import json
import os
import re
from urllib.parse import urlparse

import requests
import anthropic

import cachefix  # noqa: F401

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
MAX_PLACES = int(os.environ.get("MAX_PLACES") or 200)
# 30.11.2026: druga runda dla miejsc ogólnodostępnych (parki, corniche, nabrzeża, souki, ścieżki) – CATS=parks,markets,attractions,
# IGNORE_SKIP=1, NAME_RE=regex nazw; „Open 24 hours” tylko gdy źródło oficjalne/turystyczne tak podaje.
CATS = {c for c in (os.environ.get("CATS") or "").split(",") if c}
IGNORE_SKIP = os.environ.get("IGNORE_SKIP") == "1"
NAME_RE = re.compile(os.environ.get("NAME_RE") or ".", re.I)
# 9.12.2026 (Bartosz „tak”): PARTIAL=1 – gdy strona podaje godziny tylko dla części dni, pokazujemy to, co podaje pewnie
# (tekst z dopiskiem „other days: check with the venue”); tabela godzin zostaje pusta, więc apka nie pokazuje „Open now / Closed”.
PARTIAL = os.environ.get("PARTIAL") == "1"
SKIP = os.path.join(ROOT, "audit/hours_skip.txt")
TODAY = (dt.datetime.utcnow() + dt.timedelta(hours=4)).date().isoformat()
URL, KEY = os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36", "Accept-Language": "en"}
NO_HOURS_CATS = {"beaches", "daytrips"}
BLOCKED = ["timeoutdubai.com", "timeout.com", "whatson.ae", "lovin.co", "curlytales.com", "tripadvisor.com", "tripadvisor.ae", "zomato.com",
           "facebook.com", "instagram.com", "tiktok.com", "reddit.com", "youtube.com", "yelp.com", "klook.com", "getyourguide.com",
           "viator.com", "headout.com", "musement.com", "tiqets.com", "dubaitravelblog.com", "insydo.com", "wanderlog.com", "holidify.com",
           "thrillophilia.com", "dubai-online.com", "propertyfinder.ae", "bayut.com", "mybayut.com", "wikipedia.org", "google.com"]
DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

RULES = f"""You find the CURRENT regular weekly opening hours of one place in the UAE for OutToday, an app for going out. Today is {TODAY}.
Trust only: the place's own official website, or the official tourism authority of its emirate (visitdubai.com, visitabudhabi.ae, visitsharjah.com,
visitrasalkhaimah.com, visitajman.ae, fujairah tourism, visitummalquwain.ae) or a government site. Never blogs, listicles, booking or review sites.
Ignore Ramadan, Eid and other holiday exceptions. If the sources disagree, if hours are seasonal and the current season is unclear, if the place
works by booking only / fixed session times, or if it seems closed, answer found=false. Never guess.
A public open-access area (corniche, waterfront, promenade, public park, open-air souk district, cycling or running track) may be set to
open 24 hours (hours_text "Open 24 hours") ONLY when the official or tourism source says so (e.g. "open 24/7", "open all day and night", "always open").
Reply with JSON only:
{{"found": true|false, "source_url": "<exact page>", "quote": "<exact words from the source with the hours, max 25 words>",
"hours_text": "<short English, e.g. 'Daily 10:00–22:00' or 'Sat–Thu 9:00–18:00, Fri 14:00–18:00'>",
"days": {{"Sun": [["HH:MM","HH:MM"]], "Mon": [...], ...}} (24h; omit closed days; midnight close = "24:00"; after-midnight close like ["18:00","01:00"]; open 24 h = [["00:00","24:00"]] every day),
"reason": "<why not found, max 12 words>"}}"""
if PARTIAL:
    RULES += """
PARTIAL HOURS: if the official source clearly states regular hours for SOME days of the week and says nothing about the other days,
answer found=true with "partial": true, list only the stated days in "days", and write hours_text for those days followed by
" · other days: check with the venue" (e.g. "Sat–Thu 8:00–20:00 · other days: check with the venue"). Never fill in the missing days.
Calendar-only hours, show times, booking-only and closed places are still found=false."""


def sb(table, params):
    out, off = [], 0
    while True:
        r = requests.get(f"{URL}/rest/v1/{table}", headers={"apikey": KEY, "Authorization": f"Bearer {KEY}"}, timeout=60,
                         params={**params, "limit": "1000", "offset": str(off)})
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
        return re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", t))
    except Exception:
        return ""


def ask(client, msg, search):
    kw = {"tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 2, "blocked_domains": BLOCKED}]} if search else {}
    r = client.messages.create(model=MODEL, max_tokens=1500, system=RULES, messages=[{"role": "user", "content": msg}], **kw)
    t = "".join(getattr(b, "text", "") or "" for b in r.content if getattr(b, "type", "") == "text")
    i = t.rfind('{"found"')
    return json.JSONDecoder().raw_decode(t[i:])[0] if i >= 0 else {"found": False, "reason": "no JSON"}


def to_hours(days):
    out = {}
    for i, d in enumerate(DAYS):
        v = (days or {}).get(d)
        if not v:
            continue
        spans = []
        for s in v:
            if isinstance(s, list) and len(s) == 2 and all(re.match(r"^\d\d:\d\d$", str(x)) for x in s):
                spans.append([str(s[0]), str(s[1])])
        if spans:
            out[str(i)] = spans
    return out


def main():
    skip = set()
    if os.path.exists(SKIP):
        skip = {l.split("|")[0].strip() for l in open(SKIP, encoding="utf-8") if l.strip()}
    pl = sb("places", {"select": "id,name,area,city,category,hours_text,official_url", "status": "eq.approved"})
    todo = [p for p in pl if not (p.get("hours_text") or "").strip() and (p.get("category") or "") not in NO_HOURS_CATS
            and (IGNORE_SKIP or p["id"] not in skip) and (not CATS or (p.get("category") or "") in CATS) and NAME_RE.search(p.get("name") or "")]
    print(f"HF|places {len(pl)} | without hours (to check) {len(todo)}")
    client = anthropic.Anthropic()
    upd, skipped = [], []
    for p in todo[:MAX_PLACES]:
        name = f"{p['name']} ({p.get('area') or ''}, {p.get('city') or ''})"
        url = str(p.get("official_url") or "")
        try:
            x = {"found": False}
            txt = page(url) if url.startswith("http") else ""
            if len(txt) > 400:
                x = ask(client, f"Place: {name}\nOFFICIAL PAGE {url}:\n{txt[:9000]}", False)
                if x.get("found"):
                    x["source_url"] = x.get("source_url") or url
                    if str(x.get("quote") or "").lower()[:20] not in txt.lower():
                        x = {"found": False, "reason": "quote not on page"}
            if not x.get("found"):
                x = ask(client, f"Place: {name}. Official site (may be outdated): {url or 'unknown'}. Find its current regular opening hours.", True)
        except SystemExit:
            raise
        except Exception as e:
            print(f"HF|ERR|{p['name'][:50]}|{type(e).__name__}: {str(e)[:100]}")
            continue
        src = str(x.get("source_url") or "")
        host = urlparse(src).netloc.lower().replace("www.", "")
        hours = to_hours(x.get("days"))
        bad_src = not src.startswith("http") or any(host == b or host.endswith("." + b) for b in BLOCKED)
        if not x.get("found") or not hours or bad_src or not x.get("hours_text") or len(str(x.get("quote") or "")) < 8:
            why = str(x.get("reason") or ("source not official" if bad_src else "no clear hours"))[:80].replace("|", "/")
            skipped.append(f"{p['id']} | {p['name']} | bot: {why} | {TODAY}")
            print(f"HF|SKIP|{p['name'][:50]}|{why}")
            continue
        part = bool(x.get("partial")) or len(hours) < 7 and "other days" in str(x.get("hours_text")).lower()
        if part and not PARTIAL:
            skipped.append(f"{p['id']} | {p['name']} | bot: partial week only | {TODAY}")
            continue
        upd.append({"id": p["id"], "set": {"hours_text": str(x["hours_text"])[:160], "hours": {} if part else hours}})
        print(f"HF|SET|{p['name'][:50]}|{x['hours_text']}|{host}|„{str(x.get('quote'))[:90]}”")
    if skipped:
        with open(SKIP, "a", encoding="utf-8") as f:
            f.write("\n".join(skipped) + "\n")
    if upd:
        fn = f"manual/hours-bot-{TODAY}{os.environ.get('FILE_SUFFIX') or ''}.json"
        json.dump({"note": "Godziny otwarcia znalezione przez bot godzin (oficjalne strony, cytat sprawdzony)", "update_place_ids": upd},
                  open(os.path.join(ROOT, fn), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"HF|FILE|{fn}")
    print(f"HF|SUMMARY|set {len(upd)}|skipped {len(skipped)}")


main()
