"""Co mówi robots.txt Cultural Foundation (tylko odczyt robots.txt)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
for u in ("https://culturalfoundation.ae/robots.txt", "https://www.culturalfoundation.ae/robots.txt"):
    try: s, t = R._get_robots(u); print("RB|", u, s, repr(t[:900]))
    except Exception as e: print("RB|", u, type(e).__name__, e)
print("RB|", R.robots_allows("https://culturalfoundation.ae/en/calendar"), R.robots_allows("https://culturalfoundation.ae/en/event/neyra"))
print("RB-KONIEC")
