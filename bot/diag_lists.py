"""Tylko odczyt, bez AI: wszystkie linki (z tekstem) ze stron-list z audit/list_urls.txt: `nazwa | regex linku | url z {p} | ile stron`.
Szanuje robots.txt. Linie: LS|nazwa|strona|status|linki  LI|nazwa|tekst|url"""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import run as R
ROOT = os.path.join(os.path.dirname(__file__), "..")
with R.Browser() as br:
    for l in open(os.path.join(ROOT, "audit", "list_urls.txt"), encoding="utf-8"):
        if l.count(" | ") < 3 or l.startswith("#"): continue
        name, rx, url, n = [x.strip() for x in l.split(" | ")]
        seen = {}
        for p in range(1, int(n) + 1):
            u = url.replace("{p}", str(p))
            ok, why = R.robots_allows(u)
            if not ok: print(f"LS|{name}|{p}|robots: {why}|{u}"); break
            try: r = br.fetch(u)
            except Exception as e: print(f"LS|{name}|{p}|blad {type(e).__name__}|{u}"); break
            new = 0
            for t, h in (r.get("links") or []):
                if h and re.search(rx, h):
                    k = h.split("?")[0].split("#")[0]
                    if k not in seen: new += 1; seen[k] = ""
                    if len(t or "") > len(seen[k]): seen[k] = t
            m = re.search(r"([\d,.]+) (experiences|results|activities)", r.get("full_text") or r.get("text") or "")
            print(f"LS|{name}|{p}|{r.get('status')}|nowe {new}|{m.group(0) if m else ''}")
            if not new: break
            time.sleep(4)
        for k, t in seen.items(): print(f"LI|{name}|{re.sub(chr(92)+'s+', ' ', t or '')[:220]}|{k}")
