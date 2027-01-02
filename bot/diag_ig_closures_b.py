"""2.01.2027: diag_ig_closures dla dalszych kont (limit Instagrama ok. 450 na raz)."""
import os, runpy
os.environ["SKIP"] = "440"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "diag_ig_closures.py"), run_name="__main__")
