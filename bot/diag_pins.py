"""Tylko odczyt: pinezki podejrzanych kart (30.11). Wypisuje PN|tabela|id|tytuł|miasto|obszar|lat|lng|venue/adres|url
dla kart o id zaczynających się od PREFIXES, kart przy podanych współrzędnych oraz kart z tymi samymi nazwami miejsc."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())

PREFIXES = ("zzzzzzzz",)
NAMES = ('nikki beach', 'obelisk', 'five palm', 'five luxe', 'al maya', 'emirates towers', 'monkey bar', 'tap house', 'frisky fox', 'polo & equestrian', 'polo bar', 'els club', 'emirates golf club', 'cove rotana', 'green planet', 'mall of uaq', 'xva', 'anantara mina', 'souq al mina', 'jlt park', 'shangri-la dubai', 'al qana', 'jumeirah golf estates', 'aura skypool', 'grand millennium dubai', 'the club, abu dhabi', 'saadiyat nights', 'kalba stadium', 'hamdan bin rashid', 'khorfakkan art', 'hamriyah studios', 'shuwaiheen', 'al madam art', 'buffalo wings', 'the workshop dubai', 'efie gallery', 'urban bar', 'ranches restaurant', 'petshop megastore', 'shakhbout city', 'umm al emarat')
COORD = (0.0, 0.0)
# 23.12.2026: nazwy miejsc można podać w audit/pin_names.txt (jedna w linii) – bez zmiany tego pliku
_pf = os.path.join(os.path.dirname(__file__), "..", "audit", "pin_names.txt")
if os.path.exists(_pf):
    _n = tuple(l.strip().lower() for l in open(_pf, encoding="utf-8") if l.strip() and not l.startswith("#"))
    NAMES = _n or NAMES

for t in ("places", "events", "deals"):
    # 27.12.2026: tylko potrzebne kolumny (limit transferu Supabase; z "*" jedno uruchomienie = 6,5 MB)
    cols = "id,name,city,area,lat,lng,official_url,url" if t == "places" else "id,title,venue,city,area,lat,lng,official_url,url"
    rows = db.get(t, {"select": cols, "status": "eq.approved", "limit": "9000"})
    for r in rows:
        name = r.get("name") or r.get("title") or ""
        venue = " / ".join(str(r.get(k)) for k in ("venue", "venue_name", "place_name", "address", "location") if r.get(k))
        hay = (name + " " + venue).lower()
        lat, lng = r.get("lat"), r.get("lng")
        near = lat is not None and abs(float(lat) - COORD[0]) < 0.002 and abs(float(lng) - COORD[1]) < 0.002
        if r["id"].startswith(PREFIXES) or near or any(n in hay for n in NAMES):
            url = r.get("official_url") or r.get("url") or ""
            print(f"PN|{t}|{r['id']}|{name}|{r.get('city')}|{r.get('area')}|{lat}|{lng}|{venue[:120]}|{url[:120]}")
