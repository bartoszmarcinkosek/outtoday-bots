"""Tylko odczyt (24.12.2026): treść stron biletów Platinumlist wskazanych w audit/fetch_pl.txt (początek nazwy, po jednej na linię). Bez zapisu."""
import os, re, sys, datetime as dt
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import run as R, platinumlist_api as P
from concurrent.futures import ThreadPoolExecutor
want = [l.strip() for l in Path("audit/fetch_pl.txt").read_text().splitlines() if l.strip()]
evs = [e for e in P.fetch_all(os.environ["PLATINUMLIST_API_KEY"].strip()) if P.city_of(e)]
norm = lambda s: re.sub(r"\s+", " ", s or "").strip()
with R.Browser() as br:
    for w in want:
        for e in [e for e in evs if norm(e.get("name")).lower().startswith(w.lower())][:1]:
            url = re.sub(r"/(?:aed|usd)/", "/", e["url"])
            v = ((e.get("venues") or {}).get("data") or [{}])[0]
            try:
                p = br.fetch(url); t = norm(p.get("full_text") or p.get("text"))
            except Exception as x:
                t = "ERR " + type(x).__name__
            i = t.find("Add to favourites"); t = t[i + 17:] if i >= 0 else t
            j = t.find("You might also like"); t = t[:j] if j > 0 else t
            en = dt.datetime.fromtimestamp(e["end"], P.TZ).date() if e.get("end") else ""
            print(f"PLP|{norm(e['name'])}|{url}|{v.get('name')}|{P.price_of(e)[0]}|{e.get('status')}|do {en}|{t[:2600]}")
