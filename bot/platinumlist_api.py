"""Platinumlist Affiliate API v7 → wydarzenia w ZEA. Bez AI, koszt 0.

Klucz: GitHub Secret PLATINUMLIST_API_KEY (od Alexa Nesveta, 21.12.2026; ref Julki w programie partnerskim).
Co robi:
1. Nowe wydarzenia jednodniowe i kilkudniowe (do 31 dni, przed startem), które jeszcze nie są w apce → status "pending"
   (przechodzą nocną kontrolę jakości jak każda nowa karta).
2. Karty, które już mamy z linkiem do Platinumlist, a brakuje im godziny albo ceny → uzupełnia z API.
Pomija: atrakcje i oferty ciągłe (brunche, kolacje trwające miesiącami) – to nie są pojedyncze wydarzenia;
miasta spoza ZEA (API zwraca cały świat).
Linki zostają zwykłe (bez ref) – linki partnerskie włączamy dopiero po zatwierdzeniu tradera przez Apple i zmianie licencji.

Uruchomienie: python bot/platinumlist_api.py [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from run import DB, titles_match  # noqa: E402

SOURCE = "Platinumlist"
API = "https://api.platinumlist.net/v/7/events"
UAE = {"dubai": "Dubai", "abu-dhabi": "Abu Dhabi", "al-ain": "Al Ain", "sharjah": "Sharjah", "ajman": "Ajman",
       "ras-al-khaimah": "Ras Al Khaimah", "fujairah": "Fujairah", "umm-al-quwain": "Umm Al Quwain"}
TZ = dt.timezone(dt.timedelta(hours=4))
MAX_SPAN = 2 * 86400          # jedno wydarzenie: koniec najpóźniej 2 dni po początku
HORIZON_DAYS = 270            # 22.12.2026: było 120 – wypadały duże musicale (Cats, Charlie w Etihad Arena)
MAX_RUN = 31 * 86400          # 22.12.2026: wydarzenie kilkudniowe (musical, festiwal, targi) też jest wydarzeniem, nie ofertą
OFFER_TYPES = re.compile(r"dining|brunch|membership|season card|pool|spa|combo|ladies night", re.I)
# kolejność ma znaczenie: pierwsze trafienie wygrywa
CAT_RULES = [
    (r"kids|family", "family"), (r"comedy", "culture"), (r"theat|musical|opera|ballet|dance show|dinner show", "culture"),
    (r"concert|classical|music|live|desi|arabic|house|techno|underground|rock|jazz", "music"),
    (r"part(y|ies)|club|nightlife|new years? eve part", "nightlife"), (r"sport|football|tennis|fight|boxing|mma|race|golf|cricket", "sport"),
    (r"festival|christmas|fireworks|new year", "festivals"), (r"dining|brunch|dinner|food|gala", "food"),
    (r"workshop|class|course", "classes"), (r"exhibition|art|museum|cultur", "culture"),
]


def slug(url: str) -> str | None:
    m = re.search(r"event-tickets/(?:\d+/)?([a-z0-9-]+)", (url or "").lower())
    return m.group(1) if m else None


CACHE = Path("/tmp/platinumlist_all.json")  # pełna lista pobiera się ok. 5 minut – drugi krok tego samego przebiegu bierze ją z pliku


def fetch_all(key: str) -> list[dict]:
    if CACHE.exists() and time.time() - CACHE.stat().st_mtime < 7200:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    out: list[dict] = []
    complete = False
    page = 1
    while page <= 40:
        r = requests.get(API, headers={"Api-Key": key}, timeout=60, params={
            "scope": "affiliate.show.events", "include": "price,venues,event_types", "per_page": 100, "page": page})
        if r.status_code != 200:
            print(f"  API: {r.status_code} {r.text[:150]}")
            break
        d = r.json()
        out += d.get("data", [])
        if page >= ((d.get("meta") or {}).get("pagination") or d.get("pagination") or {}).get("total_pages", 0):
            complete = True
            break
        page += 1
    if complete:
        CACHE.write_text(json.dumps(out), encoding="utf-8")
    return out


def city_of(ev: dict) -> str | None:
    m = re.match(r"https://([a-z-]+)\.platinumlist\.net", ev.get("url") or "")
    return UAE.get(m.group(1)) if m else None


def category(ev: dict) -> str:
    names = " ".join(t.get("name", "") for t in (ev.get("event_types") or {}).get("data", [])).lower() + " " + (ev.get("name") or "").lower()
    for pat, cat in CAT_RULES:
        if re.search(pat, names):
            return cat
    return "culture"


def price_of(ev: dict) -> tuple[str | None, int | None]:
    p = ((ev.get("price") or {}).get("data") or {})
    if p.get("is_sold_out"):
        return None, None
    val, cur = p.get("price"), p.get("currency")
    if isinstance(val, (int, float)) and val > 0 and cur:
        return f"From {cur} {float(val):g}", (round(float(val)) if cur == "AED" else None)
    return None, None


_VSTOP = {"dubai", "abu", "dhabi", "hotel", "resort", "the", "and", "park", "palm", "jumeirah", "club", "beach", "restaurant", "centre", "center", "sharjah", "zabeel"}


def same_venue(a: str | None, b: str | None) -> bool:
    """True także wtedy, gdy któregoś lokalu nie znamy (wtedy ostrożnie: duplikat)."""
    ta, tb = ({w for w in re.findall(r"[a-z0-9]+", (x or "").lower()) if len(w) > 2} - _VSTOP for x in (a, b))
    return not ta or not tb or bool(ta & tb)


def describe(ev: dict) -> str | None:
    """Krótki opis: teaser, a gdy go brak (bramka wymaga 40 znaków) – pierwsze zdania opisu z API, do 260 znaków."""
    t = (ev.get("text_teaser") or "").strip()
    if len(t) >= 40:
        return t[:400]
    d = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", ev.get("description") or "")))
    d = re.sub(r"^\s*(more info|[-.\s,])+", "", d, flags=re.I).strip()
    out = ""
    for sent in re.split(r"(?<=[.!?])\s+", d):
        if out and len(out) + len(sent) > 260:
            break
        out = f"{out} {sent}".strip()
        if len(out) >= 90:
            break
    return out[:400] if len(out) >= 40 else (t or None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    key = os.environ.get("PLATINUMLIST_API_KEY", "").strip()
    if not key:
        print("Brak PLATINUMLIST_API_KEY: pomijam Platinumlist API.")
        return 0
    db = DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    now = dt.datetime.now(TZ)
    today = now.date().isoformat()
    horizon = (now.date() + dt.timedelta(days=HORIZON_DAYS)).isoformat()
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()

    evs = fetch_all(key)
    uae = [e for e in evs if city_of(e)]
    print(f"Platinumlist API: {len(evs)} pozycji, w ZEA {len(uae)}")

    existing = db.get("events", {"select": "id,title,venue,start_date,end_date,start_time,price_text,url,official_url,bot_key,status",
                                 "or": f"(start_date.gte.{today},end_date.gte.{today})", "limit": "10000"})  # 2.01.2027: także trwające (patrz „cover” niżej)
    by_slug: dict[str, list[dict]] = {}
    for e in existing:
        for s in {slug(u) for u in (e.get("url"), e.get("official_url")) if u and "platinumlist" in u} - {None}:
            by_slug.setdefault(s, []).append(e)
    keys = {e.get("bot_key") for e in existing}

    stats = {"single": 0, "nowe": 0, "uzup_godzina": 0, "uzup_cena": 0, "pominiete_ciagle": 0, "duplikaty": 0}
    for ev in uae:
        if ev.get("is_online") or ev.get("is_attraction"):
            continue
        st, en = ev.get("start") or 0, ev.get("end") or 0
        types = " ".join(t.get("name", "") for t in (ev.get("event_types") or {}).get("data", []))
        multi = bool(en and en - st > MAX_SPAN)
        if not st or (multi and (en - st > MAX_RUN or st < now.timestamp() or OFFER_TYPES.search(types + " " + (ev.get("name") or "")))):
            stats["pominiete_ciagle"] += 1
            continue
        sdt = dt.datetime.fromtimestamp(st, TZ)
        sd, stime = sdt.date().isoformat(), sdt.strftime("%H:%M")
        if sd < today or sd > horizon:
            continue
        stats["single"] += 1
        price, pmin = price_of(ev)
        s = slug(ev.get("url") or "")

        # 2. uzupełnienie istniejących kart z tym samym linkiem i tą samą datą
        same = [e for e in by_slug.get(s or "", []) if e["start_date"] == sd]
        if same:
            for e in same:
                fix = {}
                if not e.get("start_time"):
                    fix["start_time"] = stime
                if not e.get("price_text") and price:
                    fix.update({"price_text": price, "price_min_aed": pmin})
                if fix:
                    stats["uzup_godzina"] += "start_time" in fix
                    stats["uzup_cena"] += "price_text" in fix
                    print(f"  ~ {e['title'][:60]} | {sd} | {fix}")
                    if not args.dry_run:
                        db.update("events", {"id": e["id"]}, {**fix, "updated_at": now_iso})
            continue

        # 2.01.2027 03:07 (część I): cotygodniowa pozycja („HUSHH Latino Nights, Every Saturday”) przesuwa w API „start” na najbliższy
        # termin; karta z tym samym linkiem już trwała (19.12–30.01), ale lista „existing” brała tylko karty startujące od dziś, więc
        # weszła druga z datą 2.01. Ten sam link + data w środku terminu istniejącej karty = ta sama pozycja, nic nie dodajemy.
        if any(e["start_date"] <= sd <= (e.get("end_date") or e["start_date"]) and e.get("status") in ("approved", "pending") for e in by_slug.get(s or "", [])):
            stats["duplikaty"] += 1
            continue
        # 1. nowa karta
        bk = f"platinumlist:{ev['id']}:{sd}"
        if bk in keys:
            continue
        title = (ev.get("name") or "").strip()
        ed = dt.datetime.fromtimestamp(en, TZ).date().isoformat() if multi else sd
        # kilkudniowe: ta sama nazwa w okolicy tych dat (±45 dni) = duplikat, bo inne źródło mogło podać inny pierwszy dzień
        lo, hi = ((sdt.date() - dt.timedelta(days=45)).isoformat(), (dt.date.fromisoformat(ed) + dt.timedelta(days=45)).isoformat()) if multi else (sd, sd)
        # 22.12.2026: podobny tytuł w INNYM lokalu to nie duplikat („Under The Stars” w Zabeel Park i w Jumeirah Zabeel Saray);
        # karta wchodzi jako pending, a ostatecznie decyduje bramka jakości
        venue = (((ev.get("venues") or {}).get("data") or [{}])[0].get("name") or "").strip() or None
        if any(lo <= e["start_date"] <= hi and titles_match(e["title"], title) and same_venue(e.get("venue"), venue) for e in existing):
            stats["duplikaty"] += 1
            continue
        edt = dt.datetime.fromtimestamp(en, TZ) if en else None
        gaps = [g for g, ok in (("price", bool(price)), ("venue", bool(venue))) if not ok]
        item = {
            "title": title[:200], "description": describe(ev), "category": category(ev),
            "start_date": sd, "end_date": edt.date().isoformat() if edt and edt.date().isoformat() != sd else None,
            "start_time": stime, "end_time": edt.strftime("%H:%M") if edt and edt.date().isoformat() == sd else None,
            "venue": venue, "city": city_of(ev), "price_text": price, "price_min_aed": pmin, "is_free": False,
            "url": ev.get("url"), "official_url": ev.get("url"), "source_name": SOURCE, "source_url": ev.get("url"),
            "status": "pending", "bot_key": bk, "gaps": gaps, "last_seen_at": now_iso,
            "evidence": {"page": ev.get("url"), "api": "Platinumlist API v7", "event_id": ev.get("id")},
        }
        item = {k: v for k, v in item.items() if v not in (None, "", [])} | {"gaps": gaps}
        print(f"  + {title[:60]} | {sd} {stime} | {(venue or '-')[:35]} | {item['city']} | {price}")
        if not args.dry_run:
            try:
                db.insert("events", item)
            except Exception as e:
                print(f"    błąd zapisu: {str(e)[:150]}")
                continue
        existing.append({"title": title, "start_date": sd, "venue": venue})
        keys.add(bk)
        stats["nowe"] += 1
    print("Platinumlist API:", stats)
    date_check(db, uae, existing, now, args.dry_run, now_iso)
    return 0


def date_check(db, uae: list[dict], existing: list[dict], now: dt.datetime, dry: bool, now_iso: str) -> None:
    """3. KONTROLA DAT (23.12.2026, kontrola jakości – część I). Bot stron-list (źródło „Platinumlist Dubai”) przypisywał wydarzeniu
    datę sąsiedniej pozycji z listy: 23.12 zdjęte ręcznie 22 karty z tym samym biletem i złą datą (Big Baby Tape 24.12 i 17.04 zamiast
    3.01, Kumar Sanu 3.01 zamiast 25.12, Sooryaputhran ×4). API podaje prawdziwy termin, więc co dzień:
      - karta zatwierdzona z linkiem do biletu, której data nie mieści się w żadnym terminie z API, a inna zatwierdzona karta
        z tym samym biletem ma dobrą datę → karta ze złą datą odrzucona (PL|DATE_REJECT);
      - zła data, brak drugiej karty, a API zna dokładnie jeden jednodniowy termin → data (i godzina) poprawione (PL|DATE_FIX);
      - pozostałe → tylko PL|DATE_CHECK do ręcznego sprawdzenia w nocnej kontroli.
    Bezpiecznik: ponad 40 kart do zmiany w jednym przebiegu = podejrzenie błędu API, nic nie jest zapisywane."""
    today = now.date()
    ranges: dict[str, list[tuple[dt.date, dt.date, str]]] = {}
    unknown: set[str] = set()
    for ev in uae:
        s = slug(ev.get("url") or "")
        if not s:
            continue
        st, en = ev.get("start") or 0, ev.get("end") or 0
        if not st:
            unknown.add(s)
            continue
        sdt = dt.datetime.fromtimestamp(st, TZ)
        edt = dt.datetime.fromtimestamp(en, TZ) if en and en > st else sdt
        ranges.setdefault(s, []).append((sdt.date(), edt.date(), sdt.strftime("%H:%M")))
    todo = []
    by_slug: dict[str, list[dict]] = {}
    for e in existing:
        if e.get("status") != "approved" or not e.get("id"):
            continue
        for s in {slug(u) for u in (e.get("url"), e.get("official_url")) if u and "platinumlist" in u} - {None}:
            by_slug.setdefault(s, []).append(e)

    def fits(e: dict, rs) -> bool:
        d0 = dt.date.fromisoformat(e["start_date"])
        d1 = dt.date.fromisoformat(e["end_date"]) if e.get("end_date") else d0
        # jeden dzień luzu: impreza po północy bywa zapisana z datą poprzedniego wieczoru
        return any(d0 <= b and d1 >= a - dt.timedelta(days=1) for a, b, _ in rs)

    for s, cards in by_slug.items():
        rs = ranges.get(s)
        if not rs or s in unknown:
            continue
        good = [e for e in cards if fits(e, rs)]
        for e in cards:
            if e in good:
                continue
            api = ", ".join(sorted({a.isoformat() if a == b else f"{a.isoformat()}..{b.isoformat()}" for a, b, _ in rs}))[:120]
            _d0 = dt.date.fromisoformat(e["start_date"])
            # API bywa wpisane z błędnym rokiem (4 sylwestry 31.12.2026 mają w API 31.12.2027) – ten sam dzień i miesiąc, inny rok
            # albo różnica ponad 200 dni: nic nie zmieniamy, tylko zgłaszamy
            if any((a.month, a.day) == (_d0.month, _d0.day) for a, _, _ in rs) or min(abs((a - _d0).days) for a, _, _ in rs) > 200:
                todo.append(("DATE_CHECK", e, None, api + " (rok w API?)"))
            elif good:
                todo.append(("DATE_REJECT", e, {"status": "rejected"}, api))
            elif len(rs) == 1 and rs[0][0] == rs[0][1] and rs[0][0] >= today:
                # ta sama impreza może już mieć kartę z dobrą datą pod innym linkiem (strona organizatora) – wtedy bez drugiej kopii
                if any(o.get("status") == "approved" and o.get("id") != e["id"] and o["start_date"] == rs[0][0].isoformat()
                       and titles_match(o.get("title") or "", e.get("title") or "") for o in existing):
                    todo.append(("DATE_REJECT", e, {"status": "rejected"}, api))
                    continue
                fix = {"start_date": rs[0][0].isoformat(), "start_time": rs[0][2]}
                if e.get("end_date"):
                    fix["end_date"] = None
                todo.append(("DATE_FIX", e, fix, api))
                good.append(e)  # kolejna karta tego samego biletu ze złą datą jest już tylko kopią
            else:
                todo.append(("DATE_CHECK", e, None, api))
    writes = [t for t in todo if t[2]]
    if len(writes) > 40:
        print(f"PL|DATE_STOP|{len(writes)} kart do zmiany – za dużo, nic nie zapisuję (sprawdź API)")
        writes = []
    for kind, e, fix, api in todo:
        print(f"PL|{kind}|{e['id']}|{(e.get('title') or '')[:70]}|karta {e['start_date']}|API {api}")
        if fix and not dry and (kind, e, fix, api) in writes:
            db.update("events", {"id": e["id"]}, {**fix, "updated_at": now_iso})
    print(f"PL|DATE_SUM|sprawdzone bilety {len(by_slug)}|odrzucone {sum(t[0] == 'DATE_REJECT' for t in todo)}|poprawione {sum(t[0] == 'DATE_FIX' for t in todo)}|do sprawdzenia {sum(t[0] == 'DATE_CHECK' for t in todo)}")


if __name__ == "__main__":
    sys.exit(main())
