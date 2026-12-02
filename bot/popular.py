"""Popularność wpisów do sortowania „Popular” w apce (2.12.2026). Liczy z app_stats (anonimowe liczniki):
ulubione (item=favid:<kind>:<id>) ×3 + otwarcia karty (item=open:<kind>:<id>) z ostatnich 60 dni.
Zapisuje data/popular.json {"event:<id>": wynik}. Bez danych osobowych – tylko sumy."""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
since = (dt.date.today() - dt.timedelta(days=60)).isoformat()
score = {}
for pref, w in (("favid:", 3), ("open:", 1)):
    for r in db.get("app_stats", {"select": "value", "name": "eq.item", "value": f"like.{pref}*", "day": f"gte.{since}", "limit": "200000"}):
        k = (r.get("value") or "")[len(pref):]
        if k.count(":") == 1:
            score[k] = score.get(k, 0) + w
os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
json.dump(dict(sorted(score.items(), key=lambda x: -x[1])), open(os.path.join(ROOT, "data/popular.json"), "w"), separators=(",", ":"))
print(f"POP|{len(score)} wpisów")
