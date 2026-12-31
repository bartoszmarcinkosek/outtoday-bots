"""Godzina wydarzenia z GRAFIKI posta na Instagramie (Bartosz 9.12.2026: „2. ok”).
Wydarzenia bez godziny startu (start w ciągu DAYS dni, domyślnie 30), których link to post OFICJALNEGO konta:
bot pobiera obrazek posta (Graph API business_discovery) i pyta model, czy grafika lub opis wyraźnie podaje godzinę startu
TEGO wydarzenia w TYM dniu. Pewne → manual/ig-times-<data>.json (fix_ids start_time/end_time) + wpis w audit/notime_checked.txt.
Koszt: ok. 0,0003 USD za post (Haiku, obrazek zmniejszony do 768 px). Użycie: python bot/ig_time_image.py [--dry-run]"""
import argparse
import base64
import collections
import datetime as dt
import io
import json
import os
import re
import sys
import time

import anthropic
import requests
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import cachefix  # noqa: F401,E402  (budżet miesięczny + zapis kosztu)
import run as R  # noqa: E402
from instagram import G, ig_user_id, _pace  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DAYS = int(os.environ.get("DAYS") or 30)
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
TOOL = {"name": "event_time", "description": "Start time of the event, only if clearly stated.", "input_schema": {"type": "object", "properties": {
    "same_event": {"type": "boolean", "description": "True only if the post is clearly about THIS event (same name or same kind of event at this venue, same date or a weekly date that includes it)."},
    "start_time": {"type": ["string", "null"], "description": "Start time HH:MM 24h as written on the image or caption for this date (doors time counts if it is the only time). Null if not clearly written, if several sessions per day, or if it is the venue's opening hours."},
    "end_time": {"type": ["string", "null"], "description": "End time HH:MM 24h if written, else null."},
    "quote": {"type": "string", "description": "The exact words/numbers on the image or caption that give the time (max 15 words)."},
    "is_free": {"type": "boolean", "description": "True only if the image or caption clearly says entry is free (free entry, free admission, no charge). False otherwise."},
    "price_aed": {"type": ["number", "null"], "description": "Lowest ticket/entry price in AED for this event, exactly as written (AED/Dhs/درهم). Null if no price, if only another currency, or if unclear. Never convert currencies."},
    "price_text": {"type": ["string", "null"], "description": "Short price line in English as written, max 60 chars, e.g. 'AED 150' or 'From AED 95, includes 2 drinks'. Null if no price."},
    "price_quote": {"type": "string", "description": "The exact words/numbers on the image or caption that give the price (max 15 words), or empty."}},
    "required": ["same_event", "start_time", "end_time", "quote", "is_free", "price_aed", "price_text", "price_quote"]}}


def shrink(url: str) -> str | None:
    try:
        b = requests.get(url, timeout=30).content
        im = Image.open(io.BytesIO(b)).convert("RGB")
        im.thumbnail((768, 768))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=80)
        return base64.b64encode(out.getvalue()).decode()
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    t = R.today_uae()
    # 13.12.2026 (Bartosz „Tak”): poza godziną bot czyta z plakatu także CENĘ (karty z Instagrama to 280 z 447 bez ceny).
    ev = db.get("events", {"select": "id,title,city,start_date,end_date,start_time,price_text,price_min_aed,is_free,official_url,source_name,venue",
                           "status": "eq.approved", "official_url": "like.*instagram.com*",
                           "or": f"(end_date.gte.{t},and(end_date.is.null,start_date.gte.{t}))", "limit": "5000"})
    need_time = lambda e: not e.get("start_time") and not e.get("end_date")  # noqa: E731  (godzina tylko dla jednodniowych)
    need_price = lambda e: not e.get("is_free") and e.get("price_min_aed") is None and not e.get("price_text")  # noqa: E731
    ev = [e for e in ev if t <= dt.date.fromisoformat(e["start_date"]) <= t + dt.timedelta(days=DAYS) and (need_time(e) or need_price(e))]
    code = lambda u: (re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([^/?#]+)", u or "") or [None, None])[1]  # noqa: E731
    by = collections.defaultdict(list)
    for e in ev:
        m = re.search(r"@([A-Za-z0-9_.]+)", e.get("source_name") or "")
        if m:
            by[m.group(1)].append(e)
    print(f"IT|START|wydarzeń z postem bez godziny lub ceny: {len(ev)} (bez godziny {sum(map(need_time, ev))}, bez ceny {sum(map(need_price, ev))}), kont: {len(by)}")
    tok = os.environ["IG_ACCESS_TOKEN"].strip()
    ig = ig_user_id(tok)
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip(), max_retries=4)
    fixes, log = [], []
    for h, es in sorted(by.items(), key=lambda kv: min(x["start_date"] for x in kv[1])):
        # 14.12.2026: było media.limit(80) z children – jedno zapytanie zużywało dużo limitu czasu/CPU aplikacji i limit kończył
        # się po ~50 kontach. Teraz 25 postów (karty są z ostatnich tygodni) i tempo według X-App-Usage (instagram._pace).
        resp = requests.get(f"{G}/{ig}", params={"fields": f"business_discovery.username({h}){{media.limit(25){{caption,timestamp,permalink,media_type,media_url,thumbnail_url,children{{media_type,media_url}}}}}}",
                                                  "access_token": tok}, timeout=60)
        _pace(resp)
        r = resp.json()
        if "error" in r:
            print(f"IT|ERR|@{h}|{r['error'].get('message', '')[:90]}")
            if "request limit" in r["error"].get("message", ""):
                break
            continue
        posts = {code(m.get("permalink")): m for m in ((r["business_discovery"].get("media") or {}).get("data") or [])}
        for e in es:
            p = posts.get(code(e["official_url"]))
            if not p:
                print(f"IT|NO_POST|{e['id']}|{e['title'][:60]}")
                continue
            urls = [c.get("media_url") for c in ((p.get("children") or {}).get("data") or []) if c.get("media_type") == "IMAGE"][:3]
            if not urls:
                urls = [p.get("media_url") if p.get("media_type") == "IMAGE" else p.get("thumbnail_url")]
            imgs = [x for x in (shrink(u) for u in urls if u) if x]
            if not imgs:
                print(f"IT|NO_IMAGE|{e['id']}|{e['title'][:60]}")
                continue
            content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": x}} for x in imgs]
            content.append({"type": "text", "text": f"EVENT: {e['title']} at {e.get('venue') or '?'} ({e['city']}) on {e['start_date']} (weekday {dt.date.fromisoformat(e['start_date']).strftime('%A')}).\n"
                                                    f"POST DATE: {p.get('timestamp', '')[:10]}\nCAPTION: {(p.get('caption') or '')[:1500]}"})
            m = client.messages.create(model=R.MODEL, max_tokens=500, tools=[TOOL], tool_choice={"type": "tool", "name": "event_time"},
                                       messages=[{"role": "user", "content": content}])
            d = next((b.input for b in m.content if b.type == "tool_use"), {})
            st, en = (d.get("start_time") or "").strip(), (d.get("end_time") or "").strip()
            if st in ("00:00", "24:00", "0:00"):   # 31.12.2026: „o północy” 31.12 to koniec dnia – 00:00 wygląda jak początek i chowa kartę (Ajman, dwa razy)
                st = ""
            # 11.12.2026: „4:00–6:00 مساءً” (arabskie „wieczorem/po południu” = PM) model wpisał jako 04:00–06:00.
            # Gdy cytat ma PM/مساء, a godzina < 12 – dodajemy 12 h; gdy ma صباح/AM – zostaje.
            q = d.get("quote") or ""
            if re.search(r"مساء|\bpm\b|p\.m\.", q, re.I) and not re.search(r"صباح|\bam\b|a\.m\.", q, re.I):
                def _pm(x):
                    return f"{int(x[:2]) + 12:02d}{x[2:]}" if HHMM.match(x) and 1 <= int(x[:2]) < 12 else x
                st, en = _pm(st), _pm(en)
            sset = {}
            if d.get("same_event") and need_time(e) and HHMM.match(st):
                sset["start_time"] = st
                if HHMM.match(en):
                    sset["end_time"] = en
            pq = (d.get("price_quote") or "").strip()
            if d.get("same_event") and need_price(e) and pq:
                pa, ptx = d.get("price_aed"), (d.get("price_text") or "").strip()[:60]
                if d.get("is_free") and re.search(r"free|مجان", pq, re.I):
                    sset["is_free"] = True
                elif isinstance(pa, (int, float)) and 0 < pa < 20000 and re.search(r"aed|dhs?\b|درهم|" + re.escape(str(int(pa))), pq, re.I):
                    sset["price_min_aed"] = pa
                    sset["price_text"] = ptx or f"AED {int(pa) if float(pa).is_integer() else pa}"
            # 13.12.2026: próba (83 posty) – cena z plakatu tylko w 3 kartach, w tym 1 błędna (cena książek zamiast warsztatu).
            # Dlatego cenę bot tylko PROPONUJE (linia IT|PRICE? do nocnej kontroli), a zapisuje wyłącznie godzinę.
            if any(k in sset for k in ("price_min_aed", "price_text", "is_free")) and not os.environ.get("IT_PRICE_APPLY"):
                pr = {k: sset.pop(k) for k in ("price_min_aed", "price_text", "is_free") if k in sset}
                print(f"IT|PRICE?|{e['id']}|{e['title'][:50]}|{json.dumps(pr, ensure_ascii=False)}|„{pq[:80]}”")
            if sset:
                fixes.append({"table": "events", "id": e["id"], "set": sset})
                log.append(f"{t.isoformat()} | {e['id']} | set (Instagram grafika)")
                print(f"IT|SET|{e['id']}|{e['start_date']}|{e['title'][:50]}|{json.dumps(sset, ensure_ascii=False)}|„{q[:60]}” „{pq[:60]}”")
            else:
                log.append(f"{t.isoformat()} | {e['id']} | not stated (Instagram grafika)")
                print(f"IT|NONE|{e['id']}|{e['title'][:50]}")
    print(f"IT|SUMMARY|ustawione {len(fixes)} z {len(log)} sprawdzonych")
    if a.dry_run:
        return 0
    if fixes:
        fn = f"manual/ig-times-{t.isoformat()}.json"
        json.dump({"note": "Godziny i ceny wydarzeń z grafik postów oficjalnych kont Instagram (bot ig_time_image, cytat w logu)", "fix_ids": fixes},
                  open(os.path.join(ROOT, fn), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"IT|FILE|{fn}")
    if log:
        with open(os.path.join(ROOT, "audit/notime_checked.txt"), "a", encoding="utf-8") as f:
            f.write("\n".join(log) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
