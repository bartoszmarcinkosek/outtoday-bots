"""2.01.2027: jak diag_linkcheck_today, ale wydarzenia startujące w ciągu 7 dni."""
import os, runpy
os.environ["LK_DAYS"] = "7"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "linkcheck.py"), run_name="__main__")
