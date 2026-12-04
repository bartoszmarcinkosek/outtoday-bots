"""Tylko odczyt: 11 kart z audit/hints_pending.json – czy są już w bazie + tekst oficjalnych stron (przeglądarka)."""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
ROOT = os.path.join(os.path.dirname(__file__), "..")
items = json.load(open(os.path.join(ROOT, "audit/hints_pending.json"), encoding="utf-8"))
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
ev = db.get("events", {"select": "id,title,venue,start_date,start_time,status,official_url", "start_date": "gte.2026-12-04", "limit": "8000"})
KEYS = ["sushisamba", "shimmers", "casita", "bounty beets", "paradiso", "mcgettigan", "palmery", "arabian ranches", "anantara the palm", "jumeirah golf estates"]
for k in KEYS:
    for e in ev:
        if k in (e["title"] + " " + (e.get("venue") or "")).lower():
            print("DB|" + k + "|" + json.dumps(e, ensure_ascii=False)[:300])
extra = [("palmery2", "https://www.jumeirah.com/en/dine/dubai/the-palmery"),
         ("jge2", "https://www.dubaigolf.com/jge/"),
         ("shimmers2", "https://www.jumeirah.com/en/dine/dubai/shimmers")]
rows = [(str(i), x["official_url"]) for i, x in enumerate(items)] + extra
with R.Browser() as br:
    for k, u in rows:
        try:
            p = br.fetch(u)
            txt = re.sub(r"\s+", " ", p.get("full_text") or p.get("text") or "")
            print(f"WS|{k}|{p['status']}|{p.get('final_url', u)}|len={len(txt)}")
            hits = [m.start() for m in re.finditer(r"(?i)december|25th|26th|boxing|christmas|5th|tree lighting|AED", txt)]
            seen = -1
            for h in hits[:40]:
                if h < seen: continue
                print(f"WT|{k}|{txt[max(0,h-150):h+250]}"); seen = h + 250
        except Exception as e:
            print(f"WS|{k}|błąd {type(e).__name__}: {e}"[:300])
