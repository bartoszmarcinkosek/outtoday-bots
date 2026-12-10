"""Sprawdzenie kandydatów na nowe źródła wydarzeń (nocna praca 10.12.2026, małe emiraty). Tylko odczyt, bez AI, robots.txt szanowane.
Wejście: audit/probe_urls.txt (`miasto | nazwa | url`). Linie:
PR|miasto|nazwa|url|status|adres końcowy|znaki|linki do wydarzeń|daty XII.2026–IV.2027 w tekście|przykłady dat|przykłady linków|początek tekstu"""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
ROOT = os.path.join(os.path.dirname(__file__), "..")
M = r"(?:dec(?:ember)?|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?)"
DATE = re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s*(?:-|–|to)?\s*(?:\d{{1,2}}\s*)?{M}\b[a-z]*,?\s*(?:2026|2027)?|\b{M}\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s*(?:2026|2027)?|\b(?:2026-12|2027-0[1-4])-\d\d|\b\d{{1,2}}[/.](?:12[/.]2026|0?[1-4][/.]2027)", re.I)
EVL = re.compile(r"event|whats-on|what-s-on|activit|festival|calendar|programme|program|news", re.I)
rows = [[x.strip() for x in l.split("|")] for l in open(os.path.join(ROOT, "audit", "probe_urls.txt"), encoding="utf-8") if l.count("|") >= 2 and not l.startswith("#")]
with R.Browser() as br:
    for city, name, url in rows:
        ok, why = R.robots_allows(url)
        if not ok:
            print(f"PR|{city}|{name}|{url}|robots: {why}"); continue
        try:
            p = br.fetch(url)
        except Exception as e:  # noqa: BLE001
            print(f"PR|{city}|{name}|{url}|błąd {type(e).__name__}"); continue
        txt = re.sub(r"\s+", " ", p.get("full_text") or p.get("text") or "")
        links = [h for _t, h in (p.get("links") or []) if h and EVL.search(h.split("?")[0][len("https://"):].split("/", 1)[-1] if "/" in h else "")]
        links = list(dict.fromkeys(links))
        dates = [m.group(0).strip() for m in DATE.finditer(txt)]
        print(f"PR|{city}|{name}|{url}|{p.get('status')}|{p.get('final_url', url)}|{len(txt)}|{len(links)}|{len(dates)}|{'; '.join(dict.fromkeys(dates[:8]))[:150]}|{' '.join(links[:4])[:260]}|{txt[:200]}")
        time.sleep(2)
