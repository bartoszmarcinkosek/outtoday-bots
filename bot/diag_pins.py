"""Tylko odczyt: pinezki podejrzanych kart (30.11). Wypisuje PN|tabela|id|tytuł|miasto|obszar|lat|lng|venue/adres|url
dla kart o id zaczynających się od PREFIXES, kart przy podanych współrzędnych oraz kart z tymi samymi nazwami miejsc."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())

PREFIXES = ("09681e7f", "9c6bcb3e", "3f3b4b24", "3ff79d69", "68bc44f0", "6ad6709b", "b6dccbb5", "e377af3b", "e4828e41")
NAMES = ("pavilion, qe2", "fairmont ajman", "fairmont fujairah")
COORD = (0.0, 0.0)

for t in ("places", "events", "deals"):
    rows = db.get(t, {"select": "*", "status": "eq.approved", "limit": "9000"})
    for r in rows:
        name = r.get("name") or r.get("title") or ""
        venue = " / ".join(str(r.get(k)) for k in ("venue", "venue_name", "place_name", "address", "location") if r.get(k))
        hay = (name + " " + venue).lower()
        lat, lng = r.get("lat"), r.get("lng")
        near = lat is not None and abs(float(lat) - COORD[0]) < 0.002 and abs(float(lng) - COORD[1]) < 0.002
        if r["id"].startswith(PREFIXES) or near or any(n in hay for n in NAMES):
            url = r.get("official_url") or r.get("url") or ""
            print(f"PN|{t}|{r['id']}|{name}|{r.get('city')}|{r.get('area')}|{lat}|{lng}|{venue[:120]}|{url[:120]}")
