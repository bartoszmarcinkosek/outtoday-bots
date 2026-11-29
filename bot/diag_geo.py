"""Tylko odczyt: współrzędne miejsc, ofert i wydarzeń (GEO|tabela|id|miasto|nazwa|miejsce|lat|lng) – do dopasowania własnych zdjęć po GPS."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
c = lambda s: str(s or "").replace("|", " ").replace("\n", " ")[:60]
for t, name, venue in (("places", "name", "area"), ("deals", "title", "venue"), ("events", "title", "venue")):
    off = 0
    while True:
        rows = db.get(t, {"select": f"id,{name},{venue},city,lat,lng", "status": "eq.approved", "lat": "not.is.null", "order": "id", "limit": "1000", "offset": str(off)})
        for r in rows:
            print(f"GEO|{t}|{r['id']}|{c(r.get('city'))}|{c(r.get(name))}|{c(r.get(venue))}|{r['lat']}|{r['lng']}")
        if len(rows) < 1000:
            break
        off += 1000
