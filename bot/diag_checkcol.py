"""Tylko odczyt: czy kolumna places.checked_at istnieje."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
try:
    print("CC|OK", db.get("places", {"select": "id,checked_at", "limit": "1"}))
except Exception as e:
    print("CC|BRAK", str(e)[:200])
