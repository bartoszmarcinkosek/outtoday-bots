"""31.12.2026: szybka kontrola biletów (wyprzedane, odwołane, martwe) dla wydarzeń zaczynających się dziś i jutro. Tylko odczyt, bez AI."""
import os, runpy
os.environ["LK_DAYS"] = "1"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "linkcheck.py"), run_name="__main__")
