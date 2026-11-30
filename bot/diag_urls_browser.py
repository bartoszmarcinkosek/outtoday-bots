"""Tylko odczyt, bez AI: otwiera adresy z audit/fetch_urls.txt prawdziwą przeglądarką (jak boty, szanuje robots.txt) –
do sprawdzania oficjalnych stron NOWYCH miejsc/ofert przed dodaniem (bez okienek WebFetch).
Linia w pliku: `<klucz> | <url>`. Wypisuje WS|klucz|status|adres końcowy  WT|klucz|tekst strony (do ~4000 znaków)."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
src = os.path.join(os.path.dirname(__file__), "..", "audit", "fetch_urls.txt")
rows = []
for l in open(src, encoding="utf-8"):
    if "|" in l and not l.startswith("#"):
        k, u = [x.strip() for x in l.split("|", 1)]
        rows.append((k, u))
with R.Browser() as br:
    for k, u in rows[:45]:
        ok, why = R.robots_allows(u)
        if not ok:
            print(f"WS|{k}|{why}|{u}"); continue
        try:
            p = br.fetch(u)
            print(f"WS|{k}|{p['status']}|{p.get('final_url', u)}")
            txt = re.sub(r"\s+", " ", p.get("full_text") or p.get("text") or "")
            for i in range(0, min(len(txt), 4000), 500):
                print(f"WT|{k}|{txt[i:i+500]}")
        except Exception as e:
            print(f"WS|{k}|błąd {type(e).__name__}|{u}")
