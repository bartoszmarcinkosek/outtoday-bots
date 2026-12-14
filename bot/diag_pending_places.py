"""14.12.2026: tylko odczyt – miejsca pending z danego źródła (PP_SRC), pełne wiersze jako JSON (do podglądu zdjęć i zatwierdzenia)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
src = os.environ.get("PP_SRC", "Google Maps (sprawdzone 14.12)")
for p in db.get("places", {"select": "*", "status": "eq.pending", "source_name": f"eq.{src}", "limit": "500"}):
    print("PPL|" + json.dumps(p, ensure_ascii=False, default=str))
