"""14.12.2026: tylko odczyt – miejsca pending z danego źródła (PP_SRC), pełne wiersze jako JSON (do podglądu zdjęć i zatwierdzenia)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
src = os.environ.get("PP_SRC", "\"Fever (strona sprzedawcy)\",\"Luma (strona organizatora)\",\"The Galleria (strona mallu)\"")
for t in os.environ.get("PP_TABLES", "places,events").split(","):
  for p in db.get(t, {"select": "*", "status": "eq.pending", "source_name": f"in.({src})", "limit": "500"}):
    print("PPL|" + t + "|" + json.dumps(p, ensure_ascii=False, default=str))
