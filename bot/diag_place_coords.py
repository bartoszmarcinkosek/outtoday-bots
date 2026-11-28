"""Tylko odczyt: współrzędne zatwierdzonych miejsc (do dopasowania zdjęć z GPS). Wypisuje PC|id|nazwa|miasto|kategoria|lat|lng."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for p in db.get("places", {"select": "id,name,city,category,lat,lng", "status": "eq.approved", "limit": "9000"}):
    if p.get("lat") is not None:
        print(f"PC|{p['id']}|{p['name']}|{p.get('city')}|{p.get('category')}|{p['lat']}|{p['lng']}")
