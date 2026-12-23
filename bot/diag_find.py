"""Tylko odczyt: id kart po fragmencie nazwy (zmienna FIND, oddzielone |). 22.12: is_indoor jest tylko w places."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for q in os.environ.get("FIND", "Day Pass at Anantara Mina|Island Day Pass at Inter|Golden Hour at Beach|Spice Up Your Lunch|Three-Course Lunch at Sea|Mangrove Afternoon|Flavours to Share|From Italy to the World|Full Moon Reset|GCC Staycation Special|Spoons of the Season").split("|"):
    for t, nm, ex in (("places", "name", ",is_indoor"), ("events", "title", ",start_date"), ("deals", "title", "")):
        for r in db.get(t, {"select": f"id,{nm},city,status,official_url{ex}", nm: f"ilike.*{q}*", "limit": "40"}):
            print(f"FD|{t}|{r['id']}|{r.get(nm)}|{r.get('city')}|{r.get('start_date') or ''}|indoor={r.get('is_indoor')}|{r.get('status')}|{r.get('official_url')}")
print("FD|KONIEC")
