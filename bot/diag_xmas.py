"""Tylko odczyt: świąteczne wydarzenia/oferty/miejsca w bazie (porównanie z listami z Instagrama)."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rx = re.compile(r"christmas|xmas|festive|santa|boxing day|panto|nutcracker|tree light|winter|elf|carol|cracker|whimsical|grotto|teamlab|emirates palace", re.I)
ev = db.get("events", {"select": "title,venue,city,start_date,end_date,status,price_text", "end_date": "gte.2026-11-29", "limit": "20000"})
ev += db.get("events", {"select": "title,venue,city,start_date,end_date,status,price_text", "end_date": "is.null", "start_date": "gte.2026-11-29", "limit": "20000"})
for e in sorted(ev, key=lambda x: x["start_date"]):
    if rx.search((e.get("title") or "") + " " + (e.get("venue") or "")) or (e["start_date"] in ("2026-12-24", "2026-12-25", "2026-12-26") and not e.get("end_date")):
        print(f"XM|E|{e['status'][:3]}|{e['start_date']}|{e.get('end_date') or ''}|{e.get('city')}|{(e.get('title') or '')[:60]}|{(e.get('venue') or '')[:45]}|{(e.get('price_text') or '')[:30]}")
for p in db.get("places", {"select": "name,city,status", "limit": "5000"}):
    if rx.search(p["name"]):
        print(f"XM|P|{p['status'][:3]}|{p['city']}|{p['name']}")
