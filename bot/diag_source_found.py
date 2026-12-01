"""Tylko odczyt: co naprawdę dają źródła – z podsumowań przebiegów bota (bot_runs.summary.sources) z ostatnich 14 dni.
found = wydarzenia rozpoznane na stronie, kept = nowe (reszta to duplikaty już znanych). Linie:
SF|nazwa|przebiegi czytane|found|kept|ostatni status  (tylko źródła, które w 14 dni nic nowego nie dały); SG| podsumowanie."""
import collections, datetime as dt, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)).isoformat()
runs = db.get("bot_runs", {"select": "finished_at,summary", "finished_at": f"gte.{since}", "order": "finished_at.asc", "limit": "500"})
agg = collections.defaultdict(lambda: {"read": 0, "found": 0, "kept": 0, "status": "", "skipped": 0})
for r in runs:
    for l in ((r.get("summary") or {}).get("sources") or []):
        a = agg[l.get("source") or "?"]
        st = str(l.get("status") or "")
        if st.startswith("sprawdzane co"):
            a["skipped"] += 1
            continue
        a["read"] += 1
        a["found"] += int(l.get("found") or 0)
        a["kept"] += int(l.get("kept") or 0)
        if st:
            a["status"] = st[:80]
cnt = collections.Counter()
for n, a in sorted(agg.items(), key=lambda x: (x[1]["found"] > 0, x[0])):
    if a["kept"]:
        cnt["daje nowe"] += 1
        continue
    kind = "tylko duplikaty" if a["found"] else ("błąd/blokada" if a["status"] else "pusta strona")
    cnt[kind] += 1
    print(f"SF|{n}|{kind}|czytane {a['read']} (pominięte {a['skipped']})|found {a['found']}|kept 0|{a['status']}")
print("SG|" + " | ".join(f"{k} {v}" for k, v in cnt.items()) + f" | przebiegów {len(runs)}")
