"""2.12.2026: linki, które telefon otwiera z ostrzeżeniem (zgłoszenie Bartosza 1.12: Qasr Al Muwaiji, Madcap).
• http:// → jeśli ta sama strona działa na https, podmiana; jeśli nie – link usunięty (wpis zostaje),
• wygasły / cudzy / samopodpisany certyfikat → link usunięty (wpis zostaje).
Brak certyfikatu pośredniego („unable to get local issuer”) pomijamy – telefony go dociągają.
Wyjście: LT|… (do audit/quality_report.txt)."""
import datetime as dt
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import requests

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131 Mobile Safari/537.36"}
today = dt.date.today().isoformat()
links = {}
for t, name in (("events", "title"), ("places", "name"), ("deals", "title")):
    sel = f"id,{name},official_url" + (",url,start_date,end_date" if t == "events" else "")
    for r in db.get(t, {"select": sel, "status": "eq.approved", "limit": "8000"}):
        if t == "events" and (r.get("end_date") or r["start_date"]) < today:
            continue
        for col in ("official_url", "url"):
            u = r.get(col)
            if u and u.startswith("http"):
                links.setdefault(u, []).append((t, r["id"], col, (r.get(name) or "")[:60]))


def check(u):
    if u.startswith("http://"):
        s = "https://" + u[7:]
        try:
            r = requests.get(s, headers=UA, timeout=20, allow_redirects=True)
            if r.status_code < 400 and r.url.startswith("https://"):
                return u, "https", r.url
        except requests.RequestException:
            pass
        return u, "brak https", None
    try:
        requests.get(u, headers=UA, timeout=20, allow_redirects=True)
    except requests.exceptions.SSLError as e:
        if re.search(r"expired|hostname|mismatch|self.signed", str(e), re.I):
            return u, "zły certyfikat", None
    except requests.RequestException:
        pass
    return u, None, None


n = 0
with ThreadPoolExecutor(16) as ex:
    for u, why, new in ex.map(check, list(links)):
        if not why:
            continue
        for t, i, col, title in links[u]:
            if os.environ.get("DRY") != "1":
                db.update(t, {"id": i}, {col: new})
            n += 1
            print(f"LT|{t}|{i}|{title}|{why}|{u} → {new or 'usunięty'}")
print(f"LT|SUMMARY|linków {len(links)}|poprawionych {n}")
