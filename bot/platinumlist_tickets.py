"""Pilnuje linków do biletów Platinumlist przy MIEJSCACH (pole places.url → przycisk „Tickets” w apce). 22.12.2026 (Bartosz „Robić”).

- bilet zniknął ze sprzedaży → url = null (przycisk znika); miejsce i jego strona oficjalna zostają bez zmian;
- wycieczka (daytrips) z niesprzedawanym biletem → pending;
- inne miejsce, którego GŁÓWNYM linkiem jest niesprzedawany bilet → tylko raport (LINK|...), decyzja w kontroli jakości.
Działa wyłącznie na pełnej liście z API (P.CACHE); niczego nie dodaje ani nie podmienia. Koszt 0.

Uruchomienie: python bot/platinumlist_tickets.py [--dry-run]
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import platinumlist_api as P  # noqa: E402
import run as R  # noqa: E402

MAX_TRIPS = 10
MAX_CLEAR = 25  # więcej naraz = podejrzana odpowiedź API, a nie prawdziwy koniec sprzedaży


def main() -> int:
    dry = "--dry-run" in sys.argv
    key = os.environ.get("PLATINUMLIST_API_KEY", "").strip()
    if not key:
        print("Brak PLATINUMLIST_API_KEY: pomijam.")
        return 0
    evs = P.fetch_all(key)
    if not P.CACHE.exists() or sum(1 for e in evs if P.city_of(e)) < 400:
        print("Lista z API niepełna: nic nie zmieniam.")
        return 0
    on_sale = {P.slug(e.get("url") or "") for e in evs if e.get("status") == "on sale"}
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    places = db.get("places", {"select": "id,name,category,url,official_url", "status": "eq.approved", "limit": "5000"})
    tick = [p for p in places if "platinumlist" in (p.get("url") or "")]
    gone = [p for p in tick if P.slug(p["url"]) not in on_sale]
    trips: list[dict] = []
    for p in places:
        if "platinumlist" in (p.get("official_url") or "") and P.slug(p["official_url"]) not in on_sale:
            print(f"LINK|{p['id']}|{p['name']}|{p['official_url']}")
            if p.get("category") == "daytrips":
                trips.append(p)
    # wycieczka istnieje tylko jako bilet: bez sprzedaży karta prowadzi donikąd → znika z apki (pending)
    if len(trips) <= MAX_TRIPS:
        for p in trips:
            print(f"  - wycieczka nie jest już w sprzedaży, ukrywam: {p['name']}")
            if not dry:
                db.update("places", {"id": p["id"]}, {"status": "pending"})
    print(f"Miejsca z przyciskiem biletów: {len(tick)}, nie ma już w sprzedaży: {len(gone)}")
    if len(gone) > MAX_CLEAR:
        print("Za dużo naraz: nic nie zmieniam, do sprawdzenia.")
        return 0
    for p in gone:
        print(f"  - usuwam link do biletów: {p['name']} ({p['url']})")
        if not dry:
            db.update("places", {"id": p["id"]}, {"url": None})
    return 0


if __name__ == "__main__":
    sys.exit(main())
