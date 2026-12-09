"""Szuka stron „What's on / Events” u lokali i hoteli, które już mamy (sources/venues.json, hotels.json), a których bot wydarzeń
jeszcze nie czyta (Bartosz 9.12.2026: „rozszerz boty”). Bez AI, z poszanowaniem robots.txt. Tylko odczyt.
Linie: WO|miasto|nazwa|adres strony wydarzeń|tekst linku. LIMIT = ile stron głównych otworzyć (domyślnie 600)."""
import json
import os
import re
import sys
import time
from urllib.parse import urljoin, urlparse

import requests

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
LIMIT = int(os.environ.get("LIMIT") or 600)
WORD = re.compile(r"what'?s[\s-]*on|whatson|events?(?!\s*(space|venue|hall|room|planning|enquir|package))|happenings|calendar|programme|agenda|live[\s-]music|entertainment", re.I)
BAD = re.compile(r"meeting|wedding|corporate|conference|banquet|private|book|enquir|mice|careers|press|blog|news|privacy|terms|login|facebook|instagram|twitter|youtube|linkedin|tiktok|mailto:|tel:|\.pdf", re.I)
known = set()
for f in ("dubai_emirates.json", "abu_dhabi.json"):
    j = json.load(open(os.path.join(ROOT, "sources", f), encoding="utf-8"))
    for s in (j.get("sources") if isinstance(j, dict) else j) or []:
        for u in s.get("urls") or []:
            known.add(urlparse(u).netloc.lower().replace("www.", ""))
todo, seen = [], set()
for f in ("venues.json", "hotels.json"):
    for s in json.load(open(os.path.join(ROOT, "sources", f), encoding="utf-8")):
        u = s.get("url") or ""
        host = urlparse(u).netloc.lower().replace("www.", "")
        if u.startswith("http") and host and host not in known and u not in seen:
            seen.add(u)
            todo.append(s)
print(f"WO|INFO|do sprawdzenia {len(todo)} (już czytane domeny: {len(known)})")
found = 0
for s in todo[:LIMIT]:
    u = s["url"]
    try:
        ok, _ = R.robots_allows(u)
        if not ok:
            continue
        r = requests.get(u, headers={"User-Agent": R.USER_AGENT}, timeout=20)
        if r.status_code >= 400:
            continue
    except Exception:
        continue
    best = {}
    for href, text in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', r.text, flags=re.I | re.S):
        label = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()[:60]
        full = urljoin(r.url, href.strip())
        if urlparse(full).netloc != urlparse(r.url).netloc or BAD.search(full) or BAD.search(label):
            continue
        path = urlparse(full).path
        if (WORD.search(label) or WORD.search(path)) and len(path) > 1:
            score = (2 if re.search(r"what'?s[\s-]*on|whatson|happenings", label + path, re.I) else 1, -len(path))
            if full not in best or score > best[full][0]:
                best[full] = (score, label)
    if best:
        full, (score, label) = max(best.items(), key=lambda kv: kv[1][0])
        found += 1
        print(f"WO|{s.get('city')}|{s.get('name')}|{full}|{label}")
    time.sleep(0.5)
print(f"WO|SUMMARY|strony z zakładką wydarzeń: {found} z {min(len(todo), LIMIT)}")
