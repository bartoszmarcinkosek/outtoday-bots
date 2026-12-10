"""Powtórka diag_ticketlists2 tylko dla BookMyShow i Platinumlist Ajman (nocna praca 10.12.2026)."""
import os, runpy
os.environ["TL_ONLY"] = "bookmyshow|ajman"
runpy.run_path(os.path.join(os.path.dirname(__file__), "diag_ticketlists2.py"), run_name="__main__")
