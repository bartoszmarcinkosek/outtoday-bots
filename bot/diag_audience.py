"""Tylko odczyt: zbiorcze liczby do odpowiedzi partnerom (bez danych osób)."""
import os, sys
from collections import Counter
import requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rows = db.get("app_stats", {"select": "day,name,value,city,platform", "day": "gte.2026-12-19", "limit": "100000"})
inst = [r for r in rows if r["name"] == "open" and r["value"] == "day:0"]
print("AU|instalacje od 19.12", len(inst), Counter(r["platform"] for r in inst))
print("AU|po dniach", sorted(Counter(r["day"] for r in inst).items()))
use = Counter(r["city"] for r in rows if r["name"] != "open" and r.get("city"))
print("AU|miasta (działania)", use.most_common(12), "razem", sum(use.values()))
tok = os.environ.get("IG_TOKEN") or os.environ.get("META_TOKEN") or ""
for i, f in (("17841435842455475", "followers_count,media_count"), ("1496283336882204", "followers_count,fan_count")):
    if tok:
        j = requests.get(f"https://graph.facebook.com/v21.0/{i}", params={"fields": f, "access_token": tok.strip()}, timeout=30).json()
        print("AU|meta", {k: v for k, v in j.items() if k != "error"}, (j.get("error") or {}).get("code"))
print("AU|token", bool(tok))
