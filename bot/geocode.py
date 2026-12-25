"""OutToday: zamienia nazwy miejsc na współrzędne (OpenStreetMap / Nominatim) dla eventów, miejsc i ofert.

Zasady Nominatim: max 1 zapytanie na sekundę, własny User-Agent, wyniki zapisane w pamięci podręcznej
(sources/geo_cache.json), więc to samo miejsce nigdy nie jest pytane drugi raz.
Wynik musi leżeć w ZEA i nie dalej niż 70 km od środka miasta wpisu; inaczej zostaje bez współrzędnych.
Uruchomienie: python bot/geocode.py [--limit 1500]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

CACHE = os.path.join(os.path.dirname(__file__), "..", "sources", "geo_cache.json")
UA = "OutToday-app/1.0 (UAE events app; contact outtodayapp.uae@gmail.com)"
CITY = {"Dubai": (25.20, 55.27), "Abu Dhabi": (24.45, 54.38), "Al Ain": (24.21, 55.74), "Sharjah": (25.34, 55.41),
        "Ajman": (25.40, 55.48), "Ras Al Khaimah": (25.79, 55.94), "Fujairah": (25.13, 56.33), "Umm Al Quwain": (25.56, 55.55)}
# 10.12.2026: eksklawy i odległe części emiratów (Hatta, wschodnie wybrzeże Szardży, Masfout, Al Dhafra) leżą >70 km od
# środka miasta wpisu – wcześniej ich pinezki były odrzucane. Teraz wynik może leżeć 70 km od środka miasta ALBO od jednego z tych punktów.
EXTRA = {"Dubai": [(24.80, 56.12)], "Sharjah": [(25.34, 56.35), (25.07, 56.35), (25.62, 56.27)], "Ajman": [(24.81, 56.10), (25.33, 56.00)],
         "Abu Dhabi": [(23.13, 53.77), (23.68, 53.70), (24.11, 52.73), (24.10, 53.53), (24.32, 52.60), (24.50, 52.31)],
         "Al Ain": [(24.45, 55.20)]}


def near_city(res, city: str, lim: float = 70) -> bool:
    return any(km(res, c) <= lim for c in [CITY[city]] + EXTRA.get(city, []))


VAGUE = re.compile(r"^(various|multiple|online|virtual|tbc|tba|-|uae|dubai|abu dhabi|sharjah|ajman|fujairah|al ain|"
                   r"ras al khaimah|umm al quwain|united arab emirates)\s*(region|desert|city|emirate)?\s*$|various venues|across (the )?(city|emirate|uae)"
                   # 26.12.2026 (kontrola jakości, część I): „Daftah, near Masafi (meeting point shared by the organiser)” dostało punkt w centrum Dubaju
                   r"|meeting point shared by the organi[sz]er|\bpick-?up (in|from)\b", re.I)


def km(a, b):
    r = math.radians
    d = math.sin(r(b[0] - a[0]) / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(r(b[1] - a[1]) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


# Nazwy, pod którymi OpenStreetMap zna miejsca (nazwa w ogłoszeniach -> nazwa w OSM)
ALIAS = [
    (r"adnec centre al ain|adnec al ain|al ain convention", "Al Ain Convention Centre"),
    (r"al ain oasis", "Al Ain Oasis"),
    (r"jahili", "Al Jahili Fort"),
    (r"qattara", "Al Qattara Oasis"),
    (r"al ain rotana", "Al Ain Rotana"),
    (r"al ain palace", "Al Ain Palace Hotel"),
    (r"radisson blu.*al ain", "Radisson Blu Hotel & Resort, Al Ain"),
    (r"hili fun city", "Hili Fun City"),
    (r"al ain zoo", "Al Ain Zoo"),
    (r"jebel hafeet|jabal hafeet|jebel hafit", "Jebel Hafeet"),
    (r"green mubazzarah|mubazzarah", "Green Mubazzarah"),
    (r"telal resort", "Telal Resort"),
]


def candidates(venue: str, city: str) -> list[str]:
    v = re.sub(r"\s+", " ", venue).strip(" ,")
    parts = [p.strip() for p in v.split(",") if p.strip()]
    out = [f"{name}, Al Ain" if "Al Ain" not in name else name for rx, name in ALIAS if re.search(rx, v, re.I)]
    out += [f"{v}, {city}"]
    if len(parts) > 1:  # "Outlet, Hotel" -> spróbuj samego hotelu / ostatniej części
        out += [f"{parts[-1]}, {city}", f"{parts[0]}, {city}"]
    # zbyt ogólne zapytania (samo miasto/kraj/dzielnica) dają środek miasta zamiast miejsca – nie używamy ich
    return [q for q in dict.fromkeys(out) if not too_generic(q.rsplit(",", 1)[0], city)]


GENERIC = {"ae", "uae", "united arab emirates", "dubai", "abu dhabi", "sharjah", "ajman", "ras al khaimah", "rak",
           "fujairah", "umm al quwain", "al ain", "outdoor area", "various locations", "multiple locations", "tbc", "tba",
           "downtown", "downtown dubai", "dubai marina", "saadiyat island", "yas island", "jlt", "al marjan island"}


def too_generic(head: str, city: str) -> bool:
    h = re.sub(r"[^a-z ]", "", head.lower()).strip()
    return h in GENERIC or h == city.lower() or len(h) < 3


def lookup(q: str, cache: dict) -> list | None:
    if q in cache:
        return cache[q]
    time.sleep(1.1)
    try:
        r = requests.get("https://nominatim.openstreetmap.org/search",
                         params={"q": q, "format": "jsonv2", "limit": 1, "countrycodes": "ae"},
                         headers={"User-Agent": UA}, timeout=30)
        res = r.json() if r.status_code == 200 else None
    except (requests.RequestException, ValueError):
        return None
    if res is None:  # błąd serwera / blokada – nie zapamiętujemy, spróbujemy następnej nocy
        return None
    cache[q] = [float(res[0]["lat"]), float(res[0]["lon"])] if res else []
    return cache[q]


_PSTOP = {"the", "al", "at", "and", "of", "by", "a", "in", "hotel", "resort", "restaurant", "bar", "lounge", "dubai", "abu", "dhabi", "sharjah",
          "ajman", "ras", "khaimah", "fujairah", "ain", "umm", "quwain", "uae", "spa"}


def _pw(s: str) -> set:
    return {x for x in re.findall(r"[a-z0-9]+", (s or "").lower().replace("'", "").replace("’", "")) if x not in _PSTOP}


def lookup_places(venue: str, city: str, cache: dict) -> list | None:
    """10.12.2026: Google Places (New) Text Search – znajduje restauracje, bary i atrakcje po nazwie (Geocoding API ich nie zna).
    Przyjmujemy tylko, gdy WSZYSTKIE znaczące słowa nazwy (pierwsza część przed przecinkiem) są w nazwie z Google."""
    global _g_used
    k = f"p:{venue}|{city}"
    if k in cache and not (RETRY and cache[k] == []):
        return cache[k]
    if not GKEY or _g_used >= G_MAX:
        return None
    _g_used += 1
    c = CITY[city]
    try:
        j = requests.post("https://places.googleapis.com/v1/places:searchText", timeout=30,
                          headers={"X-Goog-Api-Key": GKEY, "X-Goog-FieldMask": "places.displayName,places.location,places.businessStatus"},
                          json={"textQuery": f"{venue}, {city}, United Arab Emirates", "maxResultCount": 1, "regionCode": "AE",
                                "locationBias": {"circle": {"center": {"latitude": c[0], "longitude": c[1]}, "radius": 50000}}}).json()
    except (requests.RequestException, ValueError):
        return None
    if "error" in j:
        print(f"[places] {str(j['error'].get('message', ''))[:120]}", flush=True)
        return None
    p = (j.get("places") or [None])[0]
    want = _pw(venue.split(",")[0])
    if not p or not want or not want <= _pw(p.get("displayName", {}).get("text", "")) or p.get("businessStatus") == "CLOSED_PERMANENTLY":
        cache[k] = []
    else:
        cache[k] = [p["location"]["latitude"], p["location"]["longitude"]]
    return cache[k]


_BL = os.path.join(os.path.dirname(__file__), "..", "sources", "pin_blocked.json")
BLOCKED = json.load(open(_BL, encoding="utf-8")) if os.path.exists(_BL) else {}
GKEY = os.environ.get("GOOGLE_GEOCODE_KEY", "").strip()
G_MAX = int(os.environ.get("G_MAX", "1500"))
# 21.12.2026 (Bartosz: „pinezki szybciej”): RETRY_MISS=1 – ponów w Google wpisy, które kiedyś dały „brak” (zapisany pusty wynik
# blokował ponowne pytanie na zawsze; Google z czasem dodaje nowe lokale). Raz w tygodniu (niedziela) + ręcznie.
RETRY = os.environ.get("RETRY_MISS", "") == "1"  # bezpiecznik: darmowe 10 000 zapytań miesięcznie
_g_used = 0
COARSE = {"locality", "political", "country", "administrative_area_level_1", "administrative_area_level_2", "colloquial_area"}


def lookup_google(q: str, cache: dict) -> list | None:
    """Zapas dla miejsc, których OpenStreetMap nie zna (hotelowe restauracje, bary). Tylko trafienia w konkretne miejsce."""
    global _g_used
    k = "g:" + q
    if k in cache and not (RETRY and cache[k] == []):
        return cache[k]
    if not GKEY or _g_used >= G_MAX:
        return None
    _g_used += 1
    try:
        r = requests.get("https://maps.googleapis.com/maps/api/geocode/json",
                         params={"address": q, "region": "ae", "components": "country:AE", "key": GKEY}, timeout=30).json()
    except (requests.RequestException, ValueError):
        return None
    st = r.get("status")
    if st not in ("OK", "ZERO_RESULTS"):
        print(f"[google] {st}: {r.get('error_message', '')[:120]}", flush=True)
        return None
    res = (r.get("results") or [None])[0]
    if not res or set(res.get("types", [])) <= COARSE:
        cache[k] = []  # nic albo tylko miasto/emirat – to nie jest dokładna lokalizacja
    else:
        loc = res["geometry"]["location"]
        cache[k] = [loc["lat"], loc["lng"]]
    return cache[k]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=1500)
    a = ap.parse_args()
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    today = R.today_uae().isoformat()
    jobs = []
    for table, name_col, extra in (("events", "venue", {"end_date": f"gte.{today}"}), ("places", "name", {}), ("deals", "venue", {})):
        q = {"select": f"id,{name_col},city,lat", "lat": "is.null", "status": "neq.rejected", "limit": "5000"}
        if table == "events":
            q["or"] = f"(end_date.gte.{today},start_date.gte.{today})"
        rows = db.get(table, q)
        jobs += [(table, r["id"], r.get(name_col) or "", r.get("city") or "") for r in rows]
    print(f"Bez współrzędnych: {len(jobs)}")
    done = miss = 0
    for table, rid, venue, city in jobs[: a.limit]:
        if f"{venue.strip()}|{city}" in BLOCKED:  # pinezka odrzucona przez pin_verify.py – nie wpisujemy jej znowu
            miss += 1
            continue
        if not venue or VAGUE.search(venue.strip()) or city not in CITY:
            miss += 1
            continue
        hit = None
        for q in candidates(venue, city):
            res = lookup(q, cache)
            if res and near_city(res, city):
                hit = res
                break
        if not hit and GKEY:
            for q in candidates(venue, city)[:2]:
                res = lookup_google(q, cache)
                if res and near_city(res, city):
                    hit = res
                    break
        if not hit and GKEY:
            res = lookup_places(venue.strip(), city, cache)
            if res and near_city(res, city):
                hit = res
        if not hit:
            miss += 1
            continue
        db.update(table, {"id": rid}, {"lat": round(hit[0], 6), "lng": round(hit[1], 6)})
        done += 1
        if done % 50 == 0:
            json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
            print(f"... {done} gotowe", flush=True)
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"\nZ współrzędnymi: {done}. Nie znaleziono / zbyt ogólne: {miss}. Pamięć podręczna: {len(cache)} zapytań. Google: {_g_used} zapytań.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
