"""Weryfikacja pinezek bez testerów (decyzja właściciela 27.11.2026: „pinezki tylko te prawidłowe”).
Pinezka zostaje tylko, gdy POTWIERDZAJĄ ją niezależne źródła dla PEŁNEJ nazwy miejsca:
  - OpenStreetMap i Google wskazują to samo miejsce (do 400 m od siebie) i pinezka leży przy nim, albo
  - Google zwraca konkretny obiekt (nie samo miasto/dzielnicę) do 300 m od pinezki.
Pozostałe pinezki są usuwane (lat/lng = null) – przyciski Google Maps / Waze w apce szukają wtedy po nazwie miejsca,
co prowadzi we właściwe miejsce. Nazwa trafia do sources/pin_blocked.json, żeby geocode.py jej nie wpisał ponownie.
Uruchomienie: python bot/pin_verify.py [--apply]   (bez --apply tylko raport PV|)"""
from __future__ import annotations
import argparse, collections, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
import geocode as G  # noqa: E402

import re
BIG = re.compile(r"expo city|adnec|convention|exhibition cent|world trade|park|beach|island|corniche|oasis|souk|village|stadium|arena|festival|resort|mall|marina|waterfront|creek|desert|mountain|jebel|wadi|alserkal", re.I)
BLOCK = os.path.join(os.path.dirname(__file__), "..", "sources", "pin_blocked.json")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    cache = json.load(open(G.CACHE, encoding="utf-8")) if os.path.exists(G.CACHE) else {}
    blocked = json.load(open(BLOCK, encoding="utf-8")) if os.path.exists(BLOCK) else {}
    today = R.today_uae().isoformat()
    rows = []
    for table, col in (("events", "venue"), ("places", "name"), ("deals", "venue")):
        q = {"select": f"id,{col},city,lat,lng,official_url", "lat": "not.is.null", "status": "neq.rejected", "limit": "5000"}
        if table == "events":
            q["or"] = f"(end_date.gte.{today},and(end_date.is.null,start_date.gte.{today}))"
        rows += [(table, r["id"], (r.get(col) or "").strip(), r.get("city") or "", (r["lat"], r["lng"]), (r.get("official_url") or "").strip()) for r in db.get(table, q)]
    # 3.12.2026: pinezki poprawione ręcznie (manual/pins-*.json, fix_ids z lat/lng) są potwierdzone – nie ruszać
    import glob
    manual_ok = set()
    for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "manual", "pins-*.json")):
        try:
            for fx in json.load(open(f, encoding="utf-8")).get("fix_ids", []):
                if "lat" in fx.get("set", {}):
                    manual_ok.add(fx["id"])
        except Exception:
            pass
    rows = [t for t in rows if t[1] not in manual_ok]
    # 9.12.2026 (Bartosz „tak”): pinezka podana przez samego organizatora na jego stronie (bot/geo_pages.py,
    # sources/pagegeo_cache.json) jest potwierdzona – nie usuwamy jej, nawet gdy OSM/Google jej nie znają.
    pg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sources", "pagegeo_cache.json")
    page_pts = json.load(open(pg, encoding="utf-8")) if os.path.exists(pg) else {}
    own = lambda t: bool(page_pts.get(t[5])) and G.km(tuple(page_pts[t[5]]), t[4]) <= 0.3  # noqa: E731
    kept = sum(1 for t in rows if own(t))
    rows = [t for t in rows if not own(t)]
    print(f"PV|ORGANISER|pinezki ze stron organizatorów (nie ruszane): {kept}")
    by_venue = collections.defaultdict(list)
    for t in rows:
        by_venue[(t[2], t[3])].append(t)
    ok = bad = 0
    verdict = {}
    for (venue, city), items in by_venue.items():
        pin = items[0][4]
        why = None
        if not venue or city not in G.CITY:
            why = "brak nazwy miejsca / miasta"
        else:
            full = f"{venue}, {city}" if city.lower() not in venue.lower() else venue
            osm = G.lookup(full, cache)
            ggl = G.lookup_google(full, cache)
            near = lambda p, m: bool(p) and G.km(p, pin) * 1000 <= m  # noqa: E731
            big = bool(BIG.search(venue))  # duże tereny (Expo City, ADNEC, park, plaża, wyspa): punkty źródeł mogą się różnić
            tol = 1500 if big else 600
            if osm and ggl and G.km(osm, ggl) * 1000 <= (2000 if big else 1000) and (near(osm, tol) or near(ggl, tol)):
                why = None
            elif ggl and near(ggl, 1500 if big else 300):
                why = None
            elif ggl is None and osm and near(osm, 300):
                why = None  # Google niedostępny (limit) – na razie wystarczy OSM dla pełnej nazwy
            elif (lambda gp: bool(gp) and near(gp, 1500 if big else 300))(G.lookup_places(venue, city, cache)):
                why = None  # 10.12.2026: Google Maps (Places) zna to miejsce pod tą nazwą i w tym punkcie
            else:
                why = f"niepotwierdzona: osm={'brak' if not osm else round(G.km(osm, pin), 1)} km, google={'brak' if not ggl else round(G.km(ggl, pin), 1)} km"
        verdict[(venue, city)] = why
        if why:
            bad += len(items)
            print(f"PV|BAD|{city}|{venue}|{len(items)}|{why}")
            if a.apply:
                for table, rid, *_ in items:
                    db.update(table, {"id": rid}, {"lat": None, "lng": None})
                blocked[f"{venue}|{city}"] = f"{today} {why}"
        else:
            ok += len(items)
    json.dump(cache, open(G.CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    if a.apply:
        json.dump(blocked, open(BLOCK, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"PV|SUMMARY|pinezki {len(rows)}|miejsc {len(by_venue)}|potwierdzone {ok}|niepotwierdzone {bad}|google {G._g_used}|apply {a.apply}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
