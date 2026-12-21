"""Tylko odczyt: użytkownicy apki z anonimowego licznika (open day:N)."""
import os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rows = db.get("app_stats", {"select": "day,value,platform", "name": "eq.open", "value": "like.day:*", "order": "day.desc", "limit": "100000"})
new = Counter(); active = Counter(); newp = defaultdict(Counter); actp = defaultdict(Counter)
for r in rows:
    d = r["day"]; p = r.get("platform") or "?"
    active[d] += 1; actp[d][p] += 1
    if r["value"] == "day:0": new[d] += 1; newp[d][p] += 1
print(f"US|instalacje razem (day:0): {sum(new.values())}")
tot = Counter()
for d in new:
    for p, c in newp[d].items(): tot[p] += c
print("US|instalacje wg platformy:", dict(tot))
for d in sorted(set(new) | set(active), reverse=True)[:21]:
    print(f"US|{d}|nowi {new[d]} {dict(newp[d])}|aktywni {active[d]} {dict(actp[d])}")
