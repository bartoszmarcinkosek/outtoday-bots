"""Lista kart wycieczek z bota board_tours (Day Trips). Bez AI. TL|id|status|miasto|cena|nazwa|obszar."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rows = db.get("places", {"select": "id,status,city,price_text,name,area,category", "source_name": "like.Tour seller list*", "limit": "2000"})
for r in rows:
    print(f"TL|{r['id']}|{r['status']}|{r['city']}|{r.get('price_text') or '-'}|{r['name']}|{r.get('area') or '-'}")
print(f"TL|SUMMARY|{len(rows)}")
