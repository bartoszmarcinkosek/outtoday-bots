"""13.12.2026: tylko odczyt – content_verify dla otwartych zgłoszeń wydarzeń do 20.12.2026 (przegląd zaległości przed premierą)."""
import os, runpy
os.environ["CV_UNTIL"] = "2026-12-20"
runpy.run_path(os.path.join(os.path.dirname(__file__), "content_verify.py"), run_name="__main__")
