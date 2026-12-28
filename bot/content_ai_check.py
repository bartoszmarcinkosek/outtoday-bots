"""Bot AI: czy TREŚĆ karty jest spójna (decyzja właściciela 29.11.2026 – „od teraz najważniejsza jest jakość”).
Czyta zatwierdzone nadchodzące wydarzenia, oferty i miejsca; każdą kartę ocenia raz (ponownie dopiero, gdy zmieni się jej treść –
audit/content_ai_checked.json trzyma skrót treści). Niczego sam nie zmienia: zgłoszenia trafiają do audit/content_issues.txt,
nocna kontrola sprawdza je u źródła i poprawia. Koszt: ok. 0,0002 USD za kartę (Haiku, 10 kart na zapytanie).
Użycie: python3 bot/content_ai_check.py   (ANTHROPIC_API_KEY, SUPABASE_URL, SUPABASE_SECRET_KEY; MAX_ITEMS=3000)"""
import datetime as dt
import hashlib
import json
import os
import re

import requests
import anthropic

import cachefix  # noqa: F401

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
MAX_ITEMS = int(os.environ.get("MAX_ITEMS") or 3000)
# Od 30.11.2026 (zamiast nocnych kontroli 1 i 2 Claude): co noc ponowna ocena RECHECK kart wg ryzyka, także bez zmian treści –
# wydarzenia w najbliższych 7 dniach co 4 dni, inne wydarzenia i oferty co 14 dni, miejsca co 30 dni; najdłużej niesprawdzane najpierw.
RECHECK = int(os.environ.get("RECHECK") or 0)
STATE = os.path.join(ROOT, "audit/content_ai_checked.json")
ISSUES = os.path.join(ROOT, "audit/content_issues.txt")
TODAY = (dt.datetime.utcnow() + dt.timedelta(hours=4)).date().isoformat()

RULES = f"""You are the quality controller of OutToday, an app listing events, deals and places in the United Arab Emirates. Today is {TODAY}.
You get cards as JSON. For each card decide whether a careful human editor would see a PROBLEM just by reading it. Report only real problems:
- fields contradict each other or the text: days_of_week (0 = Sunday … 6 = Saturday) vs the day named in title/details; start/end time vs times in the text; price_text vs prices in the text; is_free true but a price is stated (or the opposite); dates vs dates in the text; end before start;
- city does not match the venue/area (e.g. a Yas Island venue filed under Dubai; Khor Fakkan, Kalba and Dibba Al Hisn belong to Sharjah; Al Ain is its own city);
- wrong category / deal_type (stand-up comedy belongs in "music"; an exhibition is not "sport"; afternoon tea is not "staycation"; a ladies' offer not marked ladies_only);
- kid_friendly true on a bar / nightlife / alcohol item, or clearly a children's item with kid_friendly false;
- not a reason to go out in the UAE: outside the UAE, online-only, shop or mall sale, a product or ticket pack, ordinary menu or everyday price with nothing special, registration/casting;
- title problems: ALL CAPS, past year for a future date, raw website text, meaningless code, the character "|";
- description/details: cut mid-sentence, placeholder text ("to confirm", "book online", "TBA"), promises that sound invented, text about a different item;
- a price that cannot be right for this kind of thing in the UAE (a five-star hotel night for AED 278, a gala dinner for AED 136: probably US dollars written as AED);
- is_free false or "paid" on an open public place without any price (corniche, souk, market, mosque, public beach, dam, viewpoint);
- hours_text that contradicts itself or the description ("Daily" plus other hours for one day, a day listed twice, an opening time in the middle of the night, a tour length instead of hours);
- a note about a post or page instead of a description ("link in bio", "the post says", "listed as"), or a description that never says what people do there;
- the same venue name written twice; a social media handle as a name; broken or garbled English;
- two cards in this list that are clearly the same thing (name the other card's title);
- alcohol offer in Sharjah; a deal with neither price nor time; an expired valid_until.
Do NOT report: missing optional fields, style preferences, things you cannot judge without the source page; a tour, cruise, safari, flight, ride or course whose hours_text gives its length (\"About 3 hours\", \"17-minute flight\") – tours are filed with their duration on purpose; a package shorter than the time window (e.g. "two hours of drinks" offered any time between 16:00 and 20:00 is correct); an end time after midnight with end_date equal to start_date (parties are filed on the day they start); different weekday and weekend hours explained in the text; events have no ladies_only field; "NYE 2027" in a title for 31 December 2026; kid_friendly true on a brunch, dinner or day pass that states a child price or that children eat free; is_free false on a card whose price_text is "Free to join on Meetup; venue or activity costs may apply" (set that way on purpose: joining is free, the venue or activity may cost); a place whose hours_text already says it is temporarily closed.
Reply with JSON only: {{"issues": [{{"id": "<card id>", "field": "<field>", "problem": "<max 20 words>"}}]}} — an empty list when all cards are fine."""


def sb(table, params):
    url, key = os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip()
    out, off = [], 0
    while True:
        r = requests.get(f"{url}/rest/v1/{table}", headers={"apikey": key, "Authorization": f"Bearer {key}"}, timeout=60,
                         params={**params, "limit": "1000", "offset": str(off)})
        r.raise_for_status()
        rows = r.json()
        out += rows
        if len(rows) < 1000:
            return out
        off += 1000


def main():
    ev = sb("events", {"select": "id,title,category,city,venue,start_date,end_date,start_time,end_time,price_text,is_free,kid_friendly,description",
                       "status": "eq.approved", "or": f"(end_date.gte.{TODAY},and(end_date.is.null,start_date.gte.{TODAY}))"})
    dl = sb("deals", {"select": "id,title,deal_type,city,venue,area,days_of_week,start_time,end_time,price_text,valid_until,ladies_only,kid_friendly,details", "status": "eq.approved"})
    pl = sb("places", {"select": "id,name,category,city,area,is_indoor,is_free,price_text,hours_text,kid_friendly,description", "status": "eq.approved"})
    items = [("event", x) for x in ev] + [("deal", x) for x in dl] + [("place", x) for x in pl]
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    todo, due = [], []
    soon = (dt.date.fromisoformat(TODAY) + dt.timedelta(days=7)).isoformat()
    for kind, x in items:
        x = {k: (v[:700] if isinstance(v, str) else v) for k, v in x.items() if v not in (None, "", [])}
        h = hashlib.md5(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
        old_h, _, last = str(state.get(x["id"], "")).partition("@")
        if old_h != h:
            todo.append((kind, x, h))
            continue
        every = 30 if kind == "place" else 4 if kind == "event" and x.get("start_date", "9999") <= soon else 14
        if (dt.date.fromisoformat(TODAY) - dt.date.fromisoformat(last or "2026-11-29")).days >= every:
            due.append((last or "2026-11-29", kind, x, h))
    todo = todo[:MAX_ITEMS] + [(k, x, h) for _, k, x, h in sorted(due, key=lambda t: t[0])[:RECHECK]]
    # 23.12.2026: ten sam lokal obok siebie, żeby model widział powtórzone karty
    todo.sort(key=lambda t: (t[0], t[1].get("city") or "", re.sub(r"\W+", "", (t[1].get("venue") or t[1].get("area") or "").lower())[:12], t[1].get("start_date") or ""))
    print(f"CX|items {len(items)} | to check {len(todo)} | risk re-check due {len(due)} (taken {min(len(due), RECHECK)})")
    if not todo:
        return
    client = anthropic.Anthropic()
    found = []
    for i in range(0, len(todo), 10):
        batch = todo[i:i + 10]
        cards = [{"kind": k, **x} for k, x, _ in batch]
        try:
            r = client.messages.create(model=MODEL, max_tokens=3000, system=RULES,
                                       messages=[{"role": "user", "content": "Cards:\n" + json.dumps(cards, ensure_ascii=False)}])
            txt = "".join(getattr(b, "text", "") or "" for b in r.content if getattr(b, "type", "") == "text")
            if "{" not in txt:
                print(f"CX|ERR|batch {i}|brak JSON"); continue
            issues = json.JSONDecoder().raw_decode(txt[txt.index("{"):])[0].get("issues") or []
        except SystemExit:
            raise
        except Exception as e:
            print(f"CX|ERR|batch {i}|{e}"); continue
        by = {x["id"]: (k, x) for k, x, _ in batch}
        for it in issues:
            if it.get("id") in by:
                k, x = by[it["id"]]
                found.append((k, x, it))
                print(f"CX|ISSUE|{k}|{x['id']}|{(x.get('title') or x.get('name') or '')[:60]}|{it.get('field', '')}|{it.get('problem', '')}")
        for k, x, h in batch:
            state[x["id"]] = f"{h}@{TODAY}"
    json.dump(state, open(STATE, "w", encoding="utf-8"), indent=0, sort_keys=True)
    with open(ISSUES, "a", encoding="utf-8") as f:
        for k, x, it in found:
            f.write(f"{TODAY} | {k} | {x['id']} | {(x.get('title') or x.get('name') or '').replace('|', '/')} | {it.get('field', '')} | {str(it.get('problem', '')).replace('|', '/')} | open\n")
    print(f"CX|SUMMARY|checked {len(todo)}|issues {len(found)}")


main()
