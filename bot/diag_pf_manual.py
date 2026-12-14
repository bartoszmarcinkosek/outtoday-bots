"""Tylko odczyt: Google Places dla zapytań z audit/pf_queries.txt (linie PQ|). Uruchomienie: diag.yml script=diag_pf_manual."""
import os, runpy
os.environ["PF_MANUAL"] = "1"
runpy.run_path(os.path.join(os.path.dirname(__file__), "diag_places_find.py"), run_name="__main__")
