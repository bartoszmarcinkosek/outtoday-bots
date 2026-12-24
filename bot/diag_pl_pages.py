"""Tylko odczyt (24.12.2026): treść stron biletów Platinumlist wskazanych w audit/fetch_pl.txt (początek nazwy, po jednej na linię). Bez zapisu."""
import os, re, sys, datetime as dt
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import run as R, platinumlist_api as P
from concurrent.futures import ThreadPoolExecutor
want = [l.strip() for l in Path("audit/fetch_pl.txt").read_text().splitlines() if l.strip()]
evs = [e for e in P.fetch_all(os.environ["PLATINUMLIST_API_KEY"].strip()) if P.city_of(e)]
norm = lambda s: re.sub(r"\s+", " ", s or "").strip()
def one(w):
    for e in [e for e in evs if norm(e.get("name")).lower().startswith(w.lower())][:1]:
        url = re.sub(r"/(?:aed|usd)/", "/", e["url"]); v = ((e.get("venues") or {}).get("data") or [{}])[0]; t = ""
        with R.Browser() as br:  # osobna przeglądarka na wątek (Playwright sync)
            for _ in range(3):
                try:
                    p = br._fetch(url); t = norm(p.get("full_text") or p.get("text"))
                except Exception as x:
                    t = "ERR " + type(x).__name__
                if "in the queue" not in t[:300]: break
        j = t.find("You might also like"); t = t[:j] if j > 0 else t
        k = t.find(" Ticket prices "); r = re.search(r"([0-9.]+) ([0-9,]+) Ratings", t); q = re.search(r"Reviews \((\d+)\)|(\d+) Reviews", t)
        c = t.find("circumstances ")
        return f"PLP|{norm(e['name'])}|{url}|{v.get('name')}|{P.price_of(e)[0]}|{r and r.group(0)}|{q and q.group(0)}|CENY {t[k:k+330] if k > 0 else '-'}|OPIS {t[c+14:c+2600]}"
with ThreadPoolExecutor(6) as ex:
    for x in ex.map(one, want): print(x)
