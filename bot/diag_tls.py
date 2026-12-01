# 1.12.2026: wszystkie linki z apki – które otwierają się w telefonie z ostrzeżeniem (brak https / zły certyfikat). Tylko raport.
import datetime as dt
import re
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import requests

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = dt.date.today().isoformat()
links = {}
for t, name in (("events", "title"), ("places", "name"), ("deals", "title")):
    sel = f"id,{name},city,official_url" + (",url,end_date,start_date" if t == "events" else "")
    for r in db.get(t, {"select": sel, "status": "eq.approved", "limit": "8000"}):
        if t == "events" and (r.get("end_date") or r["start_date"]) < today:
            continue
        for col in ("official_url", "url"):
            u = r.get(col)
            if u and u.startswith("http"):
                links.setdefault(u, []).append(f"{t}|{r['id']}|{col}|{r.get('city')}|{(r.get(name) or '')[:50]}")
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131 Mobile Safari/537.36"}


def check(u):
    try:
        r = requests.get(u, headers=UA, timeout=20, allow_redirects=True)
        if r.url.startswith("http://"):
            return u, "brak https", r.url
    except requests.exceptions.SSLError as e:
        m = re.search(r"certificate verify failed: ([^(]+)|(hostname[^']+)|(WRONG_VERSION_NUMBER|SSLV3_ALERT[A-Z_]*|TLSV1_ALERT[A-Z_]*)", str(e))
        return u, "certyfikat: " + (m.group(0)[:90] if m else str(e)[-90:]), ""
    except requests.RequestException:
        return u, None, ""
    return u, None, ""


bad = 0
with ThreadPoolExecutor(16) as ex:
    for u, why, final in ex.map(check, list(links)):
        if why:
            bad += 1
            for row in links[u]:
                print(f"TL|{why}|{u}|{final}|{row}")
print(f"TLS|linków {len(links)}|złych {bad}")
