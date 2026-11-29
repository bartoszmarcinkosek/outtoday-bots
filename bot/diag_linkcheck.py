"""Tylko odczyt: sprawdza linki z audit/linkcheck.txt (linie: id|url|słowa,kluczowe).
Wypisuje LC|id|status|final_url|title|trafienia słów|fragmenty z datami."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
MON = re.compile(r"(\b\d{1,2}\s*(?:-|–|to)?\s*\d{0,2}\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*(?:20\d\d)?|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}(?:,?\s*20\d\d)?|\b20(?:25|26|27)\b|AED\s?[\d,]+)", re.I)
lines = [l.strip() for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "linkcheck.txt")) if "|" in l and not l.startswith("#")]
with R.Browser() as br:
    for l in lines:
        eid, url, kw = (l.split("|") + ["", ""])[:3]
        try:
            pg = br.fetch(url); txt = re.sub(r"\s+", " ", pg.get("text") or ""); st = pg.get("status"); fin = pg.get("final_url")
        except Exception as ex:
            print(f"LC|{eid}|ERR {type(ex).__name__}|{url}"); continue
        words = [w.strip().lower() for w in kw.split(",") if w.strip()]
        hits = [w for w in words if w in txt.lower()]
        title = (pg.get("title") or "")[:80]
        snips = []
        for w in hits[:2]:
            i = txt.lower().find(w)
            seg = txt[max(0, i - 150): i + 350]
            snips.append(seg)
        dates = sorted(set(m.group(0).strip() for m in MON.finditer(txt[:20000])))[:15]
        print(f"LC|{eid}|{st}|{fin}|len {len(txt)}|{title}|hits {len(hits)}/{len(words)} {hits}")
        print(f"LD|{eid}|{dates}")
        for s in snips: print(f"LS|{eid}|{s}")
