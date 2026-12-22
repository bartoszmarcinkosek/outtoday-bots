"""Tylko odczyt: zapytania do OpenStreetMap (Nominatim) z audit/nomi_q.txt (jedno w linii) – dla pinezek w kontroli jakości.
Linie: NM|zapytanie|class/type|lat|lon|display_name (do 3 wyników) albo NM|zapytanie|BRAK."""
import os, time, requests
UA = "OutToday-app/1.0 (UAE events app; contact outtodayapp.uae@gmail.com)"
qs = [l.strip() for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "nomi_q.txt"), encoding="utf-8") if l.strip() and not l.startswith("#")][:40]
for q in qs:
    try:
        r = requests.get("https://nominatim.openstreetmap.org/search", params={"q": q, "format": "jsonv2", "limit": 3, "countrycodes": "ae"},
                         headers={"User-Agent": UA}, timeout=30)
        res = r.json() if r.status_code == 200 else []
    except Exception:
        res = []
    if not res:
        print(f"NM|{q}|BRAK")
    for x in res:
        print(f"NM|{q}|{x.get('category')}/{x.get('type')}|{x.get('lat')}|{x.get('lon')}|{(x.get('display_name') or '')[:160]}")
    time.sleep(1.2)
