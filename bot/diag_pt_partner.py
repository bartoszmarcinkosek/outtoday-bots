"""Tylko odczyt, bez AI: pełny tekst stron z audit/probe_partner.txt (`miasto | nazwa | url`) – do potwierdzania ofert
na oficjalnej stronie lokalu (dni, godziny, cena) bez okienek WebFetch. Szanuje robots.txt, prawdziwa przeglądarka.
Linie: PS|nazwa|status|adres końcowy|znaki  PL|nazwa|linki do ofert/wydarzeń (do 40)  PT|nazwa|tekst (do PT_MAX znaków, kawałki po 500)."""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
ROOT = os.path.join(os.path.dirname(__file__), "..")
MAX = int(os.environ.get("PT_MAX") or 14000)
OFL = re.compile(r"offer|promotion|whats-on|what-s-on|event|dining|restaurant|bar|lounge|night|lunch|brunch|happy|quiz|ladies", re.I)
rows = [[x.strip() for x in l.split("|")] for l in open(os.path.join(ROOT, "audit", "probe_partner.txt"), encoding="utf-8") if l.count("|") >= 2 and not l.startswith("#")]
with R.Browser() as br:
    for city, name, url in rows:
        ok, why = R.robots_allows(url)
        if not ok:
            print(f"PS|{name}|robots: {why}|{url}|0"); continue
        try:
            p = br.fetch(url)
        except Exception as e:  # noqa: BLE001
            print(f"PS|{name}|błąd {type(e).__name__}|{url}|0"); continue
        txt = re.sub(r"\s+", " ", p.get("full_text") or p.get("text") or "")
        print(f"PS|{name}|{p.get('status')}|{p.get('final_url', url)}|{len(txt)}")
        links = list(dict.fromkeys(h for _t, h in (p.get("links") or []) if h and OFL.search(h.split("?")[0].split("/", 3)[-1] if h.count("/") >= 3 else "")))
        print(f"PL|{name}|{' '.join(links[:120])}")
        for i in range(0, min(len(txt), MAX), 500):
            print(f"PT|{name}|{txt[i:i+500]}")
        time.sleep(1.5)
