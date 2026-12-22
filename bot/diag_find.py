"""Tylko odczyt: id kart po fragmencie nazwy (zmienna FIND, oddzielone |). 22.12: is_indoor jest tylko w places."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for q in os.environ.get("FIND", "Hour of The Frost|Under The Stars|MiMi|Cinque|Animenia|Furusiyya|Krasota|Naughty Noodles|Call of the Jungle|Steak Saturdays|Pranzo|Rixos The Palm|Sana Sunday|MORONS|Dinner in the sky|Plato|Omakase|Cinematic|Giardino|Vanitas|Enigma|Mi Amie").split("|"):
    for t, nm, ex in (("places", "name", ",is_indoor"), ("events", "title", ",start_date"), ("deals", "title", "")):
        for r in db.get(t, {"select": f"id,{nm},city,status,official_url{ex}", nm: f"ilike.*{q}*", "limit": "40"}):
            print(f"FD|{t}|{r['id']}|{r.get(nm)}|{r.get('city')}|{r.get('start_date') or ''}|indoor={r.get('is_indoor')}|{r.get('status')}|{r.get('official_url')}")
print("FD|KONIEC")
