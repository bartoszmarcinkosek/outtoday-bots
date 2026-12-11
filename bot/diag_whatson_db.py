"""diag_whatson z kartami z bazy (miejsca i oferty) i limitem 1500. Tylko odczyt. diag.yml script=diag_whatson_db."""
import os, runpy
os.environ["WO_DB"] = "1"
os.environ.setdefault("LIMIT", "1500")
runpy.run_path(os.path.join(os.path.dirname(__file__), "diag_whatson.py"), run_name="__main__")
