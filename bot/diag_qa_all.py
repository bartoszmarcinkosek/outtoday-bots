"""Tylko odczyt: ta sama kontrola jakości co bramka, ale na CAŁEJ bazie (bez ukrywania – sam raport).
1.12.2026: raport kończy się sukcesem także, gdy znajdzie błędy (wcześniej czerwony przebieg i e-mail „All jobs have failed”
straszył właściciela, choć to zwykły raport czytany przez wtorkowe zadanie)."""
import os, runpy
os.environ["SINCE"] = "2020-01-01T00:00:00Z"
os.environ.pop("QA_FIX", None)
try:
    runpy.run_path(os.path.join(os.path.dirname(__file__), "qa_after_add.py"), run_name="__main__")
except SystemExit as e:
    if e.code not in (0, 1, None):
        raise
