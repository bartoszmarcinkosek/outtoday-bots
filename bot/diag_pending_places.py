"""Id miejsc czekających na zatwierdzenie (nazwa | miasto | id) – potrzebne do przypisania zdjęcia i approve_place_ids."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
for p in db.get("places", {"select": "id,name,city,created_at", "status": "eq.pending", "order": "created_at.desc", "limit": "15"}):
    print("PEND|", p["name"], "|", p["city"], "|", p["id"], "|", p["created_at"][:16])
