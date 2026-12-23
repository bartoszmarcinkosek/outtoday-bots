"""Próba nocnych kontroli na kilku kartach (nic nie jest zapisywane w repo): source_verify na 15 kartach i karty z Instagrama na 3."""
import os, runpy, sys, traceback
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
os.environ.update(MAX_ITEMS="15", PART="", IG_CARDS="3", IG_MIN="5", MAX_USD="0.05")
try:
    runpy.run_path(os.path.join(D, "source_verify.py"), run_name="__main__")
except BaseException:  # noqa: BLE001
    traceback.print_exc()
try:
    import full_audit as F
    F.PART = "ig_nightly"; F.main()
    print("TEST|" + " / ".join(open(os.path.join(D, "..", "audit/content_issues.txt"), encoding="utf-8").read().strip().split("\n")[-4:]))
except BaseException:  # noqa: BLE001
    traceback.print_exc()
