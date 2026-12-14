"""Brakujące wydarzenia z list Platinumlist → apka (Bartosz 30.11.2026: „Robić”).

Czyta audit/coverage_missing.txt (linie `event | miasto | nazwa | url`, zapisuje bot/coverage.py), otwiera stronę wydarzenia
u sprzedawcy biletów (oficjalne źródło biletów), model (Haiku) wypełnia kartę: daty i godziny ze strony (JSON-LD ma
pierwszeństwo), cena „From AED …”, kategoria, opis własnymi słowami. Pomija atrakcje stałe, brunche i oferty restauracji
(to oferty, nie wydarzenia), wydarzenia online i minione. Duplikaty sprawdza w bazie (tytuł + data, także odrzucone).
Wpis jako 'approved'; zaraz po przebiegu bramka jakości (qa-after-bots.yml) cofa do 'pending' wszystko z błędem.
Koszt ok. 0,01 USD za wydarzenie. Uruchomienie: python bot/board_events.py [--limit 100] [--dry-run]"""
from __future__ import annotations
import argparse, datetime as dt, hashlib, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
import anthropic  # noqa: E402
import cachefix  # noqa: E402,F401
from coverage import similar  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
# 30.11 po przeglądzie 1. przebiegu: to nie wydarzenia (atrakcje, bilety łączone, oferty restauracji, karnety, konferencje)
NOT_EVENT = re.compile(r"brunch|menu|buffet|combo|\+ ?free|season card|ladies'? day|park\b|world\b|waterworld|riding|camping|"
                       r"laser tag|bungee|healing|congress|summit|expo\b|cooking class|day pass|experience$|dolphin|prison island|tickets?$", re.I)
CITIES = ["Abu Dhabi", "Al Ain", "Dubai", "Sharjah", "Ajman", "Umm Al Quwain", "Ras Al Khaimah", "Fujairah"]
TOOL = {"name": "event", "description": "Card for an event in an app about going out in the UAE.", "input_schema": {
    "type": "object", "properties": {
        "keep": {"type": "boolean", "description": "True only for a dated live event people attend in person: concert, stand-up, theatre, show, festival, sport event, party/NYE celebration, workshop, exhibition with dates. False for permanent attractions, theme/water parks, daily shows or rides, day tickets, combo tickets, activities bookable any day (horse riding, bungee, laser tag, camping, wellness sessions), restaurant brunches/dinners/menus/ladies' days (those are deals), conferences and trade congresses, season cards, spa, tours, online events, gift cards, or if dates are unclear."},
        "why_not": {"type": ["string", "null"]},
        "title": {"type": "string", "description": "Clean event title in English, Title Case, without 'in Dubai'/'Tickets', without ALL CAPS."},
        "category": {"type": "string", "enum": ["music", "culture", "festivals", "sport", "family", "classes", "community", "food", "nature"], "description": "music = concerts, shows, stand-up, musicals, parties; culture = theatre, exhibitions, talks, art; family = kids' shows."},
        "start_date": {"type": "string", "description": "YYYY-MM-DD of the first date shown on the page."},
        "end_date": {"type": ["string", "null"], "description": "YYYY-MM-DD of the last date if it runs several days, else null."},
        "start_time": {"type": ["string", "null"], "description": "HH:MM (24h) start or doors time if stated, else null."},
        "end_time": {"type": ["string", "null"]},
        "venue": {"type": "string", "description": "Venue name as on the page."},
        "city": {"type": "string", "enum": CITIES},
        "price_min_aed": {"type": ["number", "null"], "description": "Lowest ticket price in AED if stated."},
        "description": {"type": "string", "description": "1–2 sentences, max 260 characters, plain English, your OWN words: who performs or what happens. No prices, no dates, no hype, never mention tickets, the page or the website. Aim for two sentences (90–260 characters) when the page gives enough facts: what happens, who performs or what is included, what is specific about it (line-up, programme, format). If the page gives too few facts, write one sentence – never pad with generic phrases."},
        "kid_friendly": {"type": "boolean"}},
    "required": ["keep", "title", "category", "start_date", "venue", "city", "description", "kid_friendly"]}}


SELLER = {"dubaiopera.com": "Dubai Opera", "platinumlist": "Platinumlist", "q-tickets": "Q-Tickets", "district.ae": "District", "ticketmaster": "Ticketmaster", "feverup": "Fever", "eventbrite": "Eventbrite"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--file", default="audit/coverage_missing.txt", help="lista braków (10.12.2026: np. audit/opera_missing.txt – tylko Dubai Opera)")
    a = ap.parse_args()
    todo = []
    for l in open(os.path.join(ROOT, a.file), encoding="utf-8"):
        p = [x.strip() for x in l.split("|")]
        if len(p) >= 4 and p[0] == "event" and p[3].startswith("http"):
            todo.append({"city": p[1], "name": p[2], "url": p[3]})
    todo = todo[: a.limit]
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip(), max_retries=6)
    today = R.today_uae()
    since = (today - dt.timedelta(days=1)).isoformat()
    evs = db.get("events", {"select": "id,title,city,status,start_date,official_url,url",
                            "or": f"(end_date.gte.{since},and(end_date.is.null,start_date.gte.{since}))", "limit": "20000"})
    known = {(e.get(k) or "").split("?")[0].rstrip("/").lower() for e in evs for k in ("official_url", "url")}
    usage = {"in": 0, "out": 0}
    added = skipped = 0
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    with R.Browser() as br:
        for t in todo:
            if NOT_EVENT.search(t["name"]):
                print(f"BE|NO|{t['name']}|atrakcja/oferta (reguła nazwy)"); skipped += 1; continue
            if t["url"].rstrip("/").lower() in known:
                print(f"BE|SKIP|{t['name']}|już jest (ten sam link)"); skipped += 1; continue
            ok, why = R.robots_allows(t["url"])
            if not ok:
                print(f"BE|SKIP|{t['name']}|{why}"); skipped += 1; continue
            try:
                pg = br.fetch(t["url"])
            except Exception as e:  # noqa: BLE001
                print(f"BE|SKIP|{t['name']}|{type(e).__name__}"); skipped += 1; continue
            text = (pg.get("text") or "")[:9000]
            if pg["status"] >= 400 or len(text) < 200:
                print(f"BE|SKIP|{t['name']}|strona {pg['status']}"); skipped += 1; continue
            ld = "; ".join(f"{x['name']}: {x['start']}–{x['end']}" for x in (pg.get("structured") or [])[:5])
            r = client.messages.create(model=R.MODEL, max_tokens=700, tools=[TOOL], tool_choice={"type": "tool", "name": "event"},
                                       messages=[{"role": "user", "content": f"Ticket page of: {t['name']} (listed in {t['city']}, UAE). Today is {today}.\n"
                                                  f"STRUCTURED DATA (most reliable for dates): {ld or 'none'}\n\nPAGE TEXT:\n{text}"}])
            usage["in"] += r.usage.input_tokens
            usage["out"] += r.usage.output_tokens
            d = next((b.input for b in r.content if b.type == "tool_use"), {})
            if not d.get("keep"):
                print(f"BE|NO|{t['name']}|{d.get('why_not') or '-'}"); skipped += 1; continue
            sd = R.parse_date(d.get("start_date"))
            ed = R.parse_date(d.get("end_date")) if d.get("end_date") else None
            if not sd or (ed or sd) < today or (sd - today).days > 400:
                print(f"BE|NO|{t['name']}|data {d.get('start_date')}"); skipped += 1; continue
            title = (d.get("title") or t["name"]).strip()
            city = d.get("city") if d.get("city") in CITIES else t["city"]
            dup = [e for e in evs if e.get("city") == city and similar(title, e["title"]) and abs((R.parse_date(e["start_date"]) - sd).days) <= 1]
            if dup:
                print(f"BE|DUP|{title}|jest: {dup[0]['title']} ({dup[0]['status']})"); skipped += 1; continue
            desc = (d.get("description") or "").strip()
            if len(desc) < 40 or re.search(r"\b(page|website|tickets?|listing)\b", desc, re.I) or R.copied_text(desc, R.norm(text)):
                print(f"BE|NO|{title}|słaby lub skopiowany opis"); skipped += 1; continue
            price = d.get("price_min_aed")
            gaps = [g for g, v in (("start_time", d.get("start_time")), ("price", price)) if not v]
            row = {"title": title, "description": desc[:300], "category": d["category"], "start_date": sd.isoformat(),
                   "end_date": ed.isoformat() if ed and ed > sd else None, "start_time": R.parse_time(d.get("start_time")),
                   "end_time": R.parse_time(d.get("end_time")), "venue": (d.get("venue") or "").strip()[:150], "city": city,
                   "price_text": f"From AED {price:g}" if price else None, "price_min_aed": price, "is_free": False,
                   "kid_friendly": bool(d.get("kid_friendly")), "url": t["url"], "official_url": t["url"],
                   "source_name": SELLER.get(next((k for k in SELLER if k in t["url"]), ""), "Platinumlist") + " (coverage bot)", "source_url": t["url"], "status": "approved",
                   "verified_at": now_iso, "bot_key": "plcov:" + hashlib.sha1(t["url"].encode()).hexdigest()[:16],
                   "evidence": {"page": t["url"], "structured": ld[:300] or None}, "gaps": gaps, "last_seen_at": now_iso}
            row = {k: v for k, v in row.items() if v is not None}
            if not a.dry_run:
                try:
                    db.insert("events", row)
                except Exception as e:  # noqa: BLE001
                    print(f"BE|ERR|{title}|{str(e)[:120]}"); skipped += 1; continue
                evs.append({"title": title, "city": city, "status": "approved", "start_date": sd.isoformat()})
            added += 1
            print(f"BE|ADD|{title}|{city}|{sd}|{row.get('start_time') or '-'}|{row.get('price_text') or '-'}|{d['category']}")
            time.sleep(1)
    cost = usage["in"] / 1e6 * 1 + usage["out"] / 1e6 * 5
    print(f"BE|SUMMARY|dodane {added}|pominięte {skipped}|koszt ok. ${cost:.2f}" + (" [próba]" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
