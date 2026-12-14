"""14.12.2026: tylko odczyt – id i status miejsc po nazwie (Dino World, The Storm Coaster)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for n in ["Dino World", "The Storm Coaster"]:
    for p in db.get("places", {"select": "id,name,status,city", "name": f"eq.{n}"}):
        print("FP|", p)
