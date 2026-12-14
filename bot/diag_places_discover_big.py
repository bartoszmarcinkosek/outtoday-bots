"""diag_places_discover dla Dubaju i Abu Zabi (tylko odczyt). diag.yml script=diag_places_discover_big."""
import os, runpy
os.environ["PD_CITIES"] = "Dubai,Abu Dhabi"
runpy.run_path(os.path.join(os.path.dirname(__file__), "diag_places_discover.py"), run_name="__main__")
