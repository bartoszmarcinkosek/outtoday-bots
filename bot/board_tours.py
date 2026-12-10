"""Płatne wycieczki → karty Day Trips (Bartosz 9.12.2026: „jako day trips”, „tak zrobić”).

Listy (tylko odczyt, robots.txt szanowane, blokad nie obchodzimy): Platinumlist – dział atrakcji i jego podstrony z wycieczkami
(safari, rejsy, zwiedzanie), Arabian Adventures (organizator wycieczek), Ticket Fairy (wycieczki w ZEA), Tiqets (Dubaj).
Klook i GetYourGuide blokują roboty – pomijamy. Dla każdej nowej wycieczki bot otwiera jej stronę, model (Haiku) ocenia,
czy to prawdziwa wycieczka z przewodnikiem/organizatorem w ZEA (safari, rejs, wycieczka po mieście lub do innego emiratu,
góry, wadi, kajaki z przewodnikiem…), i wypełnia kartę własnymi słowami: kategoria daytrips, cena, czas trwania w hours_text.
Bilety wstępu do jednego miejsca (muzeum, park rozrywki, zoo) i jednorazowe wydarzenia odrzuca – to nie Day Trips.
Duplikaty: ten sam link albo podobna nazwa w tym samym mieście (także odrzucone wcześniej) – pomija.
Wpis idzie jako 'pending' (Bartosz 10.12.2026: wycieczka trafia do apki dopiero po doborze i obejrzeniu zdjęcia – robi to zadanie czwartkowe 07:13 i zatwierdza przez approve_place_ids); zaraz po przebiegu qa-after-bots.yml (bramka jakości) cofa do 'pending' wszystko z błędem,
a photo-ai-check.yml dobiera zdjęcie. Koszt ok. 0,0005 USD za stronę (pełny cennik liczy cachefix).
Uruchomienie: python bot/board_tours.py [--limit 60] [--dry-run]"""
from __future__ import annotations
import argparse, json, os, re, sys, time
from urllib.parse import urlparse
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
from coverage import collect, similar  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
TOURW = re.compile(r"tour|safari|cruise|dhow|yacht|boat|desert|dune|trip|excursion|kayak|hike|hiking|wadi|mountain|balloon|"
                   r"seaplane|snorkel|island|sightseeing|camel|mangrove|sunset|city", re.I)
PL_EV = r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"
PL_SUB = r"platinumlist\.net/(?:[a-z]{2,3}/)?attraction/[a-z0-9-]+/?$"
PL_CITIES = [("Dubai", "dubai"), ("Abu Dhabi", "abu-dhabi"), ("Sharjah", "sharjah"), ("Ras Al Khaimah", "rak"), ("Al Ain", "al-ain")]
AA = "https://www.arabian-adventures.com/"
AA_PROD = r"arabian-adventures\.com/ae/english/.+\.html$"
AA_CAT = r"arabian-adventures\.com/ae/english/[a-z0-9-]+/?$"
LISTS = [("", "https://www.ticketfairy.com/?c=ae", r"ticketfairy\.com/event/[a-z0-9-]+"),
         ("Dubai", "https://www.tiqets.com/en/dubai-attractions-c60005/", r"tiqets\.com/.*-p\d+")]
CITIES = ["Abu Dhabi", "Al Ain", "Dubai", "Sharjah", "Ajman", "Umm Al Quwain", "Ras Al Khaimah", "Fujairah"]
TOOL = {"name": "tour", "description": "Card for a paid tour in an app about going out in the UAE (Day Trips section).", "input_schema": {
    "type": "object", "properties": {
        "keep": {"type": "boolean", "description": "True only if the page sells ONE bookable tour or guided trip that takes place in the UAE and runs regularly "
                 "(daily or on set days): desert safari, dune bashing, dhow or boat cruise, yacht or speedboat tour, city sightseeing tour, "
                 "trip to another emirate, mountain/wadi/4x4 trip, guided kayak or mangrove tour, hot-air balloon, seaplane flight, camel trek. "
                 "False for: a plain entry ticket to one place (museum, theme park, water park, zoo, aquarium, observation deck, show), combo deals that bundle a tour with an entry ticket to a zoo, show or park, New Year's Eve, Christmas or other one-date holiday specials, a one-off event "
                 "with a single date, transfers or airport pickups only, packages with hotel stays, tours outside the UAE (e.g. Oman, Doha), "
                 "pages listing many different products, or if the page says sold out / no longer available / unclear."},
        "why_not": {"type": ["string", "null"], "description": "If keep=false: a few words why."},
        "name": {"type": "string", "description": "Short clear name of the tour in English, Title Case, as on the page but without seller codes, "
                 "language tags like '(English)', group sizes like '(1-6 pax)' or the word 'Tickets'. Max 70 characters."},
        "operator": {"type": ["string", "null"], "description": "Tour company running it, if the page names it (e.g. 'Arabian Adventures'), else null."},
        "city": {"type": ["string", "null"], "enum": CITIES + [None], "description": "Emirate/city where the tour STARTS or mainly takes place "
                 "(Dubai desert safaris = Dubai; Hatta = Dubai; Liwa = Abu Dhabi; Jebel Jais, Al Ghail = Ras Al Khaimah; Khor Fakkan, Kalba = Sharjah)."},
        "area": {"type": ["string", "null"], "description": "Where it happens, short, e.g. 'Lahbab desert', 'Dubai Marina', 'Hatta', 'Jebel Jais'."},
        "description": {"type": "string", "description": "1–2 sentences, 90–260 characters, plain English, your OWN words (never copy sentences): what you do "
                        "and see on the tour and what is included (e.g. dinner, pick-up, sandboarding). No prices, no dates, no hype, never mention the page or website."},
        "duration": {"type": ["string", "null"], "description": "Duration or usual time if stated, short, e.g. '6 hours, afternoon to evening' or 'Daily 3 PM – 9 PM'. Else null."},
        "price_text": {"type": ["string", "null"], "description": "Lowest adult price if stated, e.g. 'From AED 199'. Else null."},
        "kid_friendly": {"type": "boolean"}},
    "required": ["keep", "name", "description", "kid_friendly"]}}


# 10.12.2026 (nocna praca): ta sama wycieczka u dwóch sprzedawców (np. „The Fort – Lisaili” i „A Morning at The Fort – Lisaili”,
# podobne rejsy po Marinie) – sprawdzenie bez AI: rdzeń nazwy bez słów ogólnych + obszar + operator.
GENERIC = {"tour", "tours", "trip", "dubai", "abu", "dhabi", "sharjah", "ras", "al", "khaimah", "ain", "uae", "with", "and", "the", "from",
           "in", "of", "a", "an", "by", "at", "to", "for", "experience", "private", "luxury", "premium", "shared", "transfers", "transfer",
           "optional", "hour", "hours", "mins", "min", "minute", "minutes", "day", "full", "half", "tickets", "ticket", "adventure",
           "exclusive", "standard", "vip", "or", "up", "passengers", "pax", "people", "person", "group",
           # rodzaj wycieczki – wspólny dla wielu różnych ofert, nie odróżnia jednej od drugiej
           "safari", "desert", "dune", "dunes", "red", "bashing", "camel", "ride", "riding", "bbq", "dinner", "lunch", "breakfast", "buffet",
           "cruise", "boat", "yacht", "speed", "speedboat", "sightseeing", "city", "bus", "hop", "on", "off", "marina", "sandboard",
           "sand", "boarding", "shows", "show", "drinks", "unlimited", "live", "music"}
TIMES = {"morning", "evening", "sunset", "sunrise", "overnight", "night", "afternoon"}


def core(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in GENERIC and not w.isdigit() and len(w) > 1}


# 10.12.2026 (Bartosz: „popraw” – kontrola duplikatów była za ostra): różne oferty tego samego rodzaju NIE są duplikatem,
# gdy nazwy różnią się miejscem (Marina vs Creek), czasem trwania (1 h vs 3 h, także słownie), wielkością (35 ft vs 50 ft),
# porą dnia (rano vs wieczór) albo jedna jest prywatna, a druga wspólna.
PLACEW = {"marina", "creek", "palm", "jbr", "atlantis", "burj", "arab", "khalifa", "yas", "saadiyat", "corniche", "hatta", "lisaili",
          "lahbab", "fossil", "liwa", "jais", "ghail", "harbour", "harbor", "bluewaters", "canal", "deira", "bastakiya", "kayak", "mangrove",
          "louvre", "ferrari", "warner", "seaworld", "mosque", "frame", "miracle", "global", "musandam", "khor", "fakkan", "kalba", "dibba", "fujairah", "ajman"}
NUMW = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
        "twelve": "12", "half": "0.5"}


def _feat(name: str) -> dict:
    t = (name or "").lower().replace("-", " ")
    words = re.findall(r"[a-z]+", t)
    nums = set(re.findall(r"\d+(?:\.\d+)?", t)) | {NUMW[w] for w in words if w in NUMW and w != "half"}
    return {"place": PLACEW & set(words), "nums": nums, "times": TIMES & set(words), "private": "private" in words}


def distinct(a: str, b: str) -> bool:
    """True, gdy dwie nazwy wycieczek to na pewno różne oferty (patrz komentarz wyżej)."""
    fa, fb = _feat(a), _feat(b)
    if fa["place"] != fb["place"]:  # inne miejsce albo dodatkowy punkt programu (np. „with Louvre”, „with Ferrari World”)
        return True
    if fa["nums"] and fb["nums"] and not fa["nums"] & fb["nums"]:
        return True
    if fa["times"] and fb["times"] and not fa["times"] & fb["times"]:
        return True
    return fa["private"] != fb["private"]


def tour_dup(name: str, area: str, op: str, places: list[dict]) -> list[dict]:
    """Inna karta Day Trips, która jest tą samą wycieczką u innego sprzedawcy: ten sam rdzeń nazwy (słowa poza ogólnymi,
    ≥ 2/3 wspólnych, min. 2), a do tego ten sam operator albo ten sam obszar. Nie duplikat: inna pora dnia (rano / wieczorem)
    albo inny czas trwania (12 vs 40 min). Różne wycieczki tego samego operatora (inny rdzeń) przechodzą."""
    cn, ca, o = core(name), core(area), (op or "").lower().strip()
    tn, dn = TIMES & set(re.findall(r"[a-z]+", name.lower())), set(re.findall(r"\d+", name))
    if len(cn - TIMES) < 2:
        return []
    out = []
    for p in places:
        if p.get("category") != "daytrips":
            continue
        pn = p.get("name") or ""
        cp = core(pn)
        a, b = cn - TIMES, cp - TIMES
        if len(b) < 2:
            continue
        tp, dp = TIMES & set(re.findall(r"[a-z]+", pn.lower())), set(re.findall(r"\d+", pn))
        if (tn and tp and not tn & tp) or (dn and dp and not dn & dp):
            continue
        common = len(a & b) / min(len(a), len(b))
        same_op = bool(o) and o in (p.get("source_name") or "").lower()
        same_area = bool(ca) and len(ca & core(p.get("area") or "")) >= max(1, len(ca) // 2)
        if common >= 0.67 and (same_op or same_area):
            out.append(p)
    return out


def gather(br) -> list[dict]:
    """Kandydaci: [{'url','name','hint_city','seller'}] z list sprzedawców i organizatora."""
    cand: dict[str, dict] = {}

    def add(url, name, city, seller):
        if url not in cand and TOURW.search(url + " " + (name or "")):
            cand[url] = {"url": url, "name": name, "hint_city": city, "seller": seller}

    for city, sub in PL_CITIES:
        main = f"https://{sub}.platinumlist.net/attraction"
        pages = [main]
        subs = collect(br, main, PL_SUB)
        pages += [u for u, t in subs.items() if TOURW.search(u + " " + t)][:6]
        print(f"BT|LIST|Platinumlist {city}|{len(pages) - 1} podstron z wycieczkami")
        for p in pages:
            for u, t in collect(br, p, PL_EV).items():
                add(u, t, city, "Platinumlist")
            time.sleep(6)
    cats = [u for u, t in collect(br, AA, AA_CAT).items() if TOURW.search(u + " " + t)][:8]
    for p in [AA] + cats:
        for u, t in collect(br, p, AA_PROD).items():
            add(u, t, "", "Arabian Adventures")
        time.sleep(4)
    for city, url, pat in LISTS:
        got = collect(br, url, pat)
        for u, t in got.items():
            add(u, t, city, urlparse(url).netloc.replace("www.", ""))
        time.sleep(6)
    print(f"BT|LIST|kandydatów razem {len(cand)}")
    return list(cand.values())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--offset", type=int, default=0, help="pomiń pierwszych N kandydatów z listy (już sprawdzone)")
    a = ap.parse_args()
    seen_f = os.path.join(ROOT, "audit", "tours_seen.txt")  # sprawdzone i odrzucone – nie otwieramy drugi raz (koszt)
    seen = {l.split(" | ")[1].strip() for l in open(seen_f, encoding="utf-8") if " | " in l} if os.path.exists(seen_f) else set()
    new_seen = []
    import anthropic  # noqa: E402
    import cachefix  # noqa: E402,F401  (koszt i limit miesięczny)
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip(), max_retries=6)
    places = db.get("places", {"select": "id,name,city,status,official_url,area,source_name,category", "limit": "9000"})
    known_urls = {(p.get("official_url") or "").split("?")[0].rstrip("/").lower() for p in places}
    usage = {"in": 0, "out": 0}
    added = skipped = opened = 0
    out = []
    with R.Browser() as br:
        todo = [c for c in gather(br)[a.offset:] if c["url"].rstrip("/").lower() not in known_urls and c["url"] not in seen]
        print(f"BT|LIST|nowych (bez tego samego linku w bazie) {len(todo)}")
        for t in todo:
            if opened >= a.limit:
                break
            ok, why = R.robots_allows(t["url"])
            if not ok:
                print(f"BT|SKIP|{t['name']}|{why}"); skipped += 1; continue
            try:
                pg = br.fetch(t["url"])
            except Exception as e:  # noqa: BLE001
                print(f"BT|SKIP|{t['name']}|{type(e).__name__}"); skipped += 1; continue
            text = (pg.get("text") or "")[:9000]
            if pg["status"] >= 400 or len(text) < 200:
                print(f"BT|SKIP|{t['name']}|strona {pg['status']}"); skipped += 1; continue
            opened += 1
            r = client.messages.create(model=R.MODEL, max_tokens=700, tools=[TOOL], tool_choice={"type": "tool", "name": "tour"},
                                       messages=[{"role": "user", "content": f"Ticket seller / tour operator page ({t['seller']}) for: {t['name']}."
                                                  f"{' Listed under ' + t['hint_city'] + '.' if t['hint_city'] else ''}\n\nPAGE TEXT:\n{text}"}])
            usage["in"] += r.usage.input_tokens
            usage["out"] += r.usage.output_tokens
            d = next((b.input for b in r.content if b.type == "tool_use"), {})
            if not d.get("keep"):
                new_seen.append(t["url"]); print(f"BT|NO|{t['name']}|{d.get('why_not') or '-'}"); skipped += 1; continue
            city = d.get("city") or t["hint_city"]
            if city not in CITIES:
                new_seen.append(t["url"]); print(f"BT|NO|{t['name']}|brak miasta w ZEA"); skipped += 1; continue
            name = re.sub(r"\s+", " ", (d.get("name") or t["name"])).strip()
            if len(name) > 75:  # obcięcie na granicy słowa, bez urwanych końcówek
                name = re.sub(r"[\s,&+–-]+\S*$", "", name[:76]).strip(" ,&+–-")
                name = re.sub(r"\s+(at|with|and|in|the|of|for|from|to|by)$", "", name, flags=re.I)
            op = (d.get("operator") or "").strip()
            # 10.12: porównujemy tylko z wycieczkami (nie z miejscami typu „Jebel Jais” czy „La Perle”) i bez kart zdjętych
            tours_live = [p for p in places if p.get("status") != "rejected" and str(p.get("source_name") or "").startswith("Tour seller list")]
            dup = [p for p in tours_live if p.get("city") == city and similar(name, p["name"])] or tour_dup(name, d.get("area") or "", op, tours_live)
            dup = [p for p in dup if not distinct(name, p.get("name") or "")]
            if dup:
                new_seen.append(t["url"]); print(f"BT|DUP|{name}|jest: {dup[0]['name']} ({dup[0]['status']})"); skipped += 1; continue
            desc = (d.get("description") or "").strip()
            if len(desc) < 60 or re.search(r"\b(page|website|listing)\b", desc, re.I) or R.copied_text(desc, R.norm(text)):
                new_seen.append(t["url"]); print(f"BT|NO|{name}|słaby lub skopiowany opis"); skipped += 1; continue
            row = {"name": name, "category": "daytrips", "area": d.get("area") or None, "city": city, "description": desc[:300],
                   "hours_text": d.get("duration") or None, "price_text": d.get("price_text") or None, "is_free": False,
                   "kid_friendly": bool(d.get("kid_friendly")), "is_indoor": False, "official_url": t["url"], "status": "pending",
                   "source_name": f"Tour seller list (bot): {t['seller']}" + (f" – {op}" if op and op != t["seller"] else "")}
            row = {k: v for k, v in row.items() if v is not None}
            out.append(row)
            if not a.dry_run:
                db.insert("places", row)
            places.append({"name": name, "city": city, "status": "pending", "source_name": row.get("source_name"), "official_url": t["url"], "area": row.get("area"),
                           "source_name": row["source_name"], "category": "daytrips"})
            added += 1
            print(f"BT|ADD|{name}|{city}|{d.get('price_text') or '-'}|{desc[:120]}")
            time.sleep(1)
    if new_seen and not a.dry_run:
        with open(seen_f, "a", encoding="utf-8") as f:
            for u in new_seen:
                f.write(f"{time.strftime('%Y-%m-%d')} | {u}\n")
    cost = usage["in"] / 1e6 * 0.10 + usage["out"] / 1e6 * 0.50  # cennik Haiku 5.5 (jak cachefix)
    print(f"BT|SUMMARY|otwarte {opened}|dodane {added}|pominięte {skipped}|koszt ok. ${cost:.2f}" + (" [próba]" if a.dry_run else ""))
    if out:
        json.dump({"note": "board_tours.py – wycieczki jako Day Trips", "places": out},
                  open("/tmp/board_tours.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
