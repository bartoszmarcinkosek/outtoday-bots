"""Brakujące miejsca z list urzędów turystyki → apka (Bartosz 30.11.2026: „bot tego nie zrobi?” – tak, robi to ten bot).

Czyta audit/coverage_missing.txt (linie `place | miasto | nazwa | url`, zapisuje je bot/coverage.py), otwiera stronę urzędu
(oficjalne źródło), model (Haiku) ocenia, czy to prawdziwe miejsce warte wyjścia, i wypełnia kartę własnymi słowami.
Przed dodaniem sprawdza duplikaty w bazie (także odrzucone). Wpis idzie jako 'approved', a zaraz po przebiegu
qa-after-bots.yml (bramka jakości) cofa do 'pending' wszystko z błędem.
Koszt: ok. 0,005–0,01 USD za miejsce. Uruchomienie: python bot/board_places.py [--limit 80] [--dry-run]"""
from __future__ import annotations
import argparse, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
import anthropic  # noqa: E402
import cachefix  # noqa: E402,F401  (koszt i limit miesięczny)
from coverage import similar  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
CATS = ["museums", "attractions", "parks", "beaches", "markets", "daytrips", "active"]
TOOL = {"name": "place", "description": "Card for a place in an app about going out in the UAE.", "input_schema": {
    "type": "object", "properties": {
        "keep": {"type": "boolean", "description": "True only if the page describes ONE real place a resident or tourist can visit as an outing: museum, fort, heritage site, beach, park, nature reserve, wadi, hiking trail, market/souk, attraction, adventure or activity centre. False for hotels, restaurants, cafes, spas, shopping malls, cinemas, offices, services, generic lists or groups of several sites (e.g. 'UNESCO sites', a 'cultural district'), plain promenades, walkways, canals or corniche paths, tours sold by agencies, events, or if the page is unclear. False if the page says it is closed."},
        "why_not": {"type": ["string", "null"], "description": "If keep=false: a few words why."},
        "name": {"type": "string", "description": "Official name of the place in English, as on the page, Title Case, no emirate suffix unless part of the name, no page codes like '- 1'."},
        "category": {"type": "string", "enum": CATS, "description": "museums (museums, forts, heritage houses, galleries), attractions (landmarks, mosques open to visitors, theme attractions), parks (parks, gardens, islands with walkways, nature reserves inside cities), beaches, markets (souks, markets), daytrips (deserts, mountains, wadis, oases, fossil rocks, remote heritage sites), active (adventure parks, hiking trails, climbing, water sports, horse riding)."},
        "area": {"type": ["string", "null"], "description": "Town or district from the page, e.g. Khor Fakkan, Mleiha, Al Heera."},
        "description": {"type": "string", "description": "1–2 sentences, max 260 characters, plain English, your OWN words (never copy sentences): what it is and what you can do or see there. No prices, no opening hours, no hype, never mention the page or website. Aim for two sentences (90–260 characters) when the page gives enough facts; if it gives too few, write one sentence – never pad with generic phrases."},
        "hours_text": {"type": ["string", "null"], "description": "Opening hours only if the page states them clearly, short (e.g. 'Daily 8 AM – 8 PM'), else null."},
        "price_text": {"type": ["string", "null"], "description": "Entry price only if stated (e.g. 'Free', 'Adults AED 20'), else null."},
        "is_free": {"type": ["boolean", "null"], "description": "True only if the page says entry is free."},
        "kid_friendly": {"type": "boolean"},
        "is_indoor": {"type": "boolean"},
        "city": {"type": ["string", "null"], "enum": ["Abu Dhabi", "Al Ain", "Dubai", "Sharjah", "Ajman", "Umm Al Quwain", "Ras Al Khaimah", "Fujairah", None], "description": "City/emirate where the place is, from the page (Al Ain and Al Dhafra region: Al Ain only for Al Ain city; Al Dhafra/Liwa = Abu Dhabi). Khor Fakkan, Kalba, Dibba Al Hisn = Sharjah."}},
    "required": ["keep", "name", "category", "description", "kid_friendly", "is_indoor"]}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=80)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = os.path.join(ROOT, "audit", "coverage_missing.txt")
    todo = []
    for l in open(src, encoding="utf-8"):
        p = [x.strip() for x in l.split("|")]
        if len(p) >= 4 and p[0] == "place" and p[3].startswith("http"):
            todo.append({"city": p[1], "name": p[2], "url": p[3]})
    todo = todo[: a.limit]
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip(), max_retries=6)
    places = db.get("places", {"select": "id,name,city,status,official_url", "limit": "9000"})
    known_urls = {(p.get("official_url") or "").rstrip("/").lower() for p in places}
    usage = {"in": 0, "out": 0}
    added = skipped = 0
    out = []
    with R.Browser() as br:
        for t in todo:
            if t["url"].rstrip("/").lower() in known_urls:
                print(f"BP|SKIP|{t['name']}|już jest (ten sam link)"); skipped += 1; continue
            ok, why = R.robots_allows(t["url"])
            if not ok:
                print(f"BP|SKIP|{t['name']}|{why}"); skipped += 1; continue
            try:
                pg = br.fetch(t["url"])
            except Exception as e:  # noqa: BLE001
                print(f"BP|SKIP|{t['name']}|{type(e).__name__}"); skipped += 1; continue
            text = (pg.get("text") or "")[:9000]
            if pg["status"] >= 400 or len(text) < 200:
                print(f"BP|SKIP|{t['name']}|strona {pg['status']}"); skipped += 1; continue
            r = client.messages.create(model=R.MODEL, max_tokens=600, tools=[TOOL], tool_choice={"type": "tool", "name": "place"},
                                       messages=[{"role": "user", "content": f"Official tourism board page about: {t['name']} ({t['city']}, UAE).\n\nPAGE TEXT:\n{text}"}])
            usage["in"] += r.usage.input_tokens
            usage["out"] += r.usage.output_tokens
            d = next((b.input for b in r.content if b.type == "tool_use"), {})
            if not d.get("keep"):
                print(f"BP|NO|{t['name']}|{d.get('why_not') or '-'}"); skipped += 1; continue
            name = (d.get("name") or t["name"]).strip()
            if t["city"] in ("Abu Dhabi", "Al Ain") and d.get("city") in ("Abu Dhabi", "Al Ain"):
                t["city"] = d["city"]  # lista Visit Abu Dhabi obejmuje też Al Ain
            dup = [p for p in places if (p.get("city") == t["city"] or t["city"] in ("Abu Dhabi", "Al Ain")) and similar(name, p["name"])]
            if dup:
                print(f"BP|DUP|{name}|jest: {dup[0]['name']} ({dup[0]['status']})"); skipped += 1; continue
            desc = (d.get("description") or "").strip()
            if len(desc) < 40 or re.search(r"\b(page|website|listing)\b", desc, re.I) or R.copied_text(desc, R.norm(text)):
                print(f"BP|NO|{name}|słaby lub skopiowany opis"); skipped += 1; continue
            row = {"name": name, "category": d["category"], "area": d.get("area") or None, "city": t["city"], "description": desc[:300],
                   "hours_text": d.get("hours_text") or None, "price_text": d.get("price_text") or None,
                   "is_free": d.get("is_free") if d.get("is_free") is not None else None,
                   "kid_friendly": bool(d.get("kid_friendly")), "is_indoor": bool(d.get("is_indoor")),
                   "official_url": t["url"], "status": "approved", "source_name": "Tourism board list (bot)"}
            row = {k: v for k, v in row.items() if v is not None}
            out.append(row)
            if not a.dry_run:
                db.insert("places", row)
                places.append({"name": name, "city": t["city"], "status": "approved", "official_url": t["url"]})
            added += 1
            print(f"BP|ADD|{name}|{t['city']}|{d['category']}|{desc[:120]}")
            time.sleep(1)
    cost = usage["in"] / 1e6 * 1 + usage["out"] / 1e6 * 5
    print(f"BP|SUMMARY|dodane {added}|pominięte {skipped}|koszt ok. ${cost:.2f}" + (" [próba]" if a.dry_run else ""))
    if out:
        json.dump({"note": "board_places.py – dodane z list urzędów turystyki", "places": out},
                  open("/tmp/board_places.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
