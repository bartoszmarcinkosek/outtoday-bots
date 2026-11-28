"""Tylko odczyt: oferty (wszystkie statusy), których tytuł/miejsce zawiera frazy z audit/find_deal.txt. Linie FD|fraza|status|tytul|miejsce."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
B = os.path.join(os.path.dirname(__file__), "..")
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
dl = db.get("deals", {"select": "title,venue,status", "limit": "10000"})
n = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
for l in open(os.path.join(B, "audit", "find_deal.txt")):
    f = n(l)
    if not f: continue
    for x in dl:
        if f in n(f"{x['venue']} {x['title']}"):
            print(f"FD|{l.strip()}|{x['status']}|{x['title']}|{x['venue']}")
