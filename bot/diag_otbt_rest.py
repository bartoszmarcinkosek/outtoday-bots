"""Tylko odczyt: które restauracje z audit/otbt_restaurants.txt już mamy (oferty, miejsca, konta IG). Linie OR|nazwa|miasto|deals|ig."""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
B = os.path.join(os.path.dirname(__file__), "..")
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
dl = db.get("deals", {"select": "title,venue,status", "status": "eq.approved", "limit": "5000"})
ig = json.load(open(os.path.join(B, "sources", "instagram.json")))["accounts"]
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", (s or "").lower())
for l in open(os.path.join(B, "audit", "otbt_restaurants.txt")):
    if l.startswith("#") or not l.strip(): continue
    p = l.strip().split("|"); n = norm(p[0].replace("...", "")).strip()
    key = " ".join(n.split()[:2]) if len(n.split()) > 1 else n
    d = sum(1 for x in dl if key and key in norm(f"{x['venue']} {x['title']}"))
    g = [a["username"] for a in ig if key and (key in norm(a.get("venue") or a.get("name") or "") or key.replace(" ", "") in a["username"].lower())]
    print(f"OR|{p[0]}|{p[1]}|{d}|{','.join(g[:3])}")
